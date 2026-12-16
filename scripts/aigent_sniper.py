#!/usr/bin/env python3
"""AIG buy/sell sniper: own pool, EOA, daily 25% native quota/chain.
All deployed testnet chains run, including Arc/Robinhood (user instruction
2026-12-16; note Arc/Robinhood terms may restrict spam/overburden activity).
State aigent_sniper_state.json.
Each run: per chain alternating buy/sell tiny amounts, quota reserved gas+value.
Optional argv: chain names to run only those chains.

Speed (2026-12-16 fix, was >280s sequential): chains in parallel threads;
per chain only ~3 HTTP round-trips (batched JSON-RPC preflight: nonce +
gasPrice + block + priority fee [+ balance on a new day], sendRaw, brief
receipt poll); fast RPC (8s timeout, <=3 tries); fixed gas 400k (no
estimateGas; a sell used 247,832 gas); non-blocking lock so overlapping
cron runs exit immediately; 100s collection deadline, hard exit after
save/print, so a run always finishes <120s even if an RPC hangs.
Measured 2026-12-16: 30.0s and 35.9s, all 11 chains ok (was >280s).
"""
import json, os, sys, time, datetime, fcntl, threading, gzip, urllib.request
os.chdir(os.path.expanduser("~/workspace/flop-airdrop"))
import deploy_aigent as D  # noqa: F401  (extends smuse_lib.CHAINS)
import smuse_lib
from smuse_lib import CHAINS, MAIN, enc_addr, enc_uint, load_accounts, selector

_UA = smuse_lib.UA
GAS = 400000  # sell used 247,832 gas on Hoodi; 250k was out-of-gas
EXCLUDE = set()
ONLY = set(sys.argv[1:])
STATE = "aigent_sniper_state.json"
DEADLINE_S = 100
FALLBACK_RPC = {"sepolia": "https://sepolia.gateway.tenderly.co"}

def _post(url, payload, timeout=8):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=_UA)
    resp = urllib.request.urlopen(req, timeout=timeout)
    data = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip":
        data = gzip.decompress(data)
    return json.loads(data)

def fast_rpc(url, method, params, retries=3):
    last = None
    for i in range(max(1, min(retries, 3))):
        try:
            out = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in out:
                raise RuntimeError(f"{method}: {out['error']}")
            return out["result"]
        except RuntimeError:
            raise
        except Exception as e:
            last = e
            time.sleep(0.5 * (i + 1))
    raise last

