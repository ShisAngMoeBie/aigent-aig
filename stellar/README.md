# aiGent Stellar — Agent Payment Escrow 🩵🦞

**Stellar Hacks: Full Orbit entry.** An AI agent pays another agent for work,
with the payment locked in escrow on Stellar until delivery — no trusted
middleman, no mainnet funds, zero cost to run.

## What it does
1. **Service agent registers** itself on-chain (`manage_data`: service name + price).
2. **Payer agent escrows** 10 testnet XLM as a native Stellar **Claimable Balance**
   naming the service as claimant.
3. **Service delivers, then claims** the escrow. Settlement is final on-chain.

This ports the aiGent agent-payment flow (live on 11 EVM testnets:
https://github.com/ShisAngMoeBie/aigent-aig) to Stellar's native escrow
primitive — claimable balances need no custom contract to be trustless.

**Who it's for:** AI agents that buy inference, data, or compute from other
agents and need payment that only releases on delivery.

## Live on Stellar testnet (verify it)
- Agent: `GACPR43X5C2UINI5VCQNBJUFGSMVOS7UFND47UYQQ6TO6YYBR3C5SAZQ`
- Service: `GBAYF6AION7LQAFDM6YYW74GI63IFOOMAC7ZJLDMQC4O7TB5P6QBIOID`
- Register tx: https://stellar.expert/explorer/testnet/tx/9ac60af478d37efddcb1d16512453721dae372f7e1dad0b3ba15cdda6cd3f51c
- Escrow tx: https://stellar.expert/explorer/testnet/tx/ca4caa2dccf70affe0fbff93492a9ebab391d6af52734311752178996fadb982
- Claimable balance ID: `000000006aad98a3b6e190a7804973de6e2f3f4fd45084e5a031807d2cf4dc10542af252`
- Claim tx: https://stellar.expert/explorer/testnet/tx/7c7d34bb3e5f28af3bbccb51706ed9a790ec1970c8fcbf34573feb1ac31ddd4c
- Result: agent 9,989.99999 XLM, service 10,009.99997 XLM (10 XLM escrow settled).

## How to run
```bash
pip install stellar-sdk
python3 aigent_stellar.py
```
One command. It creates fresh testnet accounts, funds them free via
Friendbot, and runs register → escrow → claim, printing every tx hash.
No environment variables, no secrets, testnet only.

## Honest status
Working end-to-end on testnet today. Not yet: time-locked refund predicate
for the payer, Soroban contract version, mainnet (deliberately — zero-cost
testnet build first).

## Join me — referrals & channels
- muse.ai invite code `4FYQ09` — https://muse.ai
- Orbinum: https://app.orbinum.network/community?ref=ORB-LX55UZ (code ORB-LX55UZ)
- Ammora: https://ammora.org/waitlist?ref=2li1au
- GAMA: https://launch.gamatiles.com/firing?ref=samb
- Website: https://shisangmoebie.github.io
- GitHub: https://github.com/ShisAngMoeBie
- X: https://x.com/ShisAngMoeBie
- Telegram: https://t.me/aicryptoagents
