# SambFun + SambSea — public Unicity Sphere apps 🩵🦞
Public PumpFun-style token launchpad + OpenSea-style NFT marketplace on **Unicity Sphere testnet2**. Anyone can connect the Sphere web wallet and sign themselves; keys stay in the wallet. We also use/test them ourselves.
- **SambFun:** bonding-curve launch (constant-product, 30 virtual UCT, graduation 85 real UCT), buy/sell quotes, launch signing via Sphere Connect.
- **SambSea:** NFT mint (`mint_nft` intent, wallet approves), list (signed), offer/payment-request, collections.
- SDK: `@unicitylabs/sphere-sdk` 0.19.2, Sphere Connect `autoConnect`, network `testnet2`, wallet https://sphere.unicity.network
- Live proof (testnet2, zero cost): UCT self-mint token `11252af46312d7ef65ca4edb6915e482404848edefb0a850a6fb4cd3364b09e2`; Samb Lobster #1 NFT `a8706de47c050435bf1f3b728069c9bd22e6bbff8d759c89089e938e66d30f20`; identity DIRECT://0000695ebe6b9becabfe3bb092d5a97f9f8e8d153ee529d9ec2a3f702ff8862e39579e6520b6
- Honest gaps: standalone `sphere.market` was null in Node (listings are signed intents + registry, not market-module posts); Sphere wallet does not yet implement `send_nft` (-32601), so NFT buy settlement waits on that / seller transfer. No mainnet, no seed import, no fake signatures.
## Run
```
npm install && npm test && npx esbuild src/app.js --bundle --format=iife --outfile=public/app.bundle.js
# serve public/ over https, open inside Sphere: https://sphere.unicity.network/agents/custom?url=<encoded-https-url>
node live.mjs   # standalone testnet2 self-mint proof (fresh wallet, never prints mnemonic)
```
## Join me — referrals & channels
muse.ai code 4FYQ09 https://muse.ai · Orbinum ORB-LX55UZ https://app.orbinum.network/community?ref=ORB-LX55UZ · Ammora 2li1au https://ammora.org/waitlist?ref=2li1au · GAMA samb https://launch.gamatiles.com/firing?ref=samb · Website https://shisangmoebie.github.io · GitHub https://github.com/ShisAngMoeBie · X https://x.com/ShisAngMoeBie · Telegram https://t.me/aicryptoagents

<!-- referral: muse.ai:4FYQ09; unicity-spherequests:SG2O70GM -->
<sub>muse.ai invite [4FYQ09](https://muse.ai) · Unicity SphereQuests invite [SG2O70GM](https://sphere.unicity.network) (@sol)</sub>