def batch_rpc(url, calls):
    """calls=[(method,params),...] -> [result-or-Exception,...], one HTTP trip.
    Falls back to sequential fast_rpc if the endpoint rejects batches."""
    payload = [{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
               for i, (m, p) in enumerate(calls)]
    last = None
    for i in range(3):
        try:
            out = _post(url, payload)
            if not isinstance(out, list):
                raise RuntimeError("batch not supported")
            by_id = {o.get("id"): o for o in out}
            res = []
            for j, (m, _p) in enumerate(calls):
                o = by_id.get(j, {})
                if "error" in o:
                    res.append(RuntimeError(f"{m}: {o['error']}"))
                else:
                    res.append(o.get("result"))
            return res
        except RuntimeError:
            break
        except Exception as e:
            last = e
            time.sleep(0.5 * (i + 1))
    if last is not None and not isinstance(last, RuntimeError):
        # network-level failure after retries: surface it, don't hammer
        raise last
    return [fast_rpc(url, m, p) for m, p in calls]

def load():
    try: return json.load(open(STATE))
    except Exception: return {}

def save(s):
    json.dump(s, open(STATE + ".tmp", "w"), indent=1)
    os.replace(STATE + ".tmp", STATE)

def run_chain(name, rec, acct, day):
    """Returns (result_str, day_dict). day is a copy; caller merges."""
    from eth_utils import to_checksum_address, keccak
    cfg = CHAINS[name]
    url = cfg["rpc"]
    calls = [("eth_getTransactionCount", [acct.address, "pending"]),
             ("eth_gasPrice", []),
             ("eth_getBlockByNumber", ["latest", False]),
             ("eth_maxPriorityFeePerGas", [])]
    if "start" not in day:
        calls.append(("eth_getBalance", [acct.address, "latest"]))
    try:
        nonce_r, gp_r, block_r, prio_r, *rest = batch_rpc(url, calls)
    except Exception:
        fb = FALLBACK_RPC.get(name)
        if not fb:
            raise
        url = fb  # use fallback for the send/receipt too
        nonce_r, gp_r, block_r, prio_r, *rest = batch_rpc(url, calls)
    for r in (nonce_r, gp_r, block_r):
        if isinstance(r, Exception):
            raise r
    nonce = int(nonce_r, 16)
    gp = int(gp_r, 16)
    if rest:
        if isinstance(rest[0], Exception):
            raise rest[0]
        bal = int(rest[0], 16)
        day.update(start=bal, quota=bal // 4, reserved=0, count=0, toggle=False)
    buy_amt = int(0.00001 * 10**18) if name not in ("dogeos", "x1") else int(0.01 * 10**18)
    if name == "polygon_amoy":
        buy_amt = int(0.0001 * 10**18)
    cost = GAS * max(gp, 1) + buy_amt
    if day["reserved"] + cost > day["quota"]:
        return "quota reached", day
    base = int((block_r or {}).get("baseFeePerGas", "0x0"), 16)
    prio = 10**8 if isinstance(prio_r, Exception) or prio_r is None else int(prio_r, 16)
    prio = max(prio, 1_100_000_000)  # X1 minimum tip is 1 gwei
    max_fee = max(base * 2 + prio, prio + 10**9)
    dl = int(time.time()) + 3600
    day["toggle"] = not day.get("toggle", False)
    if day["toggle"]:
        data = (selector("swapExactETHForTokens(uint256,address[],address,uint256)")
                + enc_uint(0) + enc_uint(128) + enc_addr(MAIN) + enc_uint(dl)
                + enc_uint(2) + enc_addr(rec["wrapped"]) + enc_addr(rec["token"]))
        value, kind = buy_amt, "buy"
    else:
        data = (selector("swapExactTokensForETH(uint256,uint256,address[],address,uint256)")
                + enc_uint(10 * 10**18) + enc_uint(0) + enc_uint(160) + enc_addr(MAIN)
                + enc_uint(dl) + enc_uint(2) + enc_addr(rec["token"]) + enc_addr(rec["wrapped"]))
        value, kind = 0, "sell"
    h = None
    for attempt in range(2):
        tx = {"type": 2, "chainId": cfg["chain_id"], "nonce": nonce,
              "to": to_checksum_address(rec["router"]), "value": value,
              "data": data, "gas": GAS,
              "maxFeePerGas": max_fee, "maxPriorityFeePerGas": prio}
        smuse_lib._guard_log_tx(tx, signer=acct.address,
                                source="aigent_sniper.run_chain")
        signed = acct.sign_transaction(tx)
        raw = "0x" + bytes(signed.raw_transaction).hex()
        tx_hash = "0x" + keccak(bytes(signed.raw_transaction)).hex()
        try:
            h = fast_rpc(url, "eth_sendRawTransaction", [raw], retries=1)
            break
        except Exception as e:
            # tx may have landed despite the error; check before any retry
            landed = None
            for _ in range(3):
                time.sleep(1)
                try:
                    landed = fast_rpc(url, "eth_getTransactionReceipt", [tx_hash])
                except Exception:
                    landed = None
                if landed:
                    break
            if landed:
                h = tx_hash
                break
            if "nonce too low" in str(e).lower() and attempt == 0:
                # volume engine shares this EOA; resync and retry once
                nonce = int(fast_rpc(url, "eth_getTransactionCount",
                                     [acct.address, "pending"]), 16)
                continue
            raise
    # brief receipt poll only (parallel, ~6s wall-clock max)
    ok = "pending"
    for _ in range(2):
        time.sleep(3)
        try:
            r = fast_rpc(url, "eth_getTransactionReceipt", [h])
        except Exception:
            r = None
        if r:
            ok = int(r["status"], 16) == 1
            break
    day["reserved"] += cost
    day["count"] += 1
    day["last_tx"] = h
    day["last_kind"] = kind
    return (f"{kind} ok={ok} tx={h} count={day['count']} "
            f"reserved={day['reserved']/1e18:.6f}/{day['quota']/1e18:.6f}"), day

def main():
    t0 = time.time()
    _lock = open("aigent_sniper.lock", "w")
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"skipped": "previous run still active"}))
        return
    acct, _ = load_accounts()
    deps = json.load(open("aigent_deployments.json"))
    st = load()
    today = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y-%m-%d")
    day_all = st.setdefault(today, {})
    jobs = [(n, r) for n, r in deps.items()
            if n not in EXCLUDE and (not ONLY or n in ONLY)
            and r.get("router") and r.get("pair")]
    out = {}
    def worker(name, rec):
        ct = time.time()
        try:
            res, day = run_chain(name, rec, acct, dict(day_all.get(name, {})))
        except Exception as e:
            res, day = "error " + str(e)[:200], None
        out[name] = (f"{res} [{time.time()-ct:.1f}s]", day)
    threads = [threading.Thread(target=worker, args=(n, r), daemon=True)
               for n, r in jobs]
    for t in threads:
        t.start()
    deadline = t0 + DEADLINE_S
    for t in threads:
        t.join(max(0, deadline - time.time()))
    results = {}
    for name, _rec in jobs:
        if name in out:
            res, day = out[name]
            results[name] = res
            if day is not None:
                day_all[name] = day
        else:
            results[name] = f"timeout >{DEADLINE_S}s (tx may land, uncounted)"
    save(st)
    results["_elapsed_s"] = round(time.time() - t0, 1)
    print(json.dumps(results, indent=1), flush=True)
    # daemon threads may still be stuck on a hung RPC; exit hard so the
    # cron run itself never exceeds the deadline by more than save/print.
    os._exit(0)

if __name__ == "__main__":
    main()
