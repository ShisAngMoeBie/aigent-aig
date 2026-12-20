// SambFun bonding curve: constant-product with virtual reserves (PumpFun-style)
export class Launch {
 constructor({name,symbol,creator,supply=1_000_000_000,virtualUct=30,realUct=0,graduationUct=85}){Object.assign(this,{name,symbol,creator,supply,virtualUct,realUct,graduationUct,sold:0,graduated:false,createdAt:new Date().toISOString()})}
 get vToken(){return this.supply-this.sold} get price(){return (this.virtualUct+this.realUct)/this.vToken}
 quoteBuy(uct){if(!isFinite(uct)||uct<=0)throw Error('buy amount must be > 0 UCT');const k=(this.virtualUct+this.realUct)*this.vToken;const out=this.vToken-k/(this.virtualUct+this.realUct+uct);return{tokens:out,priceAfter:(this.virtualUct+this.realUct+uct)/(this.vToken-out)}}
 buy(uct){if(this.graduated)throw Error('graduated');const q=this.quoteBuy(uct);this.sold+=q.tokens;this.realUct+=uct;if(this.realUct>=this.graduationUct)this.graduated=true;return{...q,graduated:this.graduated,progress:Math.min(100,this.realUct/this.graduationUct*100)}}
 quoteSell(tokens){if(!isFinite(tokens)||tokens<=0)throw Error('sell amount must be > 0');if(tokens>this.sold)throw Error('sell exceeds curve balance');const k=(this.virtualUct+this.realUct)*this.vToken;const uct=(this.virtualUct+this.realUct)-k/(this.vToken+tokens);if(uct>this.realUct)throw Error('insufficient real reserve');return{uct}}
 sell(tokens){const q=this.quoteSell(tokens);this.sold-=tokens;this.realUct-=q.uct;return q}
}
