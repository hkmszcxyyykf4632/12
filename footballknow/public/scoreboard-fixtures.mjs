import {confirmedScore, dailyScore, preferIncomingScore} from './score-reconciliation.mjs';

const leagues = new Map([['英超','epl'],['西甲','laliga'],['意甲','seriea'],['德甲','bundesliga'],['欧冠','ucl']]);
const pairKey = (c,h,a) => JSON.stringify([c,h,a]);
const slotKey = (c,t) => JSON.stringify([c,Date.parse(t)]);
const add = (index,key,row) => {const group=index.get(key)||[];group.push(row);index.set(key,group);};

export function scoreboardCompetitions(snapshot) {
  const ids = new Map();
  for(const m of snapshot?.matches||[]) {
    if(m.competition && m.competitionId && !ids.has(m.competition)) ids.set(m.competition,m.competitionId);
  }
  for(const m of snapshot?.scoreboardFixtures||[]) {
    if(m.competition && m.competitionId && !ids.has(m.competition)) ids.set(m.competition,m.competitionId);
  }
  return ids;
}

export function addScoreboardFixtures(rows, snapshot, date, now, previousDay = '') {
  if(!snapshot?.scoreboardFixtures?.length)return;
  const slots=new Map(), teams=new Map(), extra=[], matched=new Set();
  const competitions=scoreboardCompetitions(snapshot);
  for(const row of rows) {
    add(slots,slotKey(row.competition,row.kickoff),row);
    add(teams,pairKey(row.competition,row.homeLabel,row.awayLabel),row);
  }
  const seen=new Set();
  for(const g of snapshot.scoreboardFixtures) {
    const elapsed=now-Date.parse(g.kickoff);
    const carriesOver=previousDay && g.day===previousDay && g.started && elapsed>=0 && elapsed<4*3600000;
    if((date && g.day!==date && !carriesOver) || !/^dqd:\d+$/.test(g.id) || seen.has(g.id))continue;
    seen.add(g.id);
    const h=g.teams?.home,a=g.teams?.away;
    if(!h?.label || !a?.label || h.id===a.id || !Number.isFinite(Date.parse(g.kickoff))) continue;
    const pair=teams.get(pairKey(g.competition,h.label,a.label))||[];
    const exact=pair.filter(r=>Date.parse(r.kickoff)===Date.parse(g.kickoff));
    if(exact.length) {
      for(const row of exact)matched.add(row);
      if(exact.length!==1 || !g.started)continue;
      const row=exact[0], score=dailyScore(g);
      if((!row.scoreProvider || !confirmedScore(row)&&confirmedScore(score) || row.delayed)
          && preferIncomingScore(row,score)) {
        Object.assign(row,score,{status:g.finished?'已完赛':g.status,delayed:!g.finished&&now-Date.parse(score.updatedAt)>180000});
        if(row.teams)row.teams={home:{...row.teams.home,goals:score.homeGoals},away:{...row.teams.away,goals:score.awayGoals}};
      }
      continue;
    }
    // Two feeds can disagree on kickoff after a postponement. Keep this separate from the prediction ledger.
    if(pair.some(r=>Math.abs(Date.parse(r.kickoff)-Date.parse(g.kickoff))<12*3600000))continue;
    extra.push(g);
  }
  for(const g of extra) {
    // An unresolved catalogue entry in this exact slot could be the same match under different translations.
    if((slots.get(slotKey(g.competition,g.kickoff))||[]).some(r=>!matched.has(r)))continue;
    const h=g.teams.home,a=g.teams.away, score=dailyScore(g);
    rows.push({...g,...score,id:g.id,key:g.id,dailyId:null,scoreOnly:true,local:null,quotes:[],
      league:leagues.get(g.competition)||null,competitionId:competitions.get(g.competition),
      home:h.name,away:a.name,homeLabel:h.label,awayLabel:a.label,status:g.finished?'已完赛':g.status,
      delayed:!g.finished&&(g.started||Date.parse(g.kickoff)<=now)&&now-Date.parse(score.updatedAt)>180000});
  }
}
