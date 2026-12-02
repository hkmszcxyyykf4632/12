import {LEAGUES,league} from './league.mjs';

/** Move existing sections, preserving their controls, listeners and refresh targets. */
export function mountFootballTabs(root,nav,groups,{prefix='football',initial=groups[0][0],onSelect}={}){
  nav.classList.add('football-tabs');nav.setAttribute('role','tablist');
  const panels=new Map();let previous=nav;
  for(const [key,title,selectors] of groups){
    const panel=document.createElement('section');
    panel.id=`${prefix}-panel-${key}`;panel.className='football-panel';
    panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby',`${prefix}-tab-${key}`);panel.tabIndex=0;
    for(const selector of selectors){const node=root.querySelector(selector);if(node)panel.append(node);}
    previous.after(panel);previous=panel;panels.set(key,panel);
    const button=document.createElement('button');button.type='button';button.id=`${prefix}-tab-${key}`;
    button.textContent=title;button.dataset.footballTab=key;button.setAttribute('role','tab');button.setAttribute('aria-controls',panel.id);nav.append(button);
  }
  function select(key,notify=true){
    if(!panels.has(key))key=groups[0][0];
    for(const [id,panel] of panels)panel.hidden=id!==key;
    for(const button of nav.children){const active=button.dataset.footballTab===key;button.setAttribute('aria-selected',String(active));button.tabIndex=active?0:-1;}
    if(notify)onSelect?.(key);
  }
  nav.addEventListener('click',event=>{const button=event.target.closest('[data-football-tab]');if(button&&nav.contains(button))select(button.dataset.footballTab);});
  nav.addEventListener('keydown',event=>{
    const keys=groups.map(g=>g[0]),index=keys.indexOf(event.target.dataset.footballTab);if(index<0)return;
    const next=event.key==='ArrowRight'?(index+1)%keys.length:event.key==='ArrowLeft'?(index+keys.length-1)%keys.length:event.key==='Home'?0:event.key==='End'?keys.length-1:null;
    if(next!==null){event.preventDefault();select(keys[next]);nav.children[next].focus();}
  });
  select(initial,false);return select;
}

export function libraryNavigation(active='teams'){
  const route=active==='rankings'?'rankings':'teams';
  return `<nav class="football-library" aria-label="足球资料库"><div class="library-title">足球资料库</div><div class="library-leagues" aria-label="资料库赛事">${Object.values(LEAGUES).map(l=>`<a href="./?league=${l.id}#/${route}" ${l.id===league.id?'aria-current="true"':''}>${l.name}</a>`).join('')}</div><div class="library-sections"><a href="#/teams" ${active==='teams'?'aria-current="page"':''}>球队与球员</a><a href="#/rankings" ${active==='rankings'?'aria-current="page"':''}>积分与数据榜</a><a href="#/matches/league/${league.id}">联赛赛程 ↗</a></div></nav>`;
}
