#!/usr/bin/env python3
"""AIG bridge relayer: scan BridgeOut logs, bridgeIn on dest. Idempotent processed().

Fix 2026-12-16: LitVM HTTP400 / Base Sepolia HTTP413 on eth_getLogs.
Root cause: missing cursors for litvm/base_sepolia defaulted to latest-1000
every run; Base Sepolia caps eth_getLogs at a 200-block range and LitVM
rejects 5000-block ranges. Now: small per-chain chunks, chunk halving on
error, missing cursors seeded near head (latest-100), cursor saved after
each fully-processed chunk so a failure never re-scans from scratch and
never advances past unprocessed logs. Duplicate relays are prevented by
the on-chain processed(srcTxHash) check before every bridgeIn, plus an
in-run seen set; if a chunk fails mid-way its cursor is not advanced, so
the re-scan hits processed() and skips anything already relayed.
Testnet only. Keys are loaded locally, never printed.
"""
import fcntl, json, os, sys
os.chdir(os.path.expanduser("~/workspace/flop-airdrop"))
# Non-blocking lock: a slow run must never overlap the 5m cron (state race /
# duplicate-relay risk). Held for process lifetime via module-level handle.
_lock = open("aigent_bridge_relayer.lock", "w")
try:
    fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    print(json.dumps({"relayed": [], "skipped": "another relayer run in progress"}))
    sys.exit(0)
import deploy_aigent as D  # extends CHAINS with all testnets
from smuse_lib import CHAINS, MAIN, Chain, enc_addr, enc_uint, load_accounts, selector, rpc
from eth_utils import keccak

TOPIC = "0x" + keccak(text="BridgeOut(address,uint256,uint256,address,uint256)").hex()
STATE = "aigent_bridge_state.json"
# eth_getLogs range limits: base_sepolia hard-caps at 200; litvm fails at 5000.
CHUNK = {"base_sepolia": 100, "litvm": 500}
DEFAULT_CHUNK = 500
MIN_CHUNK = 10
MAX_CHUNKS_PER_RUN = 40      # catch-up cap per chain per run; cursor persists
SEED_LOOKBACK = 100          # missing cursor -> start near head, not -5000


def save_state(state):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)


def get_logs(url, address, start, end):
    """eth_getLogs with chunk halving: returns (logs, covered_end)."""
    span = end - start + 1
    while True:
        try:
            logs = rpc(url, "eth_getLogs",
                       [{"fromBlock": hex(start), "toBlock": hex(start + span - 1),
                         "address": address, "topics": [TOPIC]}], retries=4)
            return logs, start + span - 1
        except Exception:
            if span <= MIN_CHUNK:
                raise
            span = max(MIN_CHUNK, span // 2)


def main():
    acct, _ = load_accounts()
    deps = json.load(open("aigent_deployments.json"))
    by_cid = {v["chain_id"]: k for k, v in deps.items() if v.get("bridge")}
    try:
        state = json.load(open(STATE))
    except Exception:
        state = {}
    relayed, errors, seen = [], [], set()
    for name, rec in deps.items():
        if not rec.get("bridge"):
            continue
        try:
            chain = Chain(name, acct)
            latest = int(rpc(chain.url, "eth_blockNumber", [], retries=4), 16)
            start = state.get(name, {}).get("block")
            if start is None or start > latest + 1:
                start = max(0, latest - SEED_LOOKBACK)
                print(name, "seeded cursor", start, "head", latest)
            chunk = CHUNK.get(name, DEFAULT_CHUNK)
            for _ in range(MAX_CHUNKS_PER_RUN):
                if start > latest:
                    break
                end = min(latest, start + chunk - 1)
                logs, covered = get_logs(chain.url, rec["bridge"], start, end)
                for log in logs:
                    src_tx = log["transactionHash"]
                    if src_tx in seen:
                        continue
                    seen.add(src_tx)
                    data = log["data"][2:]
                    amount = int(data[0:64], 16)
                    dest = int(data[64:128], 16)
                    recipient = "0x" + data[128 + 24:192]
                    dest_name = by_cid.get(dest)
                    if not dest_name:
                        continue
                    drec = deps[dest_name]
                    dchain = Chain(dest_name, acct)
                    processed = int(dchain.call(
                        drec["bridge"],
                        selector("processed(bytes32)") + src_tx[2:]), 16)
                    if processed:
                        continue
                    h, ok, r = dchain.send(
                        drec["bridge"],
                        selector("bridgeIn(uint256,address,bytes32)")
                        + enc_uint(amount) + enc_addr(recipient) + src_tx[2:])
                    relayed.append({"src": name, "dest": dest_name,
                                    "amount": amount / 1e18, "src_tx": src_tx,
                                    "dest_tx": h, "ok": ok})
                # advance only after the whole chunk is processed
                start = covered + 1
                state[name] = {"block": start}
                save_state(state)
        except Exception as e:
            errors.append({"chain": name, "error": str(e)[:200]})
            print(name, "error", str(e)[:200])
    save_state(state)
    print(json.dumps({"relayed": relayed, "errors": errors}, indent=1))


if __name__ == "__main__":
    main()
