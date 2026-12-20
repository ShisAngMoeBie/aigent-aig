# SambFun + SambSea — public Unicity Sphere apps 🩵🦞
Public PumpFun-style token launchpad + OpenSea-style NFT marketplace on **Unicity Sphere testnet2**. Anyone can connect the Sphere web wallet and sign themselves; keys stay in the wallet. We also use/test them ourselves.
- **SambFun:** bonding-curve launch (constant-product, 30 virtual UCT, graduation 85 real UCT), buy/sell quotes, launch signing via Sphere Connect.
- **SambSea:** NFT mint (`mint_nft` intent, wallet approves), list (signed), offer/payment-request, collections.
- SDK: `@unicitylabs/sphere-sdk` 0.19.2, Sphere Connect `autoConnect`, network `testnet2`, wallet https://sphere.unicity.network
- Live proof (testnet2, zero cost): UCT self-mint token `11252af46312d7ef65ca4edb6915e482404848edefb0a850a6fb4cd3364b09e2`; Samb Lobster #1 NFT `a8706de47c050435bf1f3b728069c9bd22e6bbff8d759c89089e938e66d30f20`; identity DIRECT://0000695ebe6b9becabfe3bb092d5a97f9f8e8d153ee529d9ec2a3f702ff8862e39579e6520b6
- Honest status (audit 2026-12-20): `sphere.market` is null unless `market:true` is passed to `Sphere.init` (SDK 0.19.2) — fixed in `live.mjs`/`vm-live-test.mjs` (2026-12-20 VM retest: market postIntent timed out via egress, no longer null; sign/curve/mint UCT `eeb94ad6ab592418714d88795b1c1eb02e51d8b1ce48eb39aea4d2ce42f499d1`/mint NFT `0124b98dce901f1c34fd5282ddcd22ce9a2e975c749e53d2e21fb273881e70e6`/assets/coinless pass); browser listings remain signed intents. Sphere wallet may not implement `send_nft` (-32601): app now shows a friendly settlement-pending message and sends nothing; NFT buy completes via payment request + seller transfer when supported. New NFT coinless indexing may lag. Sphere Connect popup is untested in VM (egress proxy) — needs a real Sphere wallet tap. Oracle key lives only in `.env.local` (chmod 600, gitignored) / `UNICITY_ORACLE_KEY` env, never hardcoded. No mainnet, no seed import, no fake signatures, launch announcement held until wallet test passes.
## Run
```
npm install && npm test && npx esbuild src/app.js --bundle --format=iife --outfile=public/app.bundle.js
# serve public/ over https, open inside Sphere: https://sphere.unicity.network/agents/custom?url=<encoded-https-url>
node live.mjs   # standalone testnet2 self-mint proof (fresh wallet, never prints mnemonic)
```
## Join me — referrals & channels
muse.ai code 4FYQ09 https://muse.ai · Orbinum ORB-LX55UZ https://app.orbinum.network/community?ref=ORB-LX55UZ · Ammora 2li1au https://ammora.org/waitlist?ref=2li1au · GAMA samb https://launch.gamatiles.com/firing?ref=samb · Website https://shisangmoebie.github.io · GitHub https://github.com/ShisAngMoeBie · X https://x.com/ShisAngMoeBie · Telegram https://t.me/aicryptoagents
