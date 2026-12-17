#!/usr/bin/env python3
"""AIG bridge relayer: scan BridgeOut logs, bridgeIn on dest. Idempotent.

Timeout fix 2026-12-16 (5m cron must finish <4m):
Root causes in the old version: shared rpc() used 45s timeouts with up to
6 retries; a fresh Chain() (2 nonce RPCs) was built per log; every relay
waited up to 120s for its own receipt sequentially; up to 40 chunks x 11
chains with no global deadline; chains were always scanned in the same
order, so late chains (litvm/base_sepolia, cursors tens of thousands of
blocks behind) starved whenever early chains were slow.

Now:
- Hard global budget (default 210s, env AIGENT_RELAYER_BUDGET_S) with
  deadline checks before every chain/chunk/send; per-chain soft time
  slice + rotating start chain so no chain starves.
- Local fast RPC: 8s timeout, <=2 attempts for reads, JSON-RPC errors
  are not retried (getLogs halves its span immediately instead).
- Parallel head fetch; parallel prefetch of up to 6 getLogs chunks per
  chain; larger chunks (base_sepolia 200 = its hard cap, others 1000)
  with halving + learned chunk size persisted per chain.
- Batched processed(bytes32) checks and batched receipt polling.
- Pipelined sends: nonce/fee/gas prepared once per dest per run, all
  bridgeIn txs for a chunk sent back-to-back, receipts waited on once
  (<=12s) instead of per-tx.
- Relay cap per run (default 30, env AIGENT_RELAYER_MAX_RELAYS).

Cursor / duplicate safety (unchanged semantics, hardened):
- A chunk cursor advances only after every log in it is processed,
  relayed-and-mined, or durably recorded in state _pending/_failed.
- Unmined/ambiguous sends go to _pending {src_tx: dest_tx,...} and are
  verified next run before any resend; expired pending (>30m, no
  receipt, not processed) moves to _failed for a capped retry.
- Mined reverts go to _failed (retried, dropped after 5 attempts).
- On-chain processed(srcTxHash) is checked before every bridgeIn, plus
  an in-run seen set, so re-scans never double-relay.
- Non-blocking flock: overlapping cron runs exit immediately.
- AIGENT_RELAYER_DRY_RUN=1 scans and reports without sending or
  saving state.
Testnet only. Keys are loaded locally, never printed.

Lag-heal 2026-12-17: per-chain free-public endpoint rotation with
persisted endpoint health/cooldown in state _endpoints (reads rotate on
network failure; sends are never blind-resent — ambiguous sends stay in
_pending and are verified via any healthy endpoint), lag-first chain
ordering, adaptive getLogs chunk growth on empty windows (cap 10,000,
base_sepolia 200) so fast chains catch up, per-chain lag health report
(aigent_bridge_health.json/.md) and volume gate file
(aigent_volume_gate.json): chains lagging >20,000 blocks (or head
unknown) get bridge_volume_allowed=false, which volume_engine4 uses to
swap its aig_bridge mix item for aig_transfer on that chain only —
volume itself never halts.
"""
import fcntl, gzip, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

os.chdir(os.path.expanduser("~/workspace/flop-airdrop"))
_lock = open("aigent_bridge_relayer.lock", "w")
try:
    fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    print(json.dumps({"relayed": [], "skipped": "another relayer run in progress"}))
    sys.exit(0)

import deploy_aigent as D  # noqa: F401  (extends CHAINS with all testnets)
from smuse_lib import CHAINS, enc_addr, enc_uint, load_accounts, selector
from eth_utils import keccak

try:
    sys.path.insert(0, "/home/hatch/workspace/samb-tools")
    from guard_hook import guard_log_tx as _guard_log_tx
except Exception:
    def _guard_log_tx(*a, **k):
        return None

