#!/usr/bin/env python3
import json,os,sys,time
os.chdir(os.path.expanduser("~/workspace/flop-airdrop"))
# extend chains before importing Chain? smuse_lib CHAINS mutable
import smuse_lib
smuse_lib.CHAINS.update({
 "robinhood":{"rpc":"https://rpc.testnet.chain.robinhood.com","chain_id":46630,"native":"ETH"},
 "dogeos":{"rpc":"https://rpc.testnet.dogeos.com","chain_id":6281971,"native":"DOGE"},
 "base_sepolia":{"rpc":"https://sepolia.base.org","chain_id":84532,"native":"ETH"},
 "arbitrum_sepolia":{"rpc":"https://sepolia-rollup.arbitrum.io/rpc","chain_id":421614,"native":"ETH"},
 "polygon_amoy":{"rpc":"https://polygon-amoy-bor-rpc.publicnode.com","chain_id":80002,"native":"POL"},
 "x1":{"rpc":"https://maculatus-rpc.x1eco.com","chain_id":10778,"native":"X1T"},
 "op_sepolia":{"rpc":"https://sepolia.optimism.io","chain_id":11155420,"native":"ETH"},
})
from smuse_lib import CHAINS,MAIN,Chain,enc_addr,enc_uint,load_accounts,selector
EXPLORERS={"giwa":"https://sepolia-explorer.giwa.io","arc":"https://testnet.arcscan.app","litvm":"https://explorer.testnet.liteforge.zeeve.net","sepolia":"https://sepolia.etherscan.io","hoodi":"https://hoodi.etherscan.io","robinhood":"https://explorer.testnet.chain.robinhood.com","dogeos":"https://blockscout.testnet.dogeos.com","base_sepolia":"https://sepolia.basescan.org","arbitrum_sepolia":"https://sepolia.arbiscan.io","polygon_amoy":"https://amoy.polygonscan.com","x1":"https://maculatus-scan.x1eco.com","op_sepolia":"https://sepolia-optimism.etherscan.io"}
LOGO="https://shisangmoebie.github.io/assets/mascot-chain.png"
STATE=os.environ.get("AIG_STATE","aigent_deployments.json")
def load_state():
 try:return json.load(open(STATE))
 except:return {}
