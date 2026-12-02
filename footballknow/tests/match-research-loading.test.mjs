import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
const dom=new JSDOM('<main id=main><section id=research></section></main>',{url:'https://example.test/'});
Object.assign(globalThis,{document:dom.window.document,window:dom.window,location:dom.window.location,localStorage:dom.window.localStorage});
const {mountMatchResearch}=await import('../public/match-centre-research.mjs');
const m={id:'fixture-1',home:'A',away:'B',date:'2026-12-02',kickoff:'2026-12-02T19:30:00Z'};
const row={id:'123',league:'epl',competitionId:'700',kickoff:m.kickoff,teams:{home:{id:'1',label:'甲'},away:{id:'2',label:'乙'}},quotes:[]};
const research={league:'epl',matchId:m.id,home:m.home,away:m.away,date:m.date,kickoff:m.kickoff,match:row};
const forecast={supported:true,eventId:'123',kickoff:m.kickoff,teams:{home:'1',away:'2'},stages:{initial:{report:{asianSide:'pass',score:[1,1],summary:[],details:[]}}}};
const response=d=>({ok:true,json:async()=>d}),tick=()=>new Promise(resolve=>setImmediate(resolve));
const target=()=>document.querySelector('#research');
test('loading and matching failure are visible outside folded evidence',async()=>{
 let resolve;globalThis.fetch=()=>new Promise(r=>resolve=r);const stop=mountMatchResearch(target(),m);
 try{assert.match(target().firstElementChild.textContent,/正在匹配/);assert.equal(target().querySelector('[data-research-status]').closest('details'),null);
 resolve(response({...research,away:'wrong'}));await tick();assert.match(target().firstElementChild.textContent,/身份不一致/);assert.equal(target().querySelector('.forecast-brief'),null);
 }finally{stop();}
});
test('missing research and unavailable forecast never leave an empty prediction panel',async()=>{
 globalThis.fetch=async()=>response({...research,match:undefined,message:'本场资料尚未保存'});let stop=mountMatchResearch(target(),m);
 try{await tick();assert.match(target().firstElementChild.textContent,/尚未保存/);}finally{stop();}
 globalThis.fetch=async url=>{if(url.includes('/forecast'))throw Error('offline');return response(research);};stop=mountMatchResearch(target(),m);
 try{await tick();assert.match(target().firstElementChild.textContent,/预测暂时无法读取/);assert.doesNotMatch(target().firstElementChild.textContent,/尚无已保存预测/);}finally{stop();}
});
test('a temporary forecast failure retains the last verified forecast with a visible status',async()=>{
 let offline=false;globalThis.fetch=async url=>{if(url.includes('/forecast')){if(offline)throw Error('offline');return response(forecast);}return response(research);};
 const stop=mountMatchResearch(target(),m);
 try{await tick();assert.match(target().querySelector('.forecast-brief').textContent,/1 : 1/);offline=true;target().querySelector('[data-research-refresh]').click();await tick();assert.match(target().querySelector('.forecast-brief').textContent,/1 : 1/);assert.match(target().firstElementChild.textContent,/仍显示上次/);}finally{stop();}
});

test('refresh preserves opened prediction evidence while other details stay folded',async()=>{
 globalThis.fetch=async url=>response(url.includes('/forecast')?forecast:research);
 const stop=mountMatchResearch(target(),m);
 try{
  await tick();
  const basis=target().querySelector('[data-disclosure="forecast-initial-basis"]'),context=target().querySelector('[data-research-evidence]');
  assert.equal(basis.open,false);assert.equal(context.open,false);
  basis.open=true;context.open=true;
  target().querySelector('[data-research-refresh]').click();await tick();
  assert.equal(target().querySelector('[data-disclosure="forecast-initial-basis"]').open,true);
  assert.equal(target().querySelector('[data-research-evidence]').open,true);
  assert.equal(target().querySelector('[data-forecast-full]').tagName,'DIV');
 }finally{stop();}
});
