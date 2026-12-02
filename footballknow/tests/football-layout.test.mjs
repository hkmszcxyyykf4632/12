import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
const dom=new JSDOM('<main id="main"></main>',{url:'https://example.test/'});
Object.assign(globalThis,{document:dom.window.document,window:dom.window,location:dom.window.location,localStorage:dom.window.localStorage});
const {mountFootballTabs,libraryNavigation}=await import('../public/football-layout.mjs');
const {preMatchForm}=await import('../public/match-form.mjs');

test('match tabs retain live controls and support direct selection and keyboard navigation',()=>{
 const root=document.querySelector('main');root.innerHTML='<nav></nav><section id="a"><button id="refresh">刷新</button></section><section id="b"><input value="保留筛选"></section>';
 const input=root.querySelector('input'),refresh=root.querySelector('#refresh');let clicks=0;refresh.onclick=()=>clicks++;
 const nav=root.querySelector('nav'),select=mountFootballTabs(root,nav,[['analysis','分析',['#a']],['odds','赔率',['#b']]],{prefix:'match',initial:'odds'});
 assert.equal(root.querySelector('#match-panel-odds').hidden,false);assert.equal(root.querySelector('#match-panel-analysis').hidden,true);
 assert.equal(root.querySelector('input'),input);assert.equal(input.value,'保留筛选');
 nav.children[1].dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'ArrowLeft',bubbles:true}));
 assert.equal(nav.children[0].getAttribute('aria-selected'),'true');assert.equal(document.activeElement,nav.children[0]);
 refresh.click();assert.equal(clicks,1);
 select('odds');assert.equal(input.value,'保留筛选');
 for(const button of nav.children)assert.equal(document.getElementById(button.getAttribute('aria-controls')).getAttribute('aria-labelledby'),button.id);
});

test('library league switches stay in database rather than redirecting to fixtures',()=>{
 const root=document.querySelector('main');root.innerHTML=libraryNavigation('rankings');
 const links=[...root.querySelectorAll('.library-leagues a')];assert.equal(links.length,5);
 assert.ok(links.every(a=>a.hash==='#/rankings'));assert.equal(links.filter(a=>a.hasAttribute('aria-current')).length,1);
});

test('pre-match form excludes the current game future games missing scores and same-day date-only records',()=>{
 const match={id:'current',home:'A',away:'B',date:'2026-12-02',kickoff:'2026-12-02T20:00:00Z'};
 const game=(id,date,extra={})=>({id,date,home:'A',away:'C',homeGoals:2,awayGoals:1,finished:true,...extra});
 const matches=[game('older','2026-11-28'),game('away','2026-11-30',{home:'C',away:'A'}),game('current','2026-12-02'),game('later','2026-12-03'),game('day-only','2026-12-02'),game('not-finished','2026-12-01',{finished:false}),game('missing','2026-12-01',{homeGoals:null}),game('earlier-today','2026-12-02',{kickoff:'2026-12-02T10:00:00Z'})];
 assert.deepEqual(preMatchForm(matches,match,'A').map(m=>m.id),['earlier-today','away','older']);
 assert.deepEqual(preMatchForm(matches,match,'A',{venue:'home'}).map(m=>m.id),['earlier-today','older']);
 assert.deepEqual(preMatchForm(matches,match,'A',{venue:'away',limit:1}).map(m=>m.id),['away']);
});
