import {main,esc,pageHeading} from './ui.mjs';

export function renderInteractiveQA() {
  const key='fengyi.qa.v1';
  let saved=[];
  try {
    const records=JSON.parse(localStorage.getItem(key)||'[]');
    if(Array.isArray(records))saved=records.filter(m=>m&&['user','assistant'].includes(m.role)&&typeof m.content==='string').slice(-30);
  } catch {}
  const messages=saved.map(m=>`<article class="qa-message"><header>${m.role==='user'?'你':'峰弈'}</header><p>${esc(m.content)}</p></article>`).join('');
  main.innerHTML=`<section class="qa-page">${pageHeading('互动记录','自由问答已关闭。足球、赛马和市场分析在各自页面更新。')}<div id="qa-messages">${messages}</div>${saved.length?'<button class="button quiet" id="qa-clear">清空本机记录</button>':''}<a class="button secondary" href="#/">返回首页</a></section>`;
  const clear=main.querySelector('#qa-clear');
  if(clear)clear.onclick=()=>{try{localStorage.removeItem(key);}catch{}main.querySelector('#qa-messages').replaceChildren();clear.remove();};
  return ()=>{};
}
