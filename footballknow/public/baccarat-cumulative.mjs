import {STORAGE_KEY,BET_NAMES,dealShoe,settleRound,ledgerTotals} from './baccarat-core.mjs';
import {studyRounds} from './baccarat-study.mjs';

export const CUMULATIVE_KEY=STORAGE_KEY+'.totals';
const fields=['opened','rounds','tickets','stake','returned','profit','wins','losses','pushes'];
const emptyTotals=()=>Object.fromEntries(fields.map(key=>[key,0]));
export const newCumulative=()=>({version:1,shoes:[]});
const validId=id=>typeof id==='string'&&id.length>0&&id.length<=200;
function checkTotals(t){
 if(!t||fields.some(key=>!Number.isSafeInteger(t[key])||(key!=='profit'&&t[key]<0))||t.profit!==t.returned-t.stake||t.rounds>t.tickets||t.rounds>t.opened||t.wins+t.losses+t.pushes!==t.tickets)throw Error('累计记录无法读取，已保留原记录，请勿清理浏览器数据。');
}
export function restoreCumulative(raw){
 if(raw===null)return newCumulative();
 const ledger=JSON.parse(raw);
 if(ledger?.version!==1||!Array.isArray(ledger.shoes))throw Error('累计记录格式无法读取，已保留原记录。');
 const ids=new Set();
 for(const shoe of ledger.shoes){
  if(!validId(shoe?.id)||ids.has(shoe.id)||typeof shoe.createdAt!=='string'||!Array.isArray(shoe.runs))throw Error('累计靴记录无法读取，已保留原记录。');
  ids.add(shoe.id);checkTotals(shoe.legacy);checkTotals(shoe.study);
  const runs=new Set();
  for(const run of shoe.runs){if(!validId(run?.id)||runs.has(run.id))throw Error('累计模拟记录无法读取，已保留原记录。');runs.add(run.id);checkTotals(run);}
 }
 if(ledger.baseline){
  const b=ledger.baseline,seen=new Set();
  if(typeof b.startedAt!=='string'||!Number.isFinite(Date.parse(b.startedAt))||!Array.isArray(b.shoes))throw Error('重新统计起点无法读取。');
  for(const shoe of b.shoes){
   if(!validId(shoe.id)||seen.has(shoe.id)||!Number.isSafeInteger(shoe.legacyOpened)||shoe.legacyOpened<0||!Array.isArray(shoe.runs)||!Array.isArray(shoe.study)||typeof shoe.ignoreStudy!=='boolean')throw Error('重新统计记录无法读取。');
   seen.add(shoe.id);const runs=new Set(),hands=new Set();
   for(const run of shoe.runs){if(!validId(run.id)||runs.has(run.id)||!Number.isSafeInteger(run.opened)||run.opened<0)throw Error('重新统计模拟记录无效。');runs.add(run.id);}
   for(const entry of shoe.study){
    if(!Number.isInteger(entry.hand)||entry.hand<1||entry.hand>70||hands.has(entry.hand)||!Array.isArray(entry.bets))throw Error('重新统计回看记录无效。');
    hands.add(entry.hand);const types=new Set();
    for(const bet of entry.bets){if(!Object.hasOwn(BET_NAMES,bet.type)||types.has(bet.type)||!Number.isSafeInteger(bet.stake)||bet.stake<0)throw Error('重新统计投注记录无效。');types.add(bet.type);}
   }
  }
 }
 return ledger;
}
const summarize=rounds=>({opened:rounds.length,...ledgerTotals(rounds)});
function addTotals(items){
 const total=emptyTotals();
 for(const item of items)for(const key of fields){total[key]+=item[key];if(!Number.isSafeInteger(total[key]))throw Error('累计金额已超出可精确计算的范围。');}
 return total;
}
export function mergeCumulative(ledger,sessions){
 const shoes=new Map(ledger.shoes.map(shoe=>[shoe.id,shoe]));
 // The current session is supplied last so its latest snapshot replaces an archive copy.
 for(const session of new Map(sessions.map(s=>[s.id,s])).values()){
  if(!validId(session.id))throw Error('这靴缺少记录编号，暂不能加入累计。');
  const baseline=ledger.baseline?.shoes.find(shoe=>shoe.id===session.id);
  const hands=dealShoe(session.deck),old=shoes.get(session.id),runs=new Map((old?.runs||[]).map(run=>[run.id,run]));
  for(const run of [...(session.replay?.history||[]),...(session.replay?.active?[session.replay.active]:[])]){
   if(!run.rounds.length&&!runs.has(run.id))continue;
   runs.set(run.id,{id:run.id,...summarize(run.rounds.slice(baseline?.runs.find(r=>r.id===run.id)?.opened||0).map(entry=>settleRound(hands[entry.hand-1],entry.bets,entry.rates)))});
  }
  shoes.set(session.id,{id:session.id,createdAt:session.createdAt,runs:[...runs.values()],legacy:summarize(session.rounds.map((entry,i)=>settleRound(hands[i],entry.bets,entry.rates)).slice(baseline?.legacyOpened||0)),study:summarize(periodStudyRounds(session,hands,baseline))});
 }
 const result={version:1,shoes:[...shoes.values()],...(ledger.baseline?{baseline:ledger.baseline}:{})};
 cumulativeSummary(result);
 return result;
}
export function cumulativeSummary(ledger){
 const shoes=ledger.shoes.map(shoe=>{
  const sequential=addTotals([shoe.legacy,...shoe.runs]),total=addTotals([sequential,shoe.study]);
  return {id:shoe.id,createdAt:shoe.createdAt,...total,sequential,study:shoe.study};
 }).filter(shoe=>shoe.opened>0);
 return {...addTotals(shoes),startedAt:ledger.baseline?.startedAt||null,shoeCount:shoes.length,bettingShoes:shoes.filter(shoe=>shoe.tickets>0).length,shoes};
}

