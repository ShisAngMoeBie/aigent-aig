#!/usr/bin/env python3
"""aiGent Stellar — agent payment escrow on Stellar testnet.
An AI agent locks testnet XLM in a native Claimable Balance (escrow) for a
service agent; the service claims it after delivering work. Zero cost: fresh
testnet accounts funded by Friendbot. No mainnet, no real funds.
"""
import json, sys, time, urllib.request
from stellar_sdk import Keypair, Network, Server, TransactionBuilder, Asset, Claimant, ClaimPredicate

HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org/?addr={}"

def friendbot(pub):
    req=urllib.request.Request(FRIENDBOT.format(pub), headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def submit(server, tx):
    return server.submit_transaction(tx)

def main():
    server = Server(HORIZON)
    agent = Keypair.random()      # payer AI agent
    service = Keypair.random()    # payee service agent
    print("agent  ", agent.public_key)
    print("service", service.public_key)
    for kp in (agent, service):
        friendbot(kp.public_key)
    time.sleep(2)
    results = {"network": "stellar-testnet", "agent": agent.public_key, "service": service.public_key}

    # 1) Service registers itself on-chain (manage_data)
    acct = server.load_account(service.public_key)
    tx = (TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
          .append_manage_data_op("aiGent:service", "inference-v1")
          .append_manage_data_op("aiGent:price_xlm", "10")
          .set_timeout(60).build())
    tx.sign(service)
    r = submit(server, tx); results["register_tx"] = r["hash"]; print("register", r["hash"])

    # 2) Agent escrows 10 XLM as a Claimable Balance for the service
    acct = server.load_account(agent.public_key)
    claimant = Claimant(destination=service.public_key, predicate=ClaimPredicate.predicate_unconditional())
    tx = (TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
          .append_create_claimable_balance_op(asset=Asset.native(), amount="10", claimants=[claimant])
          .add_text_memo("aiGent escrow")
          .set_timeout(60).build())
    tx.sign(agent)
    r = submit(server, tx); results["escrow_tx"] = r["hash"]; print("escrow  ", r["hash"])
    time.sleep(3)
    # find balance id
    cbs = server.claimable_balances().for_claimant(service.public_key).call()
    bid = cbs["_embedded"]["records"][0]["id"]
    results["claimable_balance_id"] = bid; print("balance_id", bid)

    # 3) Service delivers, then claims the escrow
    acct = server.load_account(service.public_key)
    tx = (TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
          .append_claim_claimable_balance_op(balance_id=bid)
          .add_text_memo("aiGent settled")
          .set_timeout(60).build())
    tx.sign(service)
    r = submit(server, tx); results["claim_tx"] = r["hash"]; print("claim   ", r["hash"])

    for name, kp in (("agent", agent), ("service", service)):
        a = server.accounts().account_id(kp.public_key).call()
        bal = [b["balance"] for b in a["balances"] if b["asset_type"] == "native"][0]
        results[name + "_balance_xlm"] = bal; print(name, "balance", bal, "XLM")
    print(json.dumps(results, indent=2))
    return results

if __name__ == "__main__":
    main()
