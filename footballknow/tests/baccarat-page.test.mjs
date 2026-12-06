import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
import {createDeck,DEFAULT_RATES,STORAGE_KEY,dealShoe} from '../public/baccarat-core.mjs';
import {restoreStudySession,priorContext,recordStudyBet} from '../public/baccarat-study.mjs';
import {bigRoad,derivedRoad} from '../public/baccarat-roads.mjs';
const dom=new JSDOM('<main id="main"></main>',{url:'https://example.test/#/baccarat'});
Object.assign(globalThis,{document:dom.window.document,window:dom.window,location:dom.window.location,localStorage:dom.window.localStorage,FormData:dom.window.FormData});
const {renderBaccarat}=await import('../public/baccarat-page.mjs');
const q=s=>document.querySelector(s),click=s=>q(s).click();
function set(selector,value,event='input'){q(selector).value=value;q(selector).dispatchEvent(new dom.window.Event(event,{bubbles:true}));}
function submit(){q('#bac-bet-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));}
function seed(extra={}){localStorage.clear();localStorage.setItem(STORAGE_KEY,JSON.stringify({version:1,id:'test',view:'study',deck:createDeck(),createdAt:'2026-11-23',revealed:0,rounds:[],pending:[],rates:{...DEFAULT_RATES},...extra}));}
function saved(){return restoreStudySession(localStorage.getItem(STORAGE_KEY));}
function renderStudy(){const stop=renderBaccarat();click('[data-bac-mode=study]');return stop;}
test('explicit whole-shoe review shows 70 hands; entries settle and retain reasoning on reload',()=>{
 seed();let stop=renderStudy();
 assert.equal(document.querySelectorAll('.bac-order-hand').length,70);assert.equal(q('[data-bac="finish"]'),null);assert.ok(q('.playing-card'));
 click('[data-hand="42"]');set('#bac-method','下三路','change');set('#bac-reason','此前路形对照');set('#bac-type','P','change');set('#bac-amount','123.45');submit();set('#bac-review-note','检查延续与转向，不把结果当原因。');
 assert.equal(saved().study.selected,42);assert.equal(saved().study.entries[0].bets[0].stake,12345);assert.match(q('#bac-last').textContent,/本口净盈亏/);
 click('[data-hand="7"]');assert.match(q('.bac-current-roads').textContent,/第 1 至 6 口/);assert.equal(q('#bac-reason').value,'');
 const prior=dealShoe(createDeck()).slice(0,6);assert.deepEqual([...document.querySelectorAll('.bac-current-roads .bac-lower')].map(el=>el.querySelectorAll('.bac-road-cell').length),[1,2,3].map(i=>derivedRoad(prior,i).length));
 stop();stop=renderStudy();click('[data-hand="42"]');assert.equal(q('#bac-reason').value,'此前路形对照');assert.equal(q('#bac-review-note').value,'检查延续与转向，不把结果当原因。');assert.match(q('.bac-statistics').textContent,/1 口有投注/);assert.equal(saved().revealed,0);stop();
});
test('shuffle from whole-shoe review returns to a blank manual shoe and preserves previous results',()=>{
 seed();const stop=renderStudy();click('[data-hand="20"]');set('#bac-reason','研究第20口');submit();const deck=saved().deck;
 click('[data-bac="new"]');assert.equal(document.querySelectorAll('.bac-order-hand').length,0);assert.equal(document.querySelectorAll('.bac-road-cell').length,0);assert.equal(saved().replay.active.cursor,0);assert.equal(saved().view,'replay');assert.notDeepEqual(saved().deck,deck);assert.equal(saved().study.entries.length,0);assert.match(q('.bac-statistics').textContent,/0 口有投注/);
 click('[data-shoe="test"]');assert.equal(q('.bac-order-hand'),null);click('[data-bac-mode=study]');assert.deepEqual(saved().deck,deck);assert.equal(saved().study.selected,20);assert.equal(q('#bac-reason').value,'研究第20口');assert.match(q('.bac-statistics').textContent,/1 口有投注/);stop();
});
test('previous sequential wagers and pending drafts survive migration separately from retrospective statistics',()=>{
 seed({revealed:1,rounds:[{bets:[{type:'P',stake:10000}],rates:{...DEFAULT_RATES}}],pending:[{type:'B',stake:5000}]});const stop=renderStudy();
 assert.match(q('.bac-legacy').textContent,/1 口有投注/);assert.match(q('.bac-statistics').textContent,/0 口有投注/);click('[data-hand="70"]');submit();assert.equal(saved().rounds[0].bets[0].stake,10000);assert.equal(saved().pending[0].stake,5000);assert.equal(saved().study.entries[0].hand,70);stop();
});
test('past context excludes the selected and future hands; notes are escaped and rate snapshots stay immutable',()=>{
 seed();const session=saved(),hands=dealShoe(session.deck),before=priorContext(hands,8);const changed=hands.map((h,i)=>i>=7?{...h,result:'T'}:h);
 assert.deepEqual(priorContext(changed,8).counts,before.counts);assert.equal(priorContext(changed,8).streak,before.streak);
 recordStudyBet(session,8,{type:'B',stake:10000});session.rates.B=10;recordStudyBet(session,8,{type:'B',stake:10000});assert.equal(session.study.entries[0].rates.B,.95);
 session.study.entries[0].reason='<img src=x onerror=bad()>';localStorage.setItem(STORAGE_KEY,JSON.stringify(session));const stop=renderStudy();click('[data-hand="8"]');assert.equal(q('.bac-ticket img'),null);assert.equal(q('#bac-reason').value,'<img src=x onerror=bad()>');
 session.study.entries.push({...session.study.entries[0]});assert.throws(()=>restoreStudySession(JSON.stringify(session)));stop();
});

test('the first complete shoe is saved before any wager or selection',()=>{
 localStorage.clear();let stop=renderStudy();const original=saved().deck;assert.equal(dealShoe(original).length,70);stop();stop=renderStudy();assert.deepEqual(saved().deck,original);stop();
});

test('26-hand prefix hides future results, skips 27 without a wager, settles 28, and survives reload',()=>{
 seed({view:'replay'});let stop=renderBaccarat();const deck=saved().deck,hands=dealShoe(deck);
 set('#bac-start-select','26','change');
 assert.match(q('.bac-current-roads h2').textContent,/前 26 口/);assert.match(q('.bac-ticket h2').textContent,/第 27 口/);
 assert.equal(q('.bac-order-hand'),null);assert.equal(q('.playing-card'),null);assert.equal(q('#bac-start-select').options[27].textContent,'前 27 口');
 assert.equal(q('.bac-big-road').querySelectorAll('.bac-road-cell').length,bigRoad(hands.slice(0,26)).cells.length);
 assert.deepEqual([...document.querySelectorAll('.bac-lower')].map(e=>e.querySelectorAll('.bac-road-cell').length),[1,2,3].map(n=>derivedRoad(hands.slice(0,26),n).length));
 click('[data-replay-skip]');assert.match(q('.bac-ticket h2').textContent,/第 28 口/);assert.match(q('.bac-statistics').textContent,/0 口有投注 · 1 口跳过/);
 assert.equal(saved().replay.active.rounds[0].hand,27);assert.deepEqual(saved().replay.active.rounds[0].bets,[]);
 set('#bac-amount','100');set('#bac-type','P','change');q('#bac-replay-bet-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));
 assert.equal(saved().replay.active.cursor,27);assert.equal(q('[data-replay-skip]').disabled,true);
 stop();stop=renderBaccarat();assert.equal(saved().replay.active.pending[0].stake,10000);click('[data-replay-reveal]');
 assert.match(q('.bac-ticket h2').textContent,/第 29 口/);assert.match(q('.bac-statistics').textContent,/1 口有投注 · 1 口跳过/);assert.equal(saved().replay.active.rounds[1].hand,28);
 set('#bac-replay-review','第28口复盘');assert.equal(saved().replay.active.rounds[1].review,'第28口复盘');assert.deepEqual(saved().deck,deck);
 const totalText=q('.bac-statistics').textContent;stop();stop=renderBaccarat();assert.equal(q('.bac-statistics').textContent,totalText);assert.equal(saved().study.entries.length,0);stop();
});
test('changing replay start preserves previous run and retrospective records; last hand stops cleanly',()=>{
 seed({view:'replay'});const stop=renderBaccarat();set('#bac-start-select','26','change');click('[data-replay-skip]');const id=saved().replay.active.id;
 set('#bac-start-select','69','change');assert.equal(saved().replay.history[0].id,id);click('[data-replay-skip]');assert.equal(q('[data-replay-skip]'),null);assert.equal(q('#bac-replay-bet-form'),null);assert.match(q('.bac-ticket').textContent,/已开完/);
 click('[data-replay-run]');assert.equal(saved().replay.active.cursor,27);assert.match(q('.bac-ticket h2').textContent,/第 28 口/);
 click('[data-bac-mode=study]');assert.equal(document.querySelectorAll('.bac-order-hand').length,70);click('[data-hand="42"]');submit();const entry=saved().study.entries[0];
 click('[data-replay-after]');assert.equal(saved().replay.active.start,42);assert.match(q('.bac-ticket h2').textContent,/第 43 口/);assert.deepEqual(saved().study.entries[0],entry);
 set('#bac-start-select','70','change');assert.doesNotMatch(q('.bac-statistics h2').textContent,/71/);stop();
});


test('a restored review opens as a blank road; manual opening follows the selected shoe and never reveals future hands',()=>{
 seed({view:'study'});let stop=renderBaccarat();const original=saved().deck,hands=dealShoe(original);
 assert.equal(q('.bac-order-hand'),null);assert.equal(q('.playing-card'),null);assert.equal(document.querySelectorAll('.bac-road-cell').length,0);
 assert.equal(q('.bac-bet-options').open,false);assert.equal(q('.bac-replay-options').open,false);assert.equal(q('[data-replay-skip]').textContent,'开一口');
 for(let number=1;number<=3;number++){
  click('[data-replay-skip]');assert.equal(saved().replay.active.cursor,number);assert.match(q('.bac-ticket h2').textContent,new RegExp('第 '+(number+1)+' 口'));
  assert.equal(q('.bac-replay-last .bac-result').textContent,'第 '+number+' 口 · '+({B:'庄赢',P:'闲赢',T:'和局'})[hands[number-1].result]);
  assert.equal(q('.bac-big-road').querySelectorAll('.bac-road-cell').length,bigRoad(hands.slice(0,number)).cells.length);
  assert.equal(q('.bac-order-hand'),null);assert.deepEqual(saved().deck,original);
 }
 assert.match(q('.bac-statistics').textContent,/0 口有投注 · 3 口跳过/);
 set('#bac-type','B','change');set('#bac-amount','50');q('#bac-replay-bet-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));
 assert.equal(saved().replay.active.cursor,3);assert.equal(q('.bac-bet-options').open,true);assert.equal(q('[data-replay-skip]').disabled,true);
 click('[data-replay-reveal]');assert.equal(saved().replay.active.rounds[3].hand,4);assert.equal(saved().replay.active.rounds[3].bets[0].stake,5000);
 assert.match(q('.bac-statistics').textContent,/1 口有投注 · 3 口跳过/);assert.equal(q('.bac-bet-options').open,false);
 stop();stop=renderBaccarat();assert.equal(saved().replay.active.cursor,4);assert.match(q('.bac-ticket h2').textContent,/第 5 口/);assert.deepEqual(saved().deck,original);stop();
});

test('seven-shoe cumulative panel survives switching, blank new shoes and reload without duplication',async()=>{
 const {ensureReplay,queueReplayBet,revealReplay}=await import('../public/baccarat-replay.mjs');
 const {CUMULATIVE_KEY}=await import('../public/baccarat-cumulative.mjs');
 const shoes=[];
 for(let i=0;i<7;i++){
  seed({id:'shoe-'+i});const s=saved();ensureReplay(s);
  queueReplayBet(s,{type:i%2?'B':'P',stake:10000});revealReplay(s);
  queueReplayBet(s,{type:'B',stake:10000});revealReplay(s);revealReplay(s,true);
  queueReplayBet(s,{type:'P',stake:50000});shoes.push(s);
 }
 localStorage.setItem(STORAGE_KEY,JSON.stringify(shoes[6]));
 localStorage.setItem(STORAGE_KEY+'.archive',JSON.stringify(shoes));
 let stop=renderBaccarat();
 assert.equal(q('h1').textContent,'百家乐');assert.doesNotMatch(q('h1').parentElement.textContent,/自己开牌|先选一靴/);
 assert.equal(q('[data-bac-total=shoes]').textContent,'7');assert.equal(q('[data-bac-total=stake]').textContent,'1,400.00');assert.equal(q('[data-bac-total=returned]').textContent,'2,165.00');assert.equal(q('[data-bac-total=profit]').textContent,'+765.00');
 assert.equal(q('#bac-cumulative-details').open,false);q('#bac-cumulative-details').open=true;
 click('[data-shoe="shoe-0"]');assert.equal(q('#bac-cumulative-details').open,true);assert.equal(q('[data-bac-total=profit]').textContent,'+765.00');
 click('[data-bac=new]');assert.equal(q('[data-bac-total=shoes]').textContent,'7');assert.equal(saved().replay.active.cursor,0);
 assert.equal(JSON.parse(localStorage.getItem(CUMULATIVE_KEY)).shoes.filter(s=>s.runs.length).length,7);
 stop();stop=renderBaccarat();assert.equal(q('[data-bac-total=profit]').textContent,'+765.00');stop();
});
test('damaged or unwritable cumulative storage keeps its original data and blocks discarding the current shoe',async()=>{
 const {CUMULATIVE_KEY}=await import('../public/baccarat-cumulative.mjs');
 seed();localStorage.setItem(CUMULATIVE_KEY,'{damaged');let stop=renderBaccarat();const id=saved().id;
 assert.equal(q('[data-bac-total=profit]'),null);assert.match(q('.bac-cumulative').textContent,/原记录已保留/);
 click('[data-bac=new]');assert.equal(saved().id,id);assert.equal(localStorage.getItem(CUMULATIVE_KEY),'{damaged');stop();
 seed();const proto=dom.window.Storage.prototype,original=proto.setItem;
 try{
  proto.setItem=function(key,value){if(key===CUMULATIVE_KEY)throw new Error('quota');return original.call(this,key,value);};
  stop=renderBaccarat();click('[data-bac=new]');assert.equal(saved().id,'test');assert.match(q('#bac-notice').textContent,/当前靴已保留/);
 }finally{stop?.();proto.setItem=original;}
});
test('another tab cumulative update refreshes the panel without writing its older local snapshots back',async()=>{
 const {CUMULATIVE_KEY,mergeCumulative,newCumulative}=await import('../public/baccarat-cumulative.mjs');
 seed();const stop=renderBaccarat(),s=saved();recordStudyBet(s,1,{type:'P',stake:10000});
 const raw=JSON.stringify(mergeCumulative(newCumulative(),[s]));localStorage.setItem(CUMULATIVE_KEY,raw);
 window.dispatchEvent(new dom.window.StorageEvent('storage',{key:CUMULATIVE_KEY,newValue:raw}));
 assert.equal(q('[data-bac-total=profit]').textContent,'+100.00');assert.equal(localStorage.getItem(CUMULATIVE_KEY),raw);stop();
});

test('reset needs confirmation, retains fixed shoe and progress, then counts subsequent settlements from zero',async()=>{
 const {CUMULATIVE_KEY}=await import('../public/baccarat-cumulative.mjs');
 seed();const stop=renderBaccarat();
 try{
  click('.bac-bet-options > summary');set('#bac-type','P','change');q('#bac-replay-bet-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));click('[data-replay-reveal]');
  const before=saved(),ledger=localStorage.getItem(CUMULATIVE_KEY);assert.equal(q('[data-bac-total=profit]').textContent,'+100.00');
  click('[data-bac-reset]');assert.equal(localStorage.getItem(CUMULATIVE_KEY),ledger);click('[data-bac-cancel-reset]');assert.equal(localStorage.getItem(CUMULATIVE_KEY),ledger);
  click('[data-bac-reset]');click('[data-bac-confirm-reset]');assert.equal(q('[data-bac-total=profit]').textContent,'0.00');assert.equal(q('[data-bac-total=shoes]').textContent,'0');assert.deepEqual(saved(),before);
  set('#bac-type','B','change');q('#bac-replay-bet-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true}));click('[data-replay-reveal]');
  assert.equal(q('[data-bac-total=profit]').textContent,'+95.00');assert.equal(q('[data-bac-total=stake]').textContent,'100.00');assert.equal(saved().replay.active.cursor,2);
 }finally{stop();}
});

test('rate settings only display the supported markets from a restored shoe',()=>{
  seed({rates:{...DEFAULT_RATES,unusedMarket:7}});
  const stop=renderBaccarat();
  try { assert.deepEqual([...document.querySelectorAll('#bac-rates input')].map(el=>el.name),Object.keys(DEFAULT_RATES)); }
  finally { stop(); }
});
