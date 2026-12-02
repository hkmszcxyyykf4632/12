import {api} from './api.mjs';
import {esc} from './ui.mjs';
import {data,markets,findMatch} from './repository.mjs';
import {league} from './league.mjs';
import {quotesForMatch} from './settlement.mjs';
import {handicapAlerts} from './odds-alerts.mjs';
import {motivationHtml,alertsHtml} from './daily-research.mjs';
import {matchResearchHtml} from './match-research.mjs';
import {forecastsHtml,forecastSummaryHtml} from './football-forecasts.mjs';

export function researchMatches(value,match,leagueId){
  return value?.league===leagueId&&value.matchId===match.id&&value.home===match.home&&value.away===match.away
    &&value.date===match.date&&(!match.kickoff||Date.parse(value.kickoff)===Date.parse(match.kickoff));
}

export function mountMatchResearch(target,match){
  const controller=new AbortController();let value=null,tab='intent',busy=false,detailBusy=false,forecast=null,forecastLoading=false,forecastError='',loadError='';
  target.innerHTML=`<div class="section-head"><h2>分析依据</h2><button class="button secondary compact" data-research-refresh>更新分析资料</button></div><p data-research-status role="status">正在读取本场分析…</p><details class="match-context analysis-disclosure" data-research-evidence data-disclosure="match-context"><summary>背景、变盘与阵容依据</summary><div class="tabs" role="group" aria-label="本场分析分类">${[['intent','比赛背景'],['odds','变盘提醒'],['detail','首发对比 · 天气 · 近况']].map(([k,t])=>`<button data-research-tab="${k}" aria-pressed="${k===tab}">${t}</button>`).join('')}</div><div data-research-content></div></details>`;
  const status=target.querySelector('[data-research-status]'),content=target.querySelector('[data-research-content]');
  const forecastPanel=document.createElement('div');target.insertBefore(forecastPanel,target.firstChild);
  function paint(){
    if(controller.signal.aborted)return;
    const current=findMatch(match.id)||match;
    const row={...value?.match,...current,quotes:[...(value?.match?.quotes||[]),...quotesForMatch(markets,current)]};
    const opened=new Map([...target.querySelectorAll('details[data-disclosure]')].map(d=>[d.dataset.disclosure,d.open]));
    const loading=forecastLoading&&!forecast;
    forecastPanel.innerHTML=loading?'<div class="empty" role="status">已匹配本场比赛，正在读取保存的预测…</div>':forecastError&&!forecast?`<div class="empty" role="status">${esc(forecastError)}</div>`:value?.match?`<div class="match-analysis-heading"><span class="section-kicker">峰弈赛事分析</span><h2>${current.finished?'预测记录与赛后复盘':'本场预测'}</h2></div><div class="forecast-brief">${forecastSummaryHtml({...value.match,league:league.id},forecast)}</div><div data-forecast-full>${forecastsHtml({...value.match,league:league.id},forecast)}</div>${forecastError?`<p role=\"status\">${esc(forecastError)}</p>`:''}`:`<div class=\"empty\" role=\"status\">${esc(loadError||value?.message||'正在匹配本场比赛并读取赛前预测…')}</div>`;
    target.querySelectorAll('[data-research-tab]').forEach(b=>{b.classList.toggle('active',b.dataset.researchTab===tab);b.setAttribute('aria-pressed',String(b.dataset.researchTab===tab));});
    content.innerHTML=tab==='intent'?motivationHtml(row):tab==='odds'?alertsHtml(row,handicapAlerts(row,{data,markets})):value?.supplement?matchResearchHtml(value.supplement):'<div class="empty">'+(detailBusy?'正在核对本场首发、近况与天气…':'打开后读取本场阵容、天气和近期战绩。')+'</div>';
    target.querySelectorAll('details[data-disclosure]').forEach(d=>{if(opened.has(d.dataset.disclosure))d.open=opened.get(d.dataset.disclosure);});
  }
  async function load(detail=false){
    if(detail?detailBusy:busy)return;
    if(detail)detailBusy=true;else busy=true;
    status.textContent=detail?'正在核对首发与历史比赛，首次读取可能稍久…':'正在更新本场分析…';paint();
    try{
      const next=await api(`/api/match/research?league=${league.id}&match_id=${encodeURIComponent(match.id)}${detail?'&include_detail=true':''}`,{signal:controller.signal,timeout:150000});
      if(controller.signal.aborted)return;
      if(!researchMatches(next,match,league.id))throw Error('分析与本场身份不一致，未载入这份资料。');
      value={...next,supplement:next.supplement||value?.supplement};
      loadError='';
      if(next.match?.id){
        forecastLoading=true;forecastError='';paint();
        try{forecast=await api(`/api/daily-football/${encodeURIComponent(next.match.id)}/forecast`,{signal:controller.signal,timeout:15000});}
        catch{forecastError=forecast?'预测连接暂时中断，仍显示上次成功读取的记录。':'保存的预测暂时无法读取，请点击“更新分析资料”重试。';}
        finally{forecastLoading=false;}
      }
      status.textContent=[next.paused?'同步已暂停，显示已保存资料。':'',next.message||'',next.match?.updatedAt?'资料时间 '+new Date(next.match.updatedAt).toLocaleString('zh-CN',{hour12:false}):''].filter(Boolean).join(' ');
    }catch(error){if(!controller.signal.aborted){loadError=error.message;status.textContent=error.message;}}
    finally{if(detail)detailBusy=false;else busy=false;paint();}
  }
  target.querySelectorAll('[data-research-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.researchTab;paint();if(tab==='detail'&&!value?.supplement)load(true);});
  target.querySelector('[data-research-refresh]').onclick=()=>load(tab==='detail');
  load();const timer=setInterval(()=>{if(!document.hidden)load(tab==='detail');},60000);
  return()=>{controller.abort();clearInterval(timer);};
}
