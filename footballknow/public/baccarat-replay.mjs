import {dealShoe,settleBet,settleRound,validRates} from './baccarat-core.mjs';
import {STUDY_METHODS} from './baccarat-study.mjs';

const copy=value=>JSON.parse(JSON.stringify(value));
function newRun(start,rates){
  return {id:globalThis.crypto.randomUUID(),start,cursor:start,rounds:[],pending:[],rates:{...rates},method:'未分类',reason:''};
}
export function ensureReplay(session){
  session.replay??={version:1,active:newRun(0,session.rates),history:[]};
  const replay=session.replay,length=dealShoe(session.deck).length;
  if(replay.version!==1||!Array.isArray(replay.history)||replay.history.length>20)throw Error('逐口模拟记录无法读取');
  for(const run of [replay.active,...replay.history]){
    if(!run||typeof run.id!=='string'||!Number.isInteger(run.start)||!Number.isInteger(run.cursor)||run.start<0||run.cursor<run.start||run.cursor>length||!Array.isArray(run.rounds)||run.rounds.length!==run.cursor-run.start||!Array.isArray(run.pending)||!validRates(run.rates)||!STUDY_METHODS.includes(run.method)||typeof run.reason!=='string'||run.reason.length>2000)throw Error('逐口模拟进度无效');
    const hands=dealShoe(session.deck);
    const check=(bets,rates)=>{
      if(!Array.isArray(bets)||bets.length>7||new Set(bets.map(b=>b.type)).size!==bets.length)throw Error('逐口模拟投注无效');
      bets.forEach(b=>settleBet(hands[0],b,rates));
    };
    check(run.pending,run.rates);
    if(run.cursor===length&&run.pending.length)throw Error('结束的模拟不能有待投注');
    run.rounds.forEach((r,i)=>{
      if(r.hand!==run.start+i+1||!validRates(r.rates)||!STUDY_METHODS.includes(r.method)||typeof r.reason!=='string'||r.reason.length>2000||typeof r.review!=='string'||r.review.length>2000)throw Error('逐口模拟结算无效');
      check(r.bets,r.rates);
    });
  }
  return replay;
}
export function startReplay(session,start){
  const length=dealShoe(session.deck).length;
  if(!Number.isInteger(start)||start<0||start>length)throw Error(`请选择 0 至 ${length} 口之间的起点`);
  const replay=ensureReplay(session),old=replay.active;
  if(old.rounds.length||old.pending.length||old.reason)replay.history=[...replay.history,copy(old)].slice(-20);
  replay.active=newRun(start,session.rates);
  return replay.active;
}
export function replayView(session,hands=dealShoe(session.deck)){
  const run=ensureReplay(session).active;
  const rounds=run.rounds.map(e=>({...settleRound(hands[e.hand-1],e.bets,e.rates),entry:e}));
  return {run,visible:hands.slice(0,run.cursor),rounds,next:run.cursor<hands.length?run.cursor+1:null,skipped:rounds.filter(r=>!r.tickets.length).length};
}
export function queueReplayBet(session,bet){
  const run=ensureReplay(session).active,hands=dealShoe(session.deck);
  if(run.cursor>=hands.length)throw Error('本段已经结束，请选择新的起点');
  settleBet(hands[0],bet,session.rates);
  const old=run.pending.find(b=>b.type===bet.type);
  if(old&&old.stake+bet.stake>100000000)throw Error('同一项目累计金额超过上限。');
  if(!run.pending.length)run.rates={...session.rates};
  if(old)old.stake+=bet.stake;else run.pending.push({...bet});
}
export function revealReplay(session,skip=false){
  const run=ensureReplay(session).active,hands=dealShoe(session.deck);
  if(run.cursor>=hands.length)throw Error('本段已经结束，请选择新的起点');
  if(skip&&run.pending.length)throw Error('本口有待投注，请先移除后再选择不投注');
  if(!skip&&!run.pending.length)throw Error('请先加入模拟投注，或选择不投注直接开牌');
  const entry={hand:run.cursor+1,bets:copy(run.pending),rates:{...run.rates},method:run.method,reason:run.reason,review:''};
  run.rounds.push(entry);run.cursor++;run.pending=[];run.method='未分类';run.reason='';
  return {...settleRound(hands[entry.hand-1],entry.bets,entry.rates),entry};
}
export function openReplayRun(session,id){
  const replay=ensureReplay(session),index=replay.history.findIndex(r=>r.id===id);
  if(index<0)throw Error('找不到这段模拟记录');
  const previous=replay.history.splice(index,1)[0];
  replay.history.push(copy(replay.active));replay.history=replay.history.slice(-20);replay.active=previous;
}
