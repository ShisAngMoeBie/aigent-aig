import {Launch} from './src/curve.mjs';import assert from 'node:assert';
const l=new Launch({name:'Samb Lobster',symbol:'SAMB',creator:'@sambfun'});
const b=l.buy(10);assert(b.tokens>0&&l.price>30/1e9);const s=l.sell(b.tokens/2);assert(s.uct>0&&s.uct<10);
const g=new Launch({name:'Grad',symbol:'GRAD',creator:'@sambfun'});g.buy(85);assert(g.graduated);
assert.throws(()=>l.buy(0),/buy amount/);assert.throws(()=>l.buy(NaN),/buy amount/);assert.throws(()=>l.sell(0),/sell amount/);assert.throws(()=>l.sell(l.sold+1),/exceeds/);assert.throws(()=>g.buy(1),/graduated/);
console.log('curve tests PASS',JSON.stringify({buy:b,sell:s,graduated:g.graduated}));
