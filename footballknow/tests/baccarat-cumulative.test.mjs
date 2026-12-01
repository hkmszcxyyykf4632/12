import test from 'node:test';
import assert from 'node:assert/strict';
import {createDeck,DEFAULT_RATES} from '../public/baccarat-core.mjs';
import {restoreStudySession,recordStudyBet} from '../public/baccarat-study.mjs';
import {ensureReplay,queueReplayBet,revealReplay,startReplay,openReplayRun} from '../public/baccarat-replay.mjs';
import {newCumulative,mergeCumulative,restoreCumulative,cumulativeSummary} from '../public/baccarat-cumulative.mjs';
const copy=value=>JSON.parse(JSON.stringify(value));
function shoe(id){const s=restoreStudySession(JSON.stringify({version:1,id,createdAt:'2026-12-01T00:00:00Z',deck:createDeck(),revealed:0,rounds:[],pending:[],rates:{...DEFAULT_RATES}}));ensureReplay(s);return s;}
function bet(s,type='P',stake=10000){queueReplayBet(s,{type,stake});revealReplay(s);}
const total=ledger=>cumulativeSummary(ledger);

test('seven shoes reconcile settled stakes, returns and net; pending wagers and skipped hands add no money',()=>{
 const shoes=Array.from({length:7},(_,i)=>{const s=shoe('shoe-'+i);bet(s,i%2?'B':'P');bet(s,'B');revealReplay(s,true);queueReplayBet(s,{type:'P',stake:50000});return s;});
 const ledger=mergeCumulative(newCumulative(),shoes),t=total(ledger);
 assert.equal(t.shoeCount,7);assert.equal(t.bettingShoes,7);assert.equal(t.rounds,14);assert.equal(t.opened,21);
 assert.equal(t.stake,140000);assert.equal(t.returned,216500);assert.equal(t.profit,76500);assert.equal(t.wins,11);assert.equal(t.losses,3);
 assert.deepEqual(total(restoreCumulative(JSON.stringify(ledger))),t);
});
test('current snapshots and reopened runs replace prior summaries without double counting',()=>{
 const s=shoe('one');bet(s);const stale=copy(s),first=s.replay.active.id;let ledger=mergeCumulative(newCumulative(),[s]);
 bet(s,'B');ledger=mergeCumulative(ledger,[stale,s]);assert.equal(total(ledger).profit,19500);
 startReplay(s,0);bet(s,'B');ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,9500);
 openReplayRun(s,first);ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,9500);assert.equal(total(ledger).shoeCount,1);
 assert.deepEqual(mergeCumulative(ledger,[s]),ledger);
});
test('cumulative summaries survive the twenty-shoe and twenty-run full-record limits',()=>{
 let ledger=newCumulative(),recent=[];
 for(let i=0;i<27;i++){const s=shoe('shoe-'+i);bet(s);recent=[...recent,s].slice(-20);ledger=mergeCumulative(ledger,recent);}
 assert.equal(recent.length,20);assert.equal(total(ledger).shoeCount,27);assert.equal(total(ledger).profit,270000);
 const s=shoe('many-runs');let runs=newCumulative();
 for(let i=0;i<25;i++){bet(s);runs=mergeCumulative(runs,[s]);startReplay(s,0);}
 assert.equal(s.replay.history.length,20);runs=mergeCumulative(runs,[s]);assert.equal(total(runs).shoeCount,1);assert.equal(total(runs).profit,250000);
});
test('legacy and retrospective wagers are included once and retrospective edits recalculate',()=>{
 const s=shoe('legacy');s.revealed=1;s.rounds=[{bets:[{type:'P',stake:10000}],rates:{...DEFAULT_RATES}}];s.pending=[{type:'B',stake:90000}];
 recordStudyBet(s,2,{type:'B',stake:10000});let ledger=mergeCumulative(newCumulative(),[s]);
 assert.equal(total(ledger).profit,19500);assert.equal(total(ledger).shoes[0].study.profit,9500);
 s.study.entries[0].bets=[];ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).stake,10000);assert.equal(total(ledger).profit,10000);
});
test('unused shoes and viewed prefixes do not count as simulated shoes',()=>{
 const s=shoe('blank');startReplay(s,26);queueReplayBet(s,{type:'P',stake:10000});
 assert.equal(total(mergeCumulative(newCumulative(),[s])).shoeCount,0);
 s.replay.active.pending=[];revealReplay(s,true);const t=total(mergeCumulative(newCumulative(),[s]));assert.equal(t.shoeCount,1);assert.equal(t.bettingShoes,0);assert.equal(t.profit,0);
});
test('corrupt totals, duplicate identifiers and unsafe monetary sums cannot silently become zero',()=>{
 assert.throws(()=>restoreCumulative(''));assert.throws(()=>restoreCumulative('{bad'));assert.throws(()=>restoreCumulative('{"version":2,"shoes":[]}'));
 const s=shoe('one');bet(s);const ledger=mergeCumulative(newCumulative(),[s]);const corrupt=copy(ledger);corrupt.shoes[0].runs[0].profit=0;assert.throws(()=>restoreCumulative(JSON.stringify(corrupt)));
 const duplicate=copy(ledger);duplicate.shoes.push(copy(duplicate.shoes[0]));assert.throws(()=>restoreCumulative(JSON.stringify(duplicate)));
 assert.deepEqual(restoreCumulative(null),newCumulative());
});

test('reset starts a new accounting period while old shoes and runs remain available',async()=>{
 const {resetCumulative}=await import('../public/baccarat-cumulative.mjs');
 const s=shoe('one');bet(s);let ledger=mergeCumulative(newCumulative(),[s]);const original=copy(s);
 ledger=resetCumulative(ledger,[s],'2026-12-01T01:00:00Z');assert.deepEqual(s,original);
 ledger=mergeCumulative(restoreCumulative(JSON.stringify(ledger)),[s]);assert.equal(total(ledger).stake,0);assert.equal(total(ledger).shoeCount,0);
 bet(s,'B');ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).stake,10000);assert.equal(total(ledger).profit,9500);assert.equal(total(ledger).shoeCount,1);
 ledger=resetCumulative(ledger,[s]);ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,0);
 bet(s,'P');ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,-10000);assert.equal(total(ledger).rounds,1);
});
test('reset excludes historical retrospective stakes and counts only new additions and newly opened pending bets',async()=>{
 const {resetCumulative}=await import('../public/baccarat-cumulative.mjs');
 const s=shoe('one');recordStudyBet(s,1,{type:'P',stake:10000});queueReplayBet(s,{type:'P',stake:10000});
 let ledger=resetCumulative(newCumulative(),[s]);ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,0);
 revealReplay(s);recordStudyBet(s,1,{type:'P',stake:5000});ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).stake,15000);assert.equal(total(ledger).profit,15000);
 s.study.entries[0].bets=[];ledger=mergeCumulative(ledger,[s]);assert.equal(total(ledger).profit,10000);
});
