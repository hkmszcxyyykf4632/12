import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {JSDOM} from 'jsdom';

const root=new URL('../public/jingzang/',import.meta.url);
const [html,script,index,chapters,sources]=await Promise.all([
  readFile(new URL('index.html',root),'utf8'),readFile(new URL('jingzang.js',root),'utf8'),
  ...['index.json','books/qsj.json','qishi-sources.json'].map(file=>readFile(new URL(file,root),'utf8').then(JSON.parse)),
]);
const tick=()=>new Promise(resolve=>setTimeout(resolve,10));
const compact=value=>value.replace(/\s/gu,'');

test('Qishi preserves all ten source volumes, chapter boundaries, verses and conclusion',()=>{
  const book=index.find(b=>b.id==='qsj');
  assert.equal(book.tradition,'hanchuan');assert.equal(book.unit,'卷');
  assert.equal(sources.canonicalNumber,'T0024');
  assert.equal(book.ch.length,10);assert.equal(chapters.length,10);assert.equal(sources.volumes.length,10);
  assert.equal(new Set(sources.volumes.map(v=>v.revision)).size,10);
  chapters.forEach((chapter,i)=>{
    const text=chapter.p.join('');assert.ok(text.length>7000);
    assert.equal(createHash('sha256').update(text).digest('hex'),sources.volumes[i].textSha256);
    assert.equal(text.length,sources.volumes[i].charactersWithPunctuation);
    assert.equal(chapter.p.length,sources.volumes[i].paragraphs);
    assert.equal(book.ch[i].sourceUrl,sources.volumes[i].permalink);
    assert.doesNotMatch(text,/\[编辑\]|姊妹计划|mw-parser/);
  });
  assert.equal(book.chars,chapters.reduce((n,c)=>n+c.p.join('').length,0));
  assert.equal(chapters[0].p[0],'閻浮洲品第一');
  assert.match(chapters[0].p[1],/^如是我聞。一時婆伽婆/);
  assert.ok(chapters[0].p.includes('起世經欝單越洲品第二之一'));
  assert.match(chapters[0].p.at(-1),/今檢開元錄。丹藏為正/);
  assert.match(compact(chapters[3].p.join('')),/自然清淨得涅槃/);
  assert.match(chapters[9].p[0],/最勝品第十二之餘/);
  assert.match(chapters[9].p.at(-1),/佛說經已。諸比丘等。歡喜奉行。$/);
});

test('Qishi is discoverable in the Han tradition and every volume opens without autoplay',async t=>{
  const dom=new JSDOM(html,{url:'https://culture.test/#fo-hanchuan',runScripts:'outside-only'}),w=dom.window;
  t.after(()=>w.close());w.scrollTo=()=>{};w.jingzangCountVisit=()=>{};
  let spoken=0;w.speechSynthesis={getVoices:()=>[],cancel:()=>{},speak:()=>{spoken++;}};
  w.fetch=async path=>({ok:true,json:async()=>JSON.parse(await readFile(new URL(path,root),'utf8'))});
  w.eval(script);await tick();await tick();
  const $=selector=>w.document.querySelector(selector);
  const go=async hash=>{w.location.hash=hash;await tick();await tick();};
  assert.ok($('#app a[href="#b-qsj-1"]'));
  for(let i=1;i<=10;i++){
    await go('#b-qsj-'+i);
    assert.equal($('#chapter').options.length,10);assert.equal($('#chapter').value,String(i-1));
    assert.equal(compact($('#text').textContent),compact(chapters[i-1].p.join('')));
    assert.equal($('#prev').disabled,i===1);assert.equal($('#next').disabled,i===10);
    assert.equal($('#reading-options').open,false);
    assert.equal($('#culture-menu a[aria-current="page"]').hash,'#fo-hanchuan');
    assert.ok([...w.document.querySelectorAll('aside a')].some(a=>a.href===sources.volumes[i-1].permalink));
  }
  assert.equal(spoken,0);
  const search=$('#find');search.value='歡喜奉行';search.dispatchEvent(new w.Event('input',{bubbles:true}));
  assert.match($('#hits').textContent,/歡喜奉行/);
  $('#prev').click();await tick();await tick();assert.equal(w.location.hash,'#b-qsj-9');
  $('#next').click();await tick();await tick();assert.equal(w.location.hash,'#b-qsj-10');
});
