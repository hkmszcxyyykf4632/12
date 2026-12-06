import test from 'node:test';
import assert from 'node:assert/strict';
import {addScoreboardFixtures,scoreboardCompetitions} from '../public/scoreboard-fixtures.mjs';
import {dailyRows} from '../public/daily-core.mjs';
import {supportsFootballAnalysis} from '../public/football-scope.mjs';
const at=Date.parse('2026-12-06T15:20:00Z');
function fixture(id='dqd:123'){
 return {id,competitionId:'dqd:12',competition:'法甲',kickoff:'2026-12-06T14:00:00Z',day:'2026-12-06',
   teams:{home:{id:'dqd:1',label:'特鲁瓦',name:'特鲁瓦',goals:1},away:{id:'dqd:2',label:'里昂',name:'里昂',goals:2}},
   started:true,finished:false,state:'live',status:'下半场',clock:"75'",scoreScope:'90分钟含补时',scoreProvider:'懂球帝',
   scoreUpdatedAt:new Date(at).toISOString(),source:'https://m.dongqiudi.com/zhibo/123'};
}
const normal=()=>({...fixture('espn:99'),homeLabel:'特鲁瓦',awayLabel:'里昂',competitionId:'710',
  started:false,state:'scheduled',scoreProvider:null,updatedAt:'2026-12-05T12:00:00Z'});
test('extra fixtures fill vacant slots without generating predictions or duplicate competition filters',()=>{
 const q=fixture(),snap={matches:[normal()],scoreboardFixtures:[q]}, rows=[];
 addScoreboardFixtures(rows,snap,'2026-12-06',at);
 assert.equal(rows[0].homeGoals,1);assert.equal(rows[0].awayGoals,2);
 assert.equal(rows[0].dailyId,null);assert.equal(rows[0].competitionId,'710');
 assert.equal(supportsFootballAnalysis(rows[0]),false);
 assert.equal(scoreboardCompetitions(snap).size,1);
 const tomorrow=[];addScoreboardFixtures(tomorrow,snap,'2026-12-07',at);assert.deepEqual(tomorrow,[]);
});
test('verified both teams and exact kickoff can update existing record, ambiguous or shifted cards do not duplicate',()=>{
 const snap={scoreboardFixtures:[fixture()]}, canonical=normal(), rows=[canonical];
 addScoreboardFixtures(rows,snap,'2026-12-06',at);assert.equal(rows.length,1);assert.equal(rows[0].clock,"75'");
 assert.equal(rows[0].id,'espn:99');
 for(const list of [[normal(),normal()],[{...normal(),kickoff:'2026-12-06T15:00:00Z'}],[{...normal(),homeLabel:'异译'}]]){
  const n=list.length;addScoreboardFixtures(list,snap,'2026-12-06',at);assert.equal(list.length,n);assert.equal(list[0].state,'scheduled');
 }
 const old={...normal(),started:true,finished:true,homeGoals:1,awayGoals:2,state:'finished',scoreScope:'90分钟含补时'};
 addScoreboardFixtures([old],snap,'2026-12-06',at);assert.equal(old.finished,true);
});

test('today continues a live game after Hong Kong midnight and removes it after the final whistle',()=>{
 const now=Date.parse('2026-12-06T16:30:00Z'), date='2026-12-07';
 const game={...fixture(),kickoff:'2026-12-06T15:30:00Z',scoreUpdatedAt:new Date(now).toISOString()};
 const snap={matches:[],scoreboardFixtures:[game]};
 assert.deepEqual(dailyRows(snap,[],{date,now}).map(m=>m.id),[game.id]);
 assert.equal(dailyRows(snap,[],{date:'2026-12-05',now}).length,0);
 assert.equal(dailyRows(snap,[],{date,now:now+4*3600000}).length,0);
 Object.assign(game,{finished:true,state:'finished',status:'已完赛'});
 assert.equal(dailyRows(snap,[],{date,now}).length,0);
 assert.equal(dailyRows(snap,[],{date:'2026-12-06',now})[0].finished,true);
});