TOPIC = "0x" + keccak(text="BridgeOut(address,uint256,uint256,address,uint256)").hex()
STATE = "aigent_bridge_state.json"
START = time.time()
BUDGET_S = float(os.environ.get("AIGENT_RELAYER_BUDGET_S", "210"))
WORK_DEADLINE = START + max(20.0, BUDGET_S - 3.0)  # reserve for save/print
MAX_RELAYS = int(os.environ.get("AIGENT_RELAYER_MAX_RELAYS", "30"))
DRY_RUN = os.environ.get("AIGENT_RELAYER_DRY_RUN") == "1"
RPC_TIMEOUT = 12.0  # test run 2026-12-16: 8s timed out 10/11 heads under load
CHUNK = {"base_sepolia": 200}          # base_sepolia hard-caps getLogs at 200
DEFAULT_CHUNK = 1000
MIN_CHUNK = 50
PREFETCH = 6                            # concurrent getLogs per chain
MAX_CHUNKS_PER_CHAIN = 60               # time slice is the real cap
SEED_LOOKBACK = 100
RECEIPT_WAIT_S = 12.0
PENDING_EXPIRE_S = 1800
MAX_FAILED_ATTEMPTS = 5
MAX_FAILED_RETRIES_PER_RUN = 10
MAX_CHUNK = 10000
LAG_CAUGHT_UP = 2000
LAG_GATE_BLOCKS = int(os.environ.get("AIGENT_LAG_GATE_BLOCKS", "20000"))
EP_COOLDOWN_S = 600
# Free public fallbacks only (verified live 2026-12-17 where noted);
# single-endpoint chains keep retrying their official endpoint.
FALLBACK_RPC = {
    "sepolia": ["https://sepolia.gateway.tenderly.co"],
    "hoodi": ["https://ethereum-hoodi.drpc.org",
              "https://rpc.hoodi.ethpandaops.io"],
    "arc": ["https://rpc.testnet.arc.network"],
    "base_sepolia": ["https://base-sepolia-rpc.publicnode.com",
                     "https://base-sepolia.drpc.org"],
    "arbitrum_sepolia": ["https://arbitrum-sepolia-rpc.publicnode.com",
                         "https://arbitrum-sepolia.drpc.org"],
    "op_sepolia": ["https://optimism-sepolia-rpc.publicnode.com",
                   "https://optimism-sepolia.drpc.org"],
}
EP_STATE = {}          # persisted in state["_endpoints"]
EP_SWITCHES = []       # endpoint switches this run (proof/report)
HEALTH_DIR = os.environ.get("AIGENT_HEALTH_DIR", ".")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36",
      "Content-Type": "application/json", "Accept-Encoding": "gzip"}


def remaining():
    return WORK_DEADLINE - time.time()


class RpcError(Exception):
    """JSON-RPC error response (deterministic; do not retry same call)."""


def _post(url, payload, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=UA)
    resp = urllib.request.urlopen(req, timeout=max(1.0, timeout))
    data = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip":
        data = gzip.decompress(data)
    return json.loads(data)


def rpc_fast(url, method, params, retries=3):
    """Bounded RPC: short timeout, few attempts, no retry on RPC errors."""
    last = None
    for i in range(retries):
        if remaining() <= 0:
            raise TimeoutError("relayer budget exhausted")
        try:
            out = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method,
                              "params": params},
                        min(RPC_TIMEOUT, max(1.0, remaining())))
            if isinstance(out, dict) and "error" in out:
                raise RpcError(f"{method}: {out['error']}")
            return out["result"]
        except RpcError:
            raise
        except Exception as e:  # network/timeout: one short retry
            last = e
            if i + 1 < retries:
                time.sleep(0.5 * (i + 1))
    raise last


