import {data} from './repository.mjs';
import {esc,cn} from './ui.mjs';

export function preMatchForm(matches,match,name,{limit=5,venue='all'}={}){
  const cutoff=Date.parse(match.kickoff||match.date);
  return matches.filter(m=>{
    if(!m.finished||m.id===match.id||![m.home,m.away].includes(name))return false;
    if(![m.homeGoals,m.awayGoals].every(n=>Number.isInteger(n)&&n>=0))return false;
    const before=m.kickoff&&match.kickoff?Date.parse(m.kickoff)<cutoff:String(m.date)<String(match.date);
    return before&&(venue==='all'||(venue==='home'?m.home===name:m.away===name));
  }).sort((a,b)=>String(b.kickoff||b.date).localeCompare(String(a.kickoff||a.date))).slice(0,limit);
}

export function mountMatchForm(target,match){
  let limit=5,venue='all';
  function draw(){
    target.innerHTML=`<div class="section-head"><div><span class="section-kicker">赛前基本面</span><h2>双方近期表现</h2></div><div class="form-controls"><label>场次<select data-form-limit aria-label="近期战绩场次"><option value="5" ${limit===5?'selected':''}>近5场</option><option value="10" ${limit===10?'selected':''}>近10场</option></select></label><label>范围<select data-form-venue aria-label="近期战绩主客场"><option value="all" ${venue==='all'?'selected':''}>全部主客场</option><option value="same" ${venue==='same'?'selected':''}>同主客场</option></select></label></div></div><div class="match-form-grid">${['home','away'].map(side=>{
      const name=match[side],rows=preMatchForm(data.matches,match,name,{limit,venue:venue==='same'?side:'all'});
      const result=m=>{const diff=(m.homeGoals-m.awayGoals)*(m.home===name?1:-1);return diff>0?'win':diff<0?'loss':'draw';};
      const count=key=>rows.filter(m=>result(m)===key).length;
      const goals=rows.reduce((n,m)=>n+(m.home===name?m.homeGoals:m.awayGoals),0),conceded=rows.reduce((n,m)=>n+(m.home===name?m.awayGoals:m.homeGoals),0);
      const club=data.teams.find(t=>t.name===name);
      return `<section class="match-form-team"><div class="section-head"><h3>${club?`<a href="#/team/${club.id}">${esc(cn(name))}</a>`:esc(cn(name))}</h3><span class="tag">${side==='home'?'主队':'客队'}</span></div>${rows.length?`<div class="form-run">${rows.map(m=>`<span class="result ${result(m)}" title="${esc(m.date+' '+cn(m.home)+' '+m.homeGoals+':'+m.awayGoals+' '+cn(m.away))}">${{win:'胜',draw:'平',loss:'负'}[result(m)]}</span>`).join('')}</div><dl class="form-metrics"><div><dt>胜 / 平 / 负</dt><dd>${count('win')} / ${count('draw')} / ${count('loss')}</dd></div><div><dt>场均进球</dt><dd>${(goals/rows.length).toFixed(1)}</dd></div><div><dt>场均失球</dt><dd>${(conceded/rows.length).toFixed(1)}</dd></div></dl><details data-form-matches="${side}"><summary>查看 ${rows.length} 场比赛明细</summary><div class="form-match-list">${rows.map(m=>`<a href="#/match/${encodeURIComponent(m.id)}"><time>${esc(m.date)}</time><span>${m.home===name?'主':'客'} · ${esc(cn(m.home===name?m.away:m.home))}</span><b class="result ${result(m)}">${m.home===name?m.homeGoals:m.awayGoals} : ${m.home===name?m.awayGoals:m.homeGoals}</b></a>`).join('')}</div></details>`:'<p class="note">当前范围没有早于本场开赛的已核对赛果。</p>'}</section>`;
    }).join('')}</div><p class="note">只统计本场开赛前已收录的完赛记录，最新在左；明细比分以本队在前。${venue==='same'?'主队取主场、客队取客场。':''}各赛事收录范围见<a href="#/sources">资料说明</a>。</p>`;
    target.querySelector('[data-form-limit]').onchange=e=>{limit=Number(e.target.value);draw();};
    target.querySelector('[data-form-venue]').onchange=e=>{venue=e.target.value;draw();};
  }
  draw();
}
