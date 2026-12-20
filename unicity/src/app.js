import {autoConnect} from '@unicitylabs/sphere-sdk/connect/browser';
import {SPHERE_NETWORKS} from '@unicitylabs/sphere-sdk/connect';
import {Launch} from './curve.mjs';
const GENESIS='a8706de47c050435bf1f3b728069c9bd22e6bbff8d759c89089e938e66d30f20';
let client=null,identity=null,mode='buy';
const inIframe=(()=>{try{return window.parent!==window}catch(e){return true}})();
const $=id=>document.getElementById(id);
const log=m=>{$('log').textContent+=m+'\n';$('log').scrollTop=1e9};
const launch=new Launch({name:'Samb Lobster',symbol:'SAMB',creator:'public'});let myTokens=0;
const fmt=n=>Number(n).toLocaleString(undefined,{maximumFractionDigits:Math.abs(n)>=1000?0:6});
function humanPrice(p){return p<0.001?(p*1e9).toFixed(1)+' nano-UCT':fmt(p)+' UCT'}
function step(n){document.querySelectorAll('#stepper span').forEach(s=>{const i=+s.dataset.s;s.className=i<n?'done':i===n?'on':''})}
function render(){
  $('price').textContent=humanPrice(launch.price);$('price').title=launch.price.toExponential(3)+' UCT';
  $('rawPrice').textContent=launch.price.toExponential(3)+' UCT';
  const pct=Math.min(100,launch.realUct/85*100);
  $('progress').textContent=pct.toFixed(1)+'% to graduation ('+launch.realUct.toFixed(2)+'/85 UCT)';
  $('barFill').style.width=pct+'%';
  $('mine').textContent=fmt(myTokens)+' SAMB';$('mine2').textContent=fmt(myTokens)+' SAMB';
  $('modeBuy').setAttribute('aria-pressed',mode==='buy');$('modeSell').setAttribute('aria-pressed',mode==='sell');
  $('amtUnit').textContent=mode==='buy'?'UCT':'SAMB';
  $('trade').textContent=mode==='buy'?'Buy SAMB (Sphere sign)':'Sell SAMB (Sphere sign)';
  $('trade').disabled=mode==='sell'&&myTokens<=0;
  const chips=mode==='buy'?[0.5,1,5]:[25,50,'MAX'];
  $('chips').innerHTML=chips.map(c=>'<button type="button" data-chip="'+c+'">'+(mode==='buy'?c+' UCT':c+(c==='MAX'?'':'%'))+'</button>').join('');
  document.querySelectorAll('[data-chip]').forEach(b=>b.onclick=()=>{const c=b.dataset.chip;
    $('amt').value=mode==='buy'?c:(c==='MAX'?myTokens:myTokens*Number(c)/100);estimate()});
  estimate();
}
function estimate(){const a=parseFloat($('amt').value);const el=$('estimate');
  if(!isFinite(a)||a<=0){el.textContent='Enter an amount to see the estimate.';return}
  try{el.textContent=mode==='buy'?'Est. out: ~'+fmt(launch.quoteBuy(a).tokens)+' SAMB'
    :'Est. out: ~'+fmt(launch.quoteSell(a).uct)+' UCT'}catch(e){el.textContent='Estimate unavailable: '+e.message}}
async function connect(){
  log(inIframe?'Connecting via Sphere iframe…':'Opening Sphere wallet tab… approve there, then approve the action in that same tab');
  const r=await autoConnect({dapp:{name:'SambFun + SambSea',url:location.origin,description:'Public Unicity Sphere launchpad + NFT marketplace'},network:SPHERE_NETWORKS.testnet2,permissions:['identity:read','balance:read','tokens:read','sign:request','transfer:request','mint:request','payment:request','nft:mint'],walletUrl:'https://sphere.unicity.network',timeout:120000,intentTimeout:120000});
  client=r.client;identity=r.connection.identity;
  const who=identity.nametag?'@'+identity.nametag:(identity.directAddress||identity.chainPubkey||'connected');
  $('who').textContent='Connected: '+who;$('who2').textContent='Connected: '+who;$('whoChip').textContent=who;
  log('Connected testnet2 via '+r.transport);
}
const friendly=e=>{const m=String((e&&e.message)||e);
  if(/popup|blocked/i.test(m))return 'Sphere popup was blocked — allow pop-ups for this site, or tap Open inside Sphere. Nothing was sent.';
  if(/timeout/i.test(m))return 'Sphere approval timed out — tap again and approve in the Sphere tab. Nothing was sent.';
  if((e&&e.code)===-32601||m.includes('-32601')||/not implemented|method not found/i.test(m))return 'Sphere wallet does not implement send_nft yet (-32601) — NFT settlement pending: use Make offer/payment request, seller transfers when supported. Nothing was sent.';
  return m};
// Popup fix: a standalone client points at the popup window opened during
// connect; once that tab closes, intents postMessage into a dead window and
// no popup ever appears. So standalone actions always reconnect inside the
// click (window.open stays in the user-activation task), iframe reuses client.
async function intent(a,p){step(1);log('Wallet approval requested: '+a+(inIframe?'':' — Sphere tab opening, approve there'));
  if(!inIframe||!client)await connect();step(2);
  const r=await client.intent(a,p);step(3);log(a+' result: '+JSON.stringify(r));return r}
