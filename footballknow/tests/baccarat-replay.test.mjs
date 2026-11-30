import test from 'node:test';
import assert from 'node:assert/strict';
import {createDeck,DEFAULT_RATES,dealShoe,ledgerTotals,settleRound} from '../public/baccarat-core.mjs';
import {ensureReplay,startReplay,queueReplayBet,revealReplay,replayView,openReplayRun} from '../public/baccarat-replay.mjs';
const seed=()=>({deck:createDeck(),rates:{...DEFAULT_RATES}});
test('prefix counts all hands including ties; skips never enter wager totals and payout rates stay fixed',()=>{
 const s=seed(),deck=[...s.deck],hands=dealShoe(s.deck);startReplay(s,26);const original=s.replay.active.id;
 assert.deepEqual(replayView(s).visible,hands.slice(0,26));assert.equal(replayView(s).next,27);
 revealReplay(s,true);queueReplayBet(s,{type:'B',stake:10000});s.rates.B=8;queueReplayBet(s,{type:'P',stake:5000});
 assert.throws(()=>revealReplay(s,true),/待投注/);assert.equal(s.replay.active.cursor,27);
 const result=revealReplay(s);assert.deepEqual(result.tickets,settleRound(hands[27],[{type:'B',stake:10000},{type:'P',stake:5000}],DEFAULT_RATES).tickets);
 assert.equal(ledgerTotals(replayView(s).rounds).stake,15000);assert.equal(ledgerTotals(replayView(s).rounds).rounds,1);assert.equal(replayView(s).skipped,1);
 const restored=JSON.parse(JSON.stringify(s));ensureReplay(restored);assert.deepEqual(replayView(restored),replayView(s));

 startReplay(s,5);openReplayRun(s,original);assert.equal(replayView(s).run.cursor,28);assert.deepEqual(s.deck,deck);
});
test('invalid starts, damaged records and actions past 70 are rejected without changing the deck',()=>{
 const s=seed();ensureReplay(s);for(const n of [-1,71,26.5,NaN])assert.throws(()=>startReplay(s,n));
 startReplay(s,69);revealReplay(s,true);assert.equal(replayView(s).next,null);assert.throws(()=>queueReplayBet(s,{type:'P',stake:10000}));assert.throws(()=>revealReplay(s,true));
 const bad=JSON.parse(JSON.stringify(s));bad.replay.active.rounds[0].hand=69;assert.throws(()=>ensureReplay(bad));
 startReplay(s,0);assert.throws(()=>revealReplay(s));assert.throws(()=>queueReplayBet(s,{type:'B',stake:0}));assert.equal(replayView(s).run.cursor,0);
});

test('a tie advances exactly one numbered hand even though the big road does not advance',()=>{
 const s=seed(),prefix=[3,16,29,42];s.deck=[...prefix,...s.deck.filter(c=>!prefix.includes(c))];
 startReplay(s,0);assert.equal(dealShoe(s.deck)[0].result,'T');revealReplay(s,true);
 assert.equal(replayView(s).run.cursor,1);assert.equal(replayView(s).next,2);assert.equal(replayView(s).visible.length,1);assert.equal(replayView(s).skipped,1);
});
