#!/usr/bin/env python3
"""AIG buy/sell sniper: own pool, EOA, daily 25% native quota/chain.
All deployed testnet chains run, including Arc/Robinhood (user instruction
2026-12-16; note Arc/Robinhood terms may restrict spam/overburden activity).
State aigent_sniper_state.json.
Each run: per chain alternating buy/sell tiny amounts, quota reserved gas+value.
Optional argv: chain names to run only those chains.
"""
import json,os,sys,time,datetime,fcntl
os.chdir(os.path.expanduser("~/workspace/flop-airdrop"))
import deploy_aigent as D
from smuse_lib import CHAINS,MAIN,Chain,enc_addr,enc_uint,load_accounts,selector
EXCLUDE=set()
ONLY=set(sys.argv[1:])
STATE="aigent_sniper_state.json"
def load():
 try:return json.load(open(STATE))
 except:return {}
def save(s):json.dump(s,open(STATE+".tmp","w"),indent=1);os.replace(STATE+".tmp",STATE)
def main():
 _lock=open("aigent_sniper.lock","w"); fcntl.flock(_lock,fcntl.LOCK_EX)
 acct,_=load_accounts(); deps=json.load(open("aigent_deployments.json")); st=load()
 today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y-%m-%d")
 results={}
 for name,rec in deps.items():
  if name in EXCLUDE or (ONLY and name not in ONLY) or not rec.get("router") or not rec.get("pair"): continue
  try:
   chain=Chain(name,acct); bal=chain.balance()
   day=st.setdefault(today,{}).setdefault(name,{})
   if "start" not in day: day.update(start=bal,quota=bal//4,reserved=0,count=0,toggle=False)
   # estimate gas cost conservatively via gasPrice
   from smuse_lib import rpc
   gp=int(rpc(chain.url,"eth_gasPrice",[]),16)
   gas_cost=250000*max(gp,1)
   buy_amt=int(0.00001*10**18) if name not in ("dogeos","x1") else int(0.01*10**18)
   if name=="polygon_amoy": buy_amt=int(0.0001*10**18)
   cost=gas_cost+buy_amt
   if day["reserved"]+cost>day["quota"]:
    results[name]="quota reached"; continue
   dl=int(time.time())+3600; day["toggle"]=not day.get("toggle",False)
   if day["toggle"]:
    data=selector("swapExactETHForTokens(uint256,address[],address,uint256)")+enc_uint(0)+enc_uint(128)+enc_addr(MAIN)+enc_uint(dl)+enc_uint(2)+enc_addr(rec["wrapped"])+enc_addr(rec["token"])
    h,ok,r=chain.send(rec["router"],data,value=buy_amt)
    kind="buy"
   else:
    data=selector("swapExactTokensForETH(uint256,uint256,address[],address,uint256)")+enc_uint(10*10**18)+enc_uint(0)+enc_uint(160)+enc_addr(MAIN)+enc_uint(dl)+enc_uint(2)+enc_addr(rec["token"])+enc_addr(rec["wrapped"])
    h,ok,r=chain.send(rec["router"],data)
    kind="sell"
   day["reserved"]+=cost; day["count"]+=1; day["last_tx"]=h; day["last_kind"]=kind
   results[name]=f"{kind} ok={ok} tx={h} count={day['count']} reserved={day['reserved']/1e18:.6f}/{day['quota']/1e18:.6f}"
  except Exception as e:
   results[name]="error "+str(e)[:200]
  save(st)
 print(json.dumps(results,indent=1))
if __name__=="__main__":main()
