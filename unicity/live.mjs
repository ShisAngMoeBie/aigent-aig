import {Sphere,TokenRegistry,getCoinIdBySymbol} from '@unicitylabs/sphere-sdk';
import {createNodeProviders,createWalletApiProviders} from '@unicitylabs/sphere-sdk/impl/nodejs';
import fs from 'node:fs';
try{for(const l of fs.readFileSync(new URL('./.env.local',import.meta.url),'utf8').split(/\n/)){const i=l.indexOf('=');if(i>0)process.env[l.slice(0,i)]??=l.slice(i+1).trim();}}catch{}
const NETWORK='testnet2';
const base=createNodeProviders({network:NETWORK,dataDir:'./wallet-data',oracle:{apiKey:process.env.UNICITY_ORACLE_KEY}});
const {sphere,created}=await Sphere.init({...createWalletApiProviders(base,{baseUrl:'https://wallet-api.unicity.network',network:NETWORK,deviceId:'sambfun-sambsea-1'}),network:NETWORK,autoGenerate:true,market:true});
const out={network:NETWORK,created,identity:sphere.identity,steps:{}};
try{
 await TokenRegistry.waitForReady(); const coinId=getCoinIdBySymbol('UCT'); out.coinId=coinId;
 out.steps.mintUct=await sphere.payments.mint(coinId,1000000n);
 out.steps.mintNft=await sphere.payments.mintNft({content:{kind:'metadata',name:'Samb Lobster #1',description:'SambSea genesis collection on Unicity Sphere testnet2',image:null,animation_url:null,external_url:'https://shisangmoebie.github.io/SambFun/',attributes:[{trait_type:'Collection',value:'SambSea Genesis'},{trait_type:'Network',value:'testnet2'}],collection:'SambSea Genesis',collection_id:null},sign:true});
 out.steps.assets=await sphere.payments.assets(); out.steps.coinless=sphere.payments.coinless();
 try{out.steps.listNft=await (sphere.market??(()=>{throw Error('sphere.market null: enable market:true in Sphere.init')})()).postIntent({description:'SambSea: Samb Lobster #1 NFT listed for 1 UCT (testnet2) token '+(out.steps.mintNft.tokenId||''),intentType:'sell',category:'nft',price:1,currency:'UCT',expiresInDays:7})}catch(e){out.steps.listNft={error:String(e.message||e)}}
 try{out.steps.launchIntent=await (sphere.market??(()=>{throw Error('sphere.market null: enable market:true in Sphere.init')})()).postIntent({description:'SambFun: SAMB bonding-curve launch on Unicity Sphere testnet2, graduation at 85 UCT',intentType:'sell',category:'token-launch',price:0.00000003,currency:'UCT',expiresInDays:7})}catch(e){out.steps.launchIntent={error:String(e.message||e)}}
}catch(e){out.error=String(e.stack||e)}
fs.writeFileSync('live-result.json',JSON.stringify(out,(k,v)=>typeof v==='bigint'?v.toString():v,2));
console.log(JSON.stringify(out,(k,v)=>typeof v==='bigint'?v.toString():v,2));
await sphere.destroy(); TokenRegistry.destroy();