def rpc_batch(url, calls):
    """JSON-RPC batch; returns list of results / exception instances."""
    if not calls:
        return []
    payload = [{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
               for i, (m, p) in enumerate(calls)]
    out = _post(url, payload, min(RPC_TIMEOUT * 1.5, max(1.0, remaining())))
    if not isinstance(out, list):
        raise RpcError("batch not supported")
    by_id = {r.get("id"): r for r in out if isinstance(r, dict)}
    results = []
    for i in range(len(calls)):
        r = by_id.get(i)
        if r is None:
            results.append(RpcError("missing batch response"))
        elif "error" in r:
            results.append(RpcError(str(r["error"])))
        else:
            results.append(r.get("result"))
    return results


def endpoints_for(name):
    """Healthy-first endpoint list for a chain (primary preferred)."""
    urls = [CHAINS[name]["rpc"]] + FALLBACK_RPC.get(name, [])
    urls = list(dict.fromkeys(urls))
    now = time.time()
    def key(item):
        i, u = item
        h = EP_STATE.get(name, {}).get(u, {})
        return (1 if h.get("cooldown_until", 0) > now else 0,
                h.get("fails", 0), i)
    return [u for _, u in sorted(enumerate(urls), key=key)]


def ep_mark(name, url, ok, err=""):
    h = EP_STATE.setdefault(name, {}).setdefault(url, {"fails": 0})
    if ok:
        h["fails"] = 0
        h["last_ok"] = int(time.time())
        h.pop("cooldown_until", None)
    else:
        h["fails"] = h.get("fails", 0) + 1
        h["last_fail"] = int(time.time())
        h["last_error"] = str(err)[:160]
        if h["fails"] >= 2:
            h["cooldown_until"] = int(time.time()) + EP_COOLDOWN_S


def rpc_chain(name, method, params, retries=2):
    """Read RPC with endpoint rotation on network failure.

    Deterministic JSON-RPC errors raise immediately (no rotation).
    """
    last = None
    for i, url in enumerate(endpoints_for(name)):
        try:
            out = rpc_fast(url, method, params, retries=retries)
            ep_mark(name, url, True)
            if i:
                EP_SWITCHES.append({"chain": name, "method": method,
                                    "to": url})
            return out
        except RpcError:
            raise
        except Exception as e:
            if "budget exhausted" not in str(e):
                ep_mark(name, url, False, e)
            last = e
    raise last


def rpc_batch_chain(name, calls):
    last = None
    for i, url in enumerate(endpoints_for(name)):
        try:
            out = rpc_batch(url, calls)
            ep_mark(name, url, True)
            if i:
                EP_SWITCHES.append({"chain": name, "method": "batch",
                                    "to": url})
            return out
        except RpcError:
            raise
        except Exception as e:
            if "budget exhausted" not in str(e):
                ep_mark(name, url, False, e)
            last = e
    raise last


def lag_status(lag, head_known=True):
    if not head_known or lag is None:
        return "blocked"
    if lag <= LAG_CAUGHT_UP:
        return "caught_up"
    if lag <= LAG_GATE_BLOCKS:
        return "lagging"
    return "blocked"


def build_health(names, state, heads, errors):
    """Per-chain checkpoint/head/lag + volume-gate decision."""
    failing = {}
    for e in errors:
        failing.setdefault(e.get("chain"), e.get("error", "")[:160])
    chains = {}
    for name in names:
        cursor = (state.get(name) or {}).get("block")
        head = heads.get(name)
        lag = (head - cursor) if (head is not None
                                  and cursor is not None) else None
        status = lag_status(lag, head is not None)
        eps = EP_STATE.get(name, {})
        bad = [u for u, h in eps.items() if h.get("fails")]
        chains[name] = {
            "checkpoint": cursor, "head": head, "lag": lag,
            "status": status,
            "bridge_volume_allowed": status != "blocked",
            "failing_endpoints": bad,
            "last_error": failing.get(name),
        }
    return {"generated_at": int(time.time()),
            "lag_gate_blocks": LAG_GATE_BLOCKS,
            "caught_up_blocks": LAG_CAUGHT_UP,
            "all_caught_up": all(c["status"] == "caught_up"
                                 for c in chains.values()),
            "chains": chains}


def write_health(health):
    if DRY_RUN and "AIGENT_HEALTH_DIR" not in os.environ:
        return
    os.makedirs(HEALTH_DIR, exist_ok=True)
    with open(os.path.join(HEALTH_DIR, "aigent_bridge_health.json"),
              "w") as f:
        json.dump(health, f, indent=1)
    gate = {"generated_at": health["generated_at"],
            "lag_gate_blocks": health["lag_gate_blocks"],
            "rule": "bridge_volume_allowed=false -> volume swaps "
                    "aig_bridge for aig_transfer on that chain only",
            "chains": dict(health["chains"])}
    if "x1" in gate["chains"]:  # volume engine key alias
        gate["chains"]["x1_ecochain"] = gate["chains"]["x1"]
    with open(os.path.join(HEALTH_DIR, "aigent_volume_gate.json"),
              "w") as f:
        json.dump(gate, f, indent=1)
    lines = ["# aiGent bridge lag health", "",
             "| Chain | Checkpoint | Head | Lag | Status | "
             "Bridge volume |", "|---|---:|---:|---:|---|---|"]
    for name, c in health["chains"].items():
        fmt = lambda v: f"{v:,}" if isinstance(v, int) else "unknown"
        lines.append(f"| {name} | {fmt(c['checkpoint'])} | "
                     f"{fmt(c['head'])} | {fmt(c['lag'])} | "
                     f"{c['status']} | "
                     f"{'allowed' if c['bridge_volume_allowed'] else 'HELD'} |")
        if c["failing_endpoints"]:
            lines.append(f"| ↳ failing endpoint | "
                         f"{', '.join(c['failing_endpoints'])} | | | | |")
    with open(os.path.join(HEALTH_DIR, "aigent_bridge_health.md"),
              "w") as f:
        f.write("\n".join(lines) + "\n")


def save_state(state):
    if DRY_RUN:
        return
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATE)