const guard=fn=>async()=>{try{await fn()}catch(e){step(0);log('Error: '+friendly(e))}};
$('connect').onclick=guard(connect);
$('whoChip').onclick=()=>{if(!identity)guard(connect)();else switchTab('portfolio')};
$('sign').onclick=guard(()=>intent('sign_message',{message:'SambFun/SambSea public testnet2 session '+new Date().toISOString()}));
$('launchBtn').onclick=guard(async()=>{if(!$('lname').value.trim()||!$('lsym').value.trim())return log('Enter token name + symbol');
  await intent('sign_message',{message:'Launch '+$('lname').value+' ('+$('lsym').value+') on SambFun testnet2'});
  log('Launch signed by your wallet ✔');closeModals()});
$('modeBuy').onclick=()=>{mode='buy';$('amt').value=1;render()};
$('modeSell').onclick=()=>{mode='sell';$('amt').value=myTokens/2||0;render()};
$('amt').oninput=estimate;
$('trade').onclick=guard(async()=>{const a=parseFloat($('amt').value);
  if(!isFinite(a)||a<=0)return log('Enter amount > 0');
  if(mode==='buy'){await intent('sign_message',{message:`Buy SAMB with ${a} UCT on SambFun curve (testnet2)`});
    const q=launch.buy(a);myTokens+=q.tokens;log('Curve buy recorded: '+fmt(q.tokens)+' SAMB')}
  else{if(a>myTokens)return log('Sell amount exceeds your curve balance');
    await intent('sign_message',{message:`Sell ${a} SAMB on SambFun curve (testnet2)`});
    const q=launch.sell(a);myTokens-=a;log('Curve sell: '+fmt(q.uct)+' UCT')}
  render()});
$('mintNft').onclick=guard(async()=>{if(!$('nftName').value.trim())return log('Enter NFT name');
  await intent('mint_nft',{content:{kind:'metadata',name:$('nftName').value,description:'Minted via SambSea on Unicity Sphere testnet2',image:null,animation_url:null,external_url:location.href,attributes:[{trait_type:'Marketplace',value:'SambSea'}],collection:'SambSea Genesis',collection_id:null},sign:true});
  log('Mint submitted ✔ Indexing may take a moment.');closeModals()});
$('listNft').onclick=guard(async()=>{if(!$('nftId').value.trim())return log('Enter NFT tokenId to list');
  if(!(parseFloat($('nftPrice').value)>0))return log('Enter list price > 0 UCT');
  await intent('sign_message',{message:'List NFT '+$('nftId').value+' for '+$('nftPrice').value+' UCT on SambSea testnet2'});
  log('Listing signed ✔ (signed intent; market post needs market module)')});
$('offer').onclick=guard(async()=>{if(!$('seller').value.trim())return log('Enter seller @nametag');
  if(!(parseFloat($('nftPrice').value)>0))return log('Enter price > 0');
  await intent('payment_request',{to:$('seller').value,amount:String(Math.round(parseFloat($('nftPrice').value)*1e18)),coinId:'f581d30f593e4b369d684a4563b5246f07b1d265f7178a2c0a82b81f39c24dc0',message:'SambSea offer for NFT '+$('nftId').value})});
// GATED 2026-12-20: official Sphere docs/example confirm send_nft is declared
// but the Sphere wallet answers -32601, so NFT buy cannot settle. Keep disabled.
$('buyNft').disabled=true;
$('buyNft').onclick=()=>log('NFT Buy disabled — settlement pending: Sphere send_nft returns -32601. Nothing was sent. Use Make offer / payment request.');
// Tabs / modals / sheets
function switchTab(name){document.querySelectorAll('nav.tabs button').forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===name));
  ['launchpad','nfts','portfolio'].forEach(t=>$('tab-'+t).hidden=t!==name)}
document.querySelectorAll('nav.tabs button').forEach(b=>b.onclick=()=>switchTab(b.dataset.tab));
const open=id=>$(id).classList.add('open');
function closeModals(){document.querySelectorAll('.modal').forEach(m=>m.classList.remove('open'))}
$('openLaunch').onclick=()=>open('launchModal');
$('openMint').onclick=$('openMint2').onclick=()=>open('mintModal');
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=closeModals);
document.querySelectorAll('.modal').forEach(m=>m.addEventListener('click',e=>{if(e.target===m)closeModals()}));
document.querySelectorAll('[data-sheet]').forEach(b=>b.onclick=()=>{
  $('sheetTitle').textContent={buy:'Buy NFT — settlement pending (disabled)',offer:'Make offer',list:'List / Transfer NFT'}[b.dataset.sheet];
  if(b.dataset.sheet!=='list')$('nftId').value=GENESIS;open('nftSheet')});
$('dismissBanner').onclick=()=>$('nftBanner').hidden=true;
const copy=async(t,label)=>{try{await navigator.clipboard.writeText(t);log(label+' copied ✔')}catch(e){log(label+': '+t)}};
$('copyGenesis').onclick=()=>copy(GENESIS,'Genesis NFT ID');
$('copyWho').onclick=()=>copy(identity?(identity.nametag?'@'+identity.nametag:(identity.directAddress||identity.chainPubkey||'')):'not connected','Wallet id');
const os=$('openSphere');if(inIframe)os.style.display='none';
else os.href='https://sphere.unicity.network/agents/custom?url='+encodeURIComponent(location.href);
render();step(0);
log(inIframe?'Running inside Sphere iframe — approvals appear in Sphere.':'Standalone mode — each action opens a fresh Sphere tab for approval. Or tap Open inside Sphere (recommended).');
