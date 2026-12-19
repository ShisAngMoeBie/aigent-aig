import {autoConnect} from '@unicitylabs/sphere-sdk/connect/browser';
import {SPHERE_NETWORKS} from '@unicitylabs/sphere-sdk/connect';
import {Launch} from './curve.mjs';
let client=null,identity=null;const $=id=>document.getElementById(id);const log=m=>{$('log').textContent+=m+'\n'};
const launch=new Launch({name:'Samb Lobster',symbol:'SAMB',creator:'public'});let myTokens=0;
function render(){$('price').textContent=launch.price.toExponential(3)+' UCT';$('progress').textContent=Math.min(100,launch.realUct/85*100).toFixed(1)+'% to graduation ('+launch.realUct.toFixed(2)+'/85 UCT)';$('mine').textContent=myTokens.toLocaleString()+' SAMB'}
async function connect(){const r=await autoConnect({dapp:{name:'SambFun + SambSea',url:location.origin,description:'Public Unicity Sphere launchpad + NFT marketplace'},network:SPHERE_NETWORKS.testnet2,permissions:['identity:read','balance:read','tokens:read','sign:request','transfer:request','mint:request','payment:request','nft:mint','nft:transfer'],walletUrl:'https://sphere.unicity.network'});client=r.client;identity=r.connection.identity;$('who').textContent='Connected: '+(identity.nametag?'@'+identity.nametag:identity.directAddress||identity.chainPubkey);log('Connected testnet2');}
async function intent(a,p){if(!client)await connect();log('Wallet approval requested: '+a);const r=await client.intent(a,p);log(a+' result: '+JSON.stringify(r));return r}
$('connect').onclick=()=>connect().catch(e=>log('Connect error: '+e.message));
$('sign').onclick=()=>intent('sign_message',{message:'SambFun/SambSea public testnet2 session '+new Date().toISOString()}).catch(e=>log('Sign: '+e.message));
$('launchBtn').onclick=async()=>{try{await intent('sign_message',{message:'Launch '+$('lname').value+' ('+$('lsym').value+') on SambFun testnet2'});log('Launch signed by your wallet ✔')}catch(e){log('Launch: '+e.message)}};
$('buy').onclick=async()=>{const uct=parseFloat($('amt').value);try{await intent('sign_message',{message:`Buy SAMB with ${uct} UCT on SambFun curve (testnet2)`});const q=launch.buy(uct);myTokens+=q.tokens;render();log('Curve buy recorded: '+q.tokens.toLocaleString()+' SAMB')}catch(e){log('Buy: '+e.message)}};
$('sell').onclick=async()=>{const t=myTokens/2;if(!t)return log('Nothing to sell');try{await intent('sign_message',{message:`Sell ${t} SAMB on SambFun curve (testnet2)`});const q=launch.sell(t);myTokens-=t;render();log('Curve sell: '+q.uct+' UCT')}catch(e){log('Sell: '+e.message)}};
$('mintNft').onclick=()=>intent('mint_nft',{content:{kind:'metadata',name:$('nftName').value,description:'Minted via SambSea on Unicity Sphere testnet2',image:null,animation_url:null,external_url:location.href,attributes:[{trait_type:'Marketplace',value:'SambSea'}],collection:'SambSea Genesis',collection_id:null},sign:true}).catch(e=>log('Mint NFT: '+e.message+' (code '+(e.code||'')+')'));
$('listNft').onclick=()=>intent('sign_message',{message:'List NFT '+$('nftId').value+' for '+$('nftPrice').value+' UCT on SambSea testnet2'}).then(()=>log('Listing signed ✔')).catch(e=>log('List: '+e.message));
$('offer').onclick=()=>intent('payment_request',{to:$('seller').value,amount:String(Math.round(parseFloat($('nftPrice').value)*1e18)),coinId:'f581d30f593e4b369d684a4563b5246f07b1d265f7178a2c0a82b81f39c24dc0',message:'SambSea offer for NFT '+$('nftId').value}).catch(e=>log('Offer: '+e.message));
render();
