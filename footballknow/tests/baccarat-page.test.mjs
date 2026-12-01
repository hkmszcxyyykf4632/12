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