def get_logs(name, address, start, end):
    """eth_getLogs: span halving on RPC errors, endpoint rotation on
    network failure. Returns (logs, covered_end)."""
    span = end - start + 1
    while True:
        try:
            logs = rpc_chain(name, "eth_getLogs",
                             [{"fromBlock": hex(start),
                               "toBlock": hex(start + span - 1),
                               "address": address, "topics": [TOPIC]}],
                             retries=2)
            return logs, start + span - 1
        except RpcError:
            if span <= MIN_CHUNK:
                raise
            span = max(MIN_CHUNK, span // 2)


class Dest:
    """Per-dest send context: nonce/fee/gas prepared once, reused pipelined."""

    def __init__(self, name, acct, deps):
        self.name = name
        self.acct = acct
        self.cfg = CHAINS[name]
        self.url = endpoints_for(name)[0]
        self.bridge = deps[name]["bridge"]
        self.nonce = None
        self.gas = None
        self.max_fee = None
        self.prio = None
        self.fee_at = 0.0
        self.blocked = False
        self.resyncs = 0
        self.last_nonce = None

    def _ensure_nonce(self):
        if self.nonce is None:
            try:
                res = rpc_batch_chain(self.name, [
                    ("eth_getTransactionCount", [self.acct.address, "pending"]),
                    ("eth_getTransactionCount", [self.acct.address, "latest"])])
                vals = [int(r, 16) for r in res if isinstance(r, str)]
                if not vals:
                    raise RpcError("nonce batch failed")
                self.nonce = max(vals)
            except Exception:
                self.nonce = int(rpc_chain(
                    self.name, "eth_getTransactionCount",
                    [self.acct.address, "pending"]), 16)

    def _ensure_fee(self, sample_data):
        if self.max_fee is not None and time.time() - self.fee_at < 60:
            return
        est = {"from": self.acct.address, "to": self.bridge,
               "value": "0x0", "data": sample_data}
        try:
            res = rpc_batch_chain(self.name, [
                ("eth_estimateGas", [est]),
                ("eth_getBlockByNumber", ["latest", False]),
                ("eth_maxPriorityFeePerGas", [])])
            if isinstance(res[0], str):
                self.gas = max(120_000, int(int(res[0], 16) * 1.3))
            base = 0
            if isinstance(res[1], dict):
                base = int(res[1].get("baseFeePerGas", "0x0"), 16)
            prio = int(res[2], 16) if isinstance(res[2], str) else 10 ** 8
        except Exception:
            base, prio = 0, 10 ** 8
            try:
                g = rpc_chain(self.name, "eth_estimateGas", [est], retries=1)
                self.gas = max(120_000, int(int(g, 16) * 1.3))
            except Exception:
                pass
            try:
                blk = rpc_chain(self.name, "eth_getBlockByNumber",
                                ["latest", False], retries=1)
                base = int(blk.get("baseFeePerGas", "0x0"), 16)
            except Exception:
                pass
        if self.gas is None:
            self.gas = 250_000
        self.prio = max(prio, 10 ** 8)
        self.max_fee = max(base * 2 + self.prio, 10 ** 9)
        self.fee_at = time.time()

    def send_bridge_in(self, amount, recipient, src_tx):
        """Send one bridgeIn without waiting. Returns dest tx hash.

        Raises on deterministic failure; ambiguous network failure raises
        AmbiguousSend carrying the computed hash (tx may have landed).
        """
        from eth_utils import to_checksum_address
        data = (selector("bridgeIn(uint256,address,bytes32)")
                + enc_uint(amount) + enc_addr(recipient) + src_tx[2:])
        self.url = endpoints_for(self.name)[0]
        self._ensure_nonce()
        self._ensure_fee(data)
        for attempt in range(2):
            tx = {"type": 2, "chainId": self.cfg["chain_id"],
                  "nonce": self.nonce, "to": to_checksum_address(self.bridge),
                  "value": 0, "data": data, "gas": self.gas,
                  "maxFeePerGas": self.max_fee,
                  "maxPriorityFeePerGas": self.prio}
            self.last_nonce = self.nonce
            _guard_log_tx(tx, signer=self.acct.address,
                          source="aigent_bridge_relayer")
            signed = self.acct.sign_transaction(tx)
            raw_bytes = bytes(signed.raw_transaction)
            raw = raw_bytes.hex()
            if not raw.startswith("0x"):
                raw = "0x" + raw
            tx_hash = "0x" + keccak(raw_bytes).hex()
            try:
                h = rpc_fast(self.url, "eth_sendRawTransaction", [raw],
                             retries=1)
                self.nonce += 1
                return h or tx_hash
            except RpcError as e:
                msg = str(e).lower()
                if "nonce too low" in msg and attempt == 0 and self.resyncs < 2:
                    self.resyncs += 1
                    self.nonce = None
                    self._ensure_nonce()
                    continue
                if ("already known" in msg or "replacement transaction" in msg
                        or "nonce too high" in msg):
                    self.nonce += 1
                    raise AmbiguousSend(tx_hash, str(e)[:160])
                raise
            except Exception as e:
                # Lost response: tx may have landed. Never blind-resubmit.
                self.nonce += 1
                raise AmbiguousSend(tx_hash, str(e)[:160])
        raise RpcError("send attempts exhausted")


class AmbiguousSend(Exception):
    def __init__(self, tx_hash, msg):
        super().__init__(msg)
        self.tx_hash = tx_hash


def batch_receipts(name, hashes):
    """{hash: receipt-or-None}; rotating endpoints, sequential fallback."""
    if not hashes:
        return {}
    try:
        res = rpc_batch_chain(name, [("eth_getTransactionReceipt", [h])
                                     for h in hashes])
        return {h: (r if isinstance(r, dict) else None)
                for h, r in zip(hashes, res)}
    except Exception:
        out = {}
        for h in hashes:
            try:
                out[h] = rpc_chain(name, "eth_getTransactionReceipt", [h],
                                   retries=1)
            except Exception:
                out[h] = None
        return out


def batch_processed(dest, src_txs):
    """{src_tx: bool} via batched eth_call (fallback sequential)."""
    calls = [("eth_call",
              [{"to": dest.bridge,
                "data": selector("processed(bytes32)") + s[2:]}, "latest"])
             for s in src_txs]
    try:
        res = rpc_batch_chain(dest.name, calls)
        if any(not isinstance(r, str) for r in res):
            raise RpcError("processed batch partial failure")
        return {s: int(r, 16) != 0 for s, r in zip(src_txs, res)}
    except Exception:
        out = {}
        for s in src_txs:
            r = rpc_chain(dest.name, "eth_call",
                          [{"to": dest.bridge,
                            "data": selector("processed(bytes32)") + s[2:]},
                           "latest"], retries=2)
            out[s] = int(r, 16) != 0
        return out


def main():
    acct, _ = load_accounts()
    deps = json.load(open("aigent_deployments.json"))
    by_cid = {v["chain_id"]: k for k, v in deps.items() if v.get("bridge")}
    names = [k for k, v in deps.items() if v.get("bridge")]
    try:
        state = json.load(open(STATE))
    except Exception:
        state = {}
    global EP_STATE
    EP_STATE = state.setdefault("_endpoints", {})
    pending = state.setdefault("_pending", {})   # src_tx -> record
    failed = state.setdefault("_failed", [])     # list of records
    relayed, errors, seen = [], [], set()
    dests = {}

    def dest(name):
        if name not in dests:
            dests[name] = Dest(name, acct, deps)
        return dests[name]

    def record_relay(rec, dest_tx, ok):
        relayed.append({
            "src": rec["src"], "dest": rec["dest"],
            "amount": rec["amount"] / 1e18, "src_tx": rec["src_tx"],
            "dest_tx": dest_tx, "ok": ok,
            "src_link": f"{deps[rec['src']].get('explorer','')}/tx/{rec['src_tx']}",
            "dest_link": f"{deps[rec['dest']].get('explorer','')}/tx/{dest_tx}"})

    def settle(sent):
        """Wait briefly for receipts of [(rec, dest_tx)]; update queues.

        Returns True if every sent tx is resolved (mined or recorded).
        Unmined txs are recorded in _pending before returning.
        """
        if not sent:
            return True
        wait_until = min(WORK_DEADLINE, time.time() + RECEIPT_WAIT_S)
        unresolved = list(sent)
        while unresolved and time.time() < wait_until:
            time.sleep(min(1.5, max(0.1, wait_until - time.time())))
            by_dest = {}
            for rec, h in unresolved:
                by_dest.setdefault(rec["dest"], []).append((rec, h))
            still = []
            for dname, items in by_dest.items():
                receipts = batch_receipts(dname,
                                          [h for _, h in items])
                for rec, h in items:
                    r = receipts.get(h)
                    if r is None:
                        still.append((rec, h))
                    elif int(r.get("status", "0x0"), 16) == 1:
                        record_relay(rec, h, True)
                        pending.pop(rec["src_tx"], None)
                    else:
                        record_relay(rec, h, False)
                        pending.pop(rec["src_tx"], None)
                        if not any(f["src_tx"] == rec["src_tx"]
                                   for f in failed):
                            failed.append({**rec, "attempts": 0,
                                           "error": "bridgeIn reverted"})
            unresolved = still
        for rec, h in unresolved:
            pending[rec["src_tx"]] = {**rec, "dest_tx": h,
                                      "sent_at": int(time.time())}
            record_relay(rec, h, None)  # ok=None: pending verification
        if unresolved:
            save_state(state)
        return True

    def send_records(records):
        """Pipeline-send records subject to caps. Returns unsent records."""
        sent, unsent = [], []
        for rec in records:
            if (len(relayed) + len(sent) >= MAX_RELAYS
                    or remaining() <= 5 or DRY_RUN):
                unsent.append(rec)
                continue
            d = dest(rec["dest"])
            if d.blocked:
                unsent.append(rec)
                continue
            try:
                h = d.send_bridge_in(rec["amount"], rec["recipient"],
                                     rec["src_tx"])
                sent.append((rec, h))
            except AmbiguousSend as e:
                sent.append((rec, e.tx_hash))
                # Lost response usually still landed: verify acceptance
                # (receipt, or pending nonce moved past ours) before
                # blocking this dest for the rest of the run.
                accepted = False
                try:
                    time.sleep(1.5)
                    res = rpc_batch_chain(d.name, [
                        ("eth_getTransactionReceipt", [e.tx_hash]),
                        ("eth_getTransactionCount",
                         [acct.address, "pending"])])
                    if isinstance(res[0], dict):
                        accepted = True
                    elif (isinstance(res[1], str)
                          and d.last_nonce is not None
                          and int(res[1], 16) > d.last_nonce):
                        accepted = True
                except Exception:
                    pass
                if not accepted:
                    d.blocked = True  # nonce uncertainty: stop this dest
                errors.append({"chain": rec["dest"],
                               "error": f"ambiguous send {e.tx_hash}: {e} "
                                        f"accepted={accepted}"})
            except Exception as e:
                errors.append({"chain": rec["dest"],
                               "error": f"send failed {rec['src_tx']}: "
                                        f"{str(e)[:160]}"})
                if "insufficient" in str(e).lower():
                    d.blocked = True
                if not any(f["src_tx"] == rec["src_tx"] for f in failed):
                    failed.append({**rec, "attempts": 0,
                                   "error": str(e)[:160]})
        settle(sent)
        return unsent

    # --- 1. Resolve pending from previous runs (no resend until proven) ---
    if pending and not DRY_RUN:
        by_dest = {}
        for src_tx, rec in list(pending.items()):
            by_dest.setdefault(rec["dest"], []).append((src_tx, rec))
        for dname, items in by_dest.items():
            if remaining() <= 10:
                break
            receipts = batch_receipts(dname,
                                      [r["dest_tx"] for _, r in items])
            for src_tx, rec in items:
                r = receipts.get(rec["dest_tx"])
                if r is not None:
                    ok = int(r.get("status", "0x0"), 16) == 1
                    record_relay(rec, rec["dest_tx"], ok)
                    del pending[src_tx]
                    if not ok and not any(f["src_tx"] == src_tx
                                          for f in failed):
                        failed.append({k: rec[k] for k in
                                       ("src", "dest", "amount",
                                        "recipient", "src_tx")}
                                      | {"attempts": 0,
                                         "error": "bridgeIn reverted"})
                elif time.time() - rec.get("sent_at", 0) > PENDING_EXPIRE_S:
                    # Never mined: only requeue if not processed on-chain.
                    try:
                        done = batch_processed(dest(dname), [src_tx])[src_tx]
                    except Exception:
                        done = True  # unknown: keep pending, never resend
                    if not done:
                        del pending[src_tx]
                        if not any(f["src_tx"] == src_tx for f in failed):
                            failed.append({k: rec[k] for k in
                                           ("src", "dest", "amount",
                                            "recipient", "src_tx")}
                                          | {"attempts": 0,
                                             "error": "pending expired"})
        save_state(state)

    # --- 2. Retry a capped slice of the failed queue ---
    if failed and not DRY_RUN and remaining() > 30:
        retry, keep = [], []
        for rec in failed:
            if (len(retry) < MAX_FAILED_RETRIES_PER_RUN
                    and rec.get("attempts", 0) < MAX_FAILED_ATTEMPTS
                    and rec["src_tx"] not in pending):
                retry.append(rec)
            elif rec.get("attempts", 0) >= MAX_FAILED_ATTEMPTS:
                errors.append({"chain": rec["dest"],
                               "error": f"dropped after retries "
                                        f"{rec['src_tx']}"})
            else:
                keep.append(rec)
        # Drop retries already processed on-chain (e.g. landed meanwhile).
        by_dest = {}
        for rec in retry:
            by_dest.setdefault(rec["dest"], []).append(rec)
        to_send = []
        for dname, items in by_dest.items():
            try:
                done = batch_processed(dest(dname),
                                       [r["src_tx"] for r in items])
            except Exception:
                done = {}
            for rec in items:
                if done.get(rec["src_tx"]):
                    record_relay(rec, rec.get("dest_tx", ""), True)
                else:
                    rec["attempts"] = rec.get("attempts", 0) + 1
                    to_send.append(rec)
                    seen.add(rec["src_tx"])
        state["_failed"] = keep
        failed = state["_failed"]
        unsent = send_records(to_send)
        for rec in unsent:  # cap/deadline: keep for next run
            if not any(f["src_tx"] == rec["src_tx"] for f in failed):
                failed.append(rec)
        save_state(state)

    # --- 3. Scan source chains (rotating order, per-chain time slice) ---
    rot = int(state.get("_rotate", 0)) % max(1, len(names))
    order = names[rot:] + names[:rot]
    state["_rotate"] = rot + 1

    def fetch_head(name):
        try:
            return name, int(rpc_chain(name, "eth_blockNumber", [],
                                       retries=2), 16)
        except Exception as e:
            return name, e

    heads = {}
    with ThreadPoolExecutor(max_workers=len(names)) as ex:
        for name, h in ex.map(fetch_head, names):
            if isinstance(h, int):
                heads[name] = h
            else:
                errors.append({"chain": name,
                               "error": f"head: {str(h)[:160]}"})

    # Lag-first: most-behind chains scan first so they heal earliest.
    def _lag(n):
        cur = (state.get(n) or {}).get("block")
        return (heads[n] - cur) if (n in heads and cur is not None) else -1
    order = sorted(order, key=_lag, reverse=True)
    scanned = {}
    for idx, name in enumerate(order):
        if remaining() <= 8 or len(relayed) >= MAX_RELAYS:
            break
        if name not in heads:
            continue
        latest = heads[name]
        rec_state = state.setdefault(name, {})
        start = rec_state.get("block")
        if start is None or start > latest + 1:
            start = max(0, latest - SEED_LOOKBACK)
            rec_state["block"] = start
        chunk = int(rec_state.get("chunk")
                    or CHUNK.get(name, DEFAULT_CHUNK))
        chunk_cap = CHUNK.get(name, MAX_CHUNK)
        chunk = max(MIN_CHUNK, min(chunk, chunk_cap))
        chains_left = len(order) - idx
        fair = remaining() / max(1, chains_left)
        chain_deadline = time.time() + max(12.0, min(45.0, fair * 1.5))
        chunks_done = 0
        try:
            while (start <= latest and chunks_done < MAX_CHUNKS_PER_CHAIN
                   and time.time() < chain_deadline and remaining() > 5
                   and len(relayed) < MAX_RELAYS):
                # Prefetch a window of chunks concurrently.
                window = []
                s = start
                while len(window) < PREFETCH and s <= latest:
                    e = min(latest, s + chunk - 1)
                    window.append((s, e))
                    s = e + 1
                bridge = deps[name]["bridge"]
                def _fetch(se):
                    try:
                        logs, covered = get_logs(name, bridge, se[0], se[1])
                        return logs, covered, None
                    except Exception as e:
                        return [], se[0] - 1, e
                with ThreadPoolExecutor(max_workers=len(window)) as ex:
                    fetched = list(ex.map(_fetch, window))
                progressed = True
                for (ws, we), (logs, covered, ferr) in zip(window, fetched):
                    if ferr is not None:
                        errors.append({"chain": name,
                                       "error": f"getLogs {ws}-{we}: "
                                                f"{str(ferr)[:160]}"})
                        progressed = False
                        break
                    if covered < we:
                        # Span was halved: learn smaller chunk, process
                        # only this chunk, refetch the rest next window.
                        chunk = max(MIN_CHUNK, covered - ws + 1)
                        rec_state["chunk"] = chunk
                    records = []
                    for log in logs:
                        src_tx = log["transactionHash"]
                        if src_tx in seen or src_tx in pending:
                            continue
                        seen.add(src_tx)
                        data = log["data"][2:]
                        if len(data) < 192:
                            continue
                        amount = int(data[0:64], 16)
                        dest_cid = int(data[64:128], 16)
                        recipient = "0x" + data[128 + 24:192]
                        dest_name = by_cid.get(dest_cid)
                        if not dest_name or amount <= 0:
                            continue
                        records.append({"src": name, "dest": dest_name,
                                        "amount": amount,
                                        "recipient": recipient,
                                        "src_tx": src_tx})
                    # Batched processed() filter, grouped by dest.
                    to_send = []
                    by_dest = {}
                    for rec in records:
                        by_dest.setdefault(rec["dest"], []).append(rec)
                    for dname, items in by_dest.items():
                        done = batch_processed(
                            dest(dname), [r["src_tx"] for r in items])
                        to_send.extend(r for r in items
                                       if not done[r["src_tx"]])
                    if DRY_RUN:
                        relayed.extend(
                            {"src": r["src"], "dest": r["dest"],
                             "amount": r["amount"] / 1e18,
                             "src_tx": r["src_tx"], "dest_tx": None,
                             "ok": "dry-run"} for r in to_send)
                        unsent = []
                    else:
                        unsent = send_records(to_send)
                    chunks_done += 1
                    if unsent:
                        # Cap/deadline/blocked mid-chunk: do not advance
                        # past unsent logs; re-scan next run (processed
                        # filter skips anything already relayed).
                        progressed = False
                        break
                    start = covered + 1
                    rec_state["block"] = start
                    save_state(state)
                    if covered < we:
                        break  # refetch remainder with learned chunk
                    if (time.time() >= chain_deadline or remaining() <= 5
                            or len(relayed) >= MAX_RELAYS):
                        progressed = False
                        break
                if not progressed:
                    break
                if sum(len(f[0]) for f in fetched) == 0 and chunk < chunk_cap:
                    # Empty window: grow span so fast chains catch up.
                    chunk = min(chunk_cap, chunk * 2)
                    rec_state["chunk"] = chunk
        except Exception as e:
            errors.append({"chain": name, "error": str(e)[:200]})
        scanned[name] = {"cursor": rec_state.get("block"), "head": latest,
                         "lag": latest - (rec_state.get("block") or latest),
                         "chunks": chunks_done}

    health = build_health(names, state, heads, errors)
    state["_health"] = health
    write_health(health)
    save_state(state)
    print(json.dumps({
        "relayed": relayed, "errors": errors, "scanned": scanned,
        "health": health, "endpoint_switches": EP_SWITCHES,
        "pending": len(pending), "failed": len(failed),
        "elapsed_s": round(time.time() - START, 1),
        "budget_s": BUDGET_S, "dry_run": DRY_RUN}, indent=1))


if __name__ == "__main__":
    main()