def save_state(s): json.dump(s,open(STATE+".tmp","w"),indent=1);os.replace(STATE+".tmp",STATE)
def enc_str(s):
 b=s.encode(); return enc_uint(32)+enc_uint(len(b))+b.hex().ljust(((len(b)+31)//32)*64,"0")
def compile_all():
 import solcx
 out=solcx.compile_source(open("contracts/AiGent.sol").read(),output_values=["abi","bin"],solc_version="0.8.26",optimize=True,optimize_runs=200)
 return {k.split(":")[-1]:v["bin"] for k,v in out.items() if v["bin"]}
def deploy(chain,rec,key,bytecode):
 if rec.get(key): return rec[key]
 h,ok,r=chain.send(None,"0x"+bytecode)
 addr=r["contractAddress"] if r else None
 rec[key]=addr; rec.setdefault("txs",{})[key]=h; save_state(ALL)
 print(chain.name,key,addr,h,ok,flush=True)
 if not ok: raise RuntimeError(key+" deploy failed")
 return addr
def call_tx(chain,rec,key,to,data,value=0):
 if rec.get("txs",{}).get(key): return rec["txs"][key]
 h,ok,r=chain.send(to,data,value=value)
 rec.setdefault("txs",{})[key]=h; save_state(ALL)
 print(chain.name,key,h,ok,flush=True)
 if not ok: raise RuntimeError(key+" failed")
 return h
ALL=load_state()
def run(name,acct,bins):
 rec=ALL.setdefault(name,{"explorer":EXPLORERS[name],"chain_id":CHAINS[name]["chain_id"],"native":CHAINS[name]["native"]})
 chain=Chain(name,acct); bal=chain.balance(); rec["balance_before"]=bal/1e18
 print(name,"bal",bal/1e18,CHAINS[name]["native"],flush=True)
 if bal==0: rec["error"]="0 balance"; save_state(ALL); return rec
 wrapped=deploy(chain,rec,"wrapped",bins["WrappedNative"])
 token=deploy(chain,rec,"token",bins["AIGToken"])
 nft=deploy(chain,rec,"nft",bins["AiGentSoulbound"]+enc_str(LOGO))
 factory=deploy(chain,rec,"factory",bins["AIGFactory"])
 router=deploy(chain,rec,"router",bins["AIGRouter"]+enc_addr(factory)+enc_addr(wrapped))
 bridge=deploy(chain,rec,"bridge",bins["AIGBridge"]+enc_addr(token))
 staking=deploy(chain,rec,"staking",bins["AIGStaking"]+enc_addr(token))
 if chain.token_balance(token)<900_000*10**18:
  call_tx(chain,rec,"mint_token",token,selector("mint(address,uint256)")+enc_addr(MAIN)+enc_uint(1_000_000*10**18))
 # nft mint
 try:
  owned=int(chain.call(nft,selector("tokenOf(address)")+enc_addr(MAIN)),16)
 except: owned=0
 if not owned: call_tx(chain,rec,"mint_nft",nft,selector("mint(address)")+enc_addr(MAIN))
 # pair
 out=chain.call(factory,selector("getPair(address,address)")+enc_addr(token)+enc_addr(wrapped)); pair="0x"+out[-40:]
 if int(pair,16)==0:
  call_tx(chain,rec,"create_pair",factory,selector("createPair(address,address)")+enc_addr(token)+enc_addr(wrapped))
  out=chain.call(factory,selector("getPair(address,address)")+enc_addr(token)+enc_addr(wrapped)); pair="0x"+out[-40:]
 rec["pair"]=pair; save_state(ALL)
 # liquidity amount native
 if name=="arc": liq_nat=1*10**18
 elif name in ("dogeos","x1"): liq_nat=1*10**18
 elif name=="polygon_amoy": liq_nat=int(0.01*10**18)
 else: liq_nat=int(0.001*10**18)
 liq_nat=min(liq_nat,bal//20)  # max 5% balance
 if chain.token_balance(pair)==0 and liq_nat>0:
  call_tx(chain,rec,"approve_router",token,selector("approve(address,uint256)")+enc_addr(router)+enc_uint(2**256-1))
  dl=int(time.time())+3600
  data=selector("addLiquidityETH(address,uint256,uint256,uint256,address,uint256)")+enc_addr(token)+enc_uint(10_000*10**18)+enc_uint(0)+enc_uint(0)+enc_addr(MAIN)+enc_uint(dl)
  call_tx(chain,rec,"add_liquidity",router,data,value=liq_nat)
  rec["liquidity_native"]=liq_nat/1e18; rec["liquidity_aig"]=10000
 # remove 10% LP prove withdrawable
 if not rec.get("txs",{}).get("remove_liquidity"):
  lp=chain.token_balance(pair); amt=lp//10
  if amt>0:
   call_tx(chain,rec,"approve_lp",pair,selector("approve(address,uint256)")+enc_addr(router)+enc_uint(amt))
   dl=int(time.time())+3600
   data=selector("removeLiquidityETH(address,uint256,uint256,uint256,address,uint256)")+enc_addr(token)+enc_uint(amt)+enc_uint(0)+enc_uint(0)+enc_addr(MAIN)+enc_uint(dl)
   call_tx(chain,rec,"remove_liquidity",router,data)
 # bridge reserve + staking fund/stake/reward
 if chain.token_balance(token,bridge)<50_000*10**18:
  call_tx(chain,rec,"bridge_reserve",token,selector("transfer(address,uint256)")+enc_addr(bridge)+enc_uint(100_000*10**18))
 # staking
 try: staked=int(chain.call(staking,selector("staked(address)")+enc_addr(MAIN)),16)
 except: staked=0
 if staked==0:
  call_tx(chain,rec,"approve_staking",token,selector("approve(address,uint256)")+enc_addr(staking)+enc_uint(2**256-1))
  call_tx(chain,rec,"stake",staking,selector("stake(uint256)")+enc_uint(1000*10**18))
  call_tx(chain,rec,"notify_reward",staking,selector("notifyReward(uint256)")+enc_uint(100*10**18))
 # one buy + sell proof (except arc/robinhood spam exclusion: still one proof? deploy only there - skip)
 if name not in ("arc","robinhood") and not rec.get("txs",{}).get("buy_proof"):
  buy=min(int(0.00001*10**18) if name not in ("dogeos","x1") else int(0.01*10**18), chain.balance()//100)
  if buy>0:
   # path encoding dynamic: amountOutMin, offset, to, deadline, len, addrs
   dl=int(time.time())+3600
   data=selector("swapExactETHForTokens(uint256,address[],address,uint256)")+enc_uint(0)+enc_uint(128)+enc_addr(MAIN)+enc_uint(dl)+enc_uint(2)+enc_addr(wrapped)+enc_addr(token)
   call_tx(chain,rec,"buy_proof",router,data,value=buy)
   # sell 10 AIG
   data=selector("swapExactTokensForETH(uint256,uint256,address[],address,uint256)")+enc_uint(10*10**18)+enc_uint(0)+enc_uint(160)+enc_addr(MAIN)+enc_uint(dl)+enc_uint(2)+enc_addr(token)+enc_addr(wrapped)
   # approve router already max
   call_tx(chain,rec,"sell_proof",router,data)
 rec["balance_after"]=chain.balance()/1e18
 rec["aig_balance"]=chain.token_balance(token)/1e18
 rec["lp_balance"]=chain.token_balance(pair)/1e18
 try:
  res=chain.call(pair,selector("getReserves()")); rec["reserves"]=[int(res[2:66],16)/1e18,int(res[66:130],16)/1e18]
 except Exception as e: rec["reserves_error"]=str(e)[:120]
 rec.pop("error",None); save_state(ALL)
 print(name,"DONE",rec,flush=True)
 return rec
if __name__=="__main__":
 acct,_=load_accounts(); bins=compile_all(); print(bins.keys())
 names=sys.argv[1:] or list(CHAINS.keys())
 for n in names:
  try: run(n,acct,bins)
  except Exception as e:
   print(n,"ERROR",str(e)[:400],flush=True); ALL.setdefault(n,{})["error"]=str(e)[:400]; save_state(ALL)
 print(json.dumps(ALL,indent=1))