function periodStudyRounds(session,hands,baseline){
 if(!baseline)return studyRounds(session,hands);
 if(baseline.ignoreStudy)return [];
 return session.study.entries.map(entry=>{
  const before=baseline.study.find(old=>old.hand===entry.hand);
  const bets=entry.bets.map(bet=>({...bet,stake:Math.max(0,bet.stake-(before?.bets.find(old=>old.type===bet.type)?.stake||0))})).filter(bet=>bet.stake>0);
  return settleRound(hands[entry.hand-1],bets,entry.rates);
 }).filter(round=>round.tickets.length);
}
export function resetCumulative(ledger,sessions,startedAt=new Date().toISOString()){
 const current=mergeCumulative(ledger,sessions),baselines=new Map((ledger.baseline?.shoes||[]).map(shoe=>[shoe.id,shoe]));
 for(const shoe of current.shoes){
  const old=baselines.get(shoe.id),runs=new Map((old?.runs||[]).map(run=>[run.id,run]));
  for(const run of shoe.runs)runs.set(run.id,{id:run.id,opened:run.opened+(old?.runs.find(r=>r.id===run.id)?.opened||0)});
  baselines.set(shoe.id,{id:shoe.id,runs:[...runs.values()],legacyOpened:shoe.legacy.opened+(old?.legacyOpened||0),study:[],ignoreStudy:true});
 }
 for(const session of new Map(sessions.map(s=>[s.id,s])).values()){
  const old=baselines.get(session.id),runs=new Map((old?.runs||[]).map(run=>[run.id,run]));
  for(const run of [...(session.replay?.history||[]),...(session.replay?.active?[session.replay.active]:[])])runs.set(run.id,{id:run.id,opened:run.rounds.length});
  baselines.set(session.id,{id:session.id,runs:[...runs.values()],legacyOpened:session.rounds.length,study:session.study.entries.filter(e=>e.bets.length).map(e=>({hand:e.hand,bets:e.bets.map(b=>({...b}))})),ignoreStudy:false});
 }
 return {version:1,shoes:[],baseline:{startedAt,shoes:[...baselines.values()]}};
}
