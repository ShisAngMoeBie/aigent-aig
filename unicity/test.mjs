import {Launch} from './src/curve.mjs';import assert from 'node:assert';
const l=new Launch({name:'Samb Lobster',symbol:'SAMB',creator:'@sambfun'});
const b=l.buy(10);assert(b.tokens>0&&l.price>30/1e9);const s=l.sell(b.tokens/2);assert(s.uct>0&&s.uct<10);
const g=new Launch({name:'Grad',symbol:'GRAD',creator:'@sambfun'});g.buy(85);assert(g.graduated);
console.log('curve tests PASS',JSON.stringify({buy:b,sell:s,graduated:g.graduated}));
