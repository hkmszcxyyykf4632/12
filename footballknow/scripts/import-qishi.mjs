import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {JSDOM} from 'jsdom';

// Fixed revisions keep later re-imports from silently changing the source text.
const revisions=[1515015,1515016,1515018,1515019,1515020,1515021,1515022,1515023,1515024,1515025];
const numerals=['一','二','三','四','五','六','七','八','九','十'];
const root=new URL('../public/jingzang/',import.meta.url);
const cache=process.argv[2]&&resolve(process.argv[2]);
const hash=value=>createHash('sha256').update(value).digest('hex');
const compact=value=>value.replace(/\s/gu,'');
const chapters=[],volumes=[];

for(let i=0;i<10;i++){
  const number=String(i+1).padStart(2,'0'),title=`起世經/${number}`;
  const url=`https://zh.wikisource.org/wiki/${title}`;
  const permalink=`https://zh.wikisource.org/w/index.php?title=${encodeURIComponent(title)}&oldid=${revisions[i]}`;
  let response;
  if(cache){
    try{response=JSON.parse(await readFile(resolve(cache,`wiki-volume-${number}.json`),'utf8'));}
    catch(error){if(error.code!=='ENOENT')throw error;}
  }
  if(!response){
    const api='https://zh.wikisource.org/w/api.php?'+new URLSearchParams({action:'parse',oldid:String(revisions[i]),prop:'text|revid',format:'json'});
    const result=await fetch(api,{signal:AbortSignal.timeout(30000),headers:{'User-Agent':'Fengyi-Culture-Library/1.0 (https://tripitaka.shop)'}});
    assert.equal(result.ok,true,`Volume ${i+1}: HTTP ${result.status}`);
    response=await result.json();
    if(cache){await mkdir(cache,{recursive:true});await writeFile(resolve(cache,`wiki-volume-${number}.json`),JSON.stringify(response));}
  }
  assert.equal(response.parse?.revid,revisions[i]);
  const html=response.parse.text['*'],dom=new JSDOM(html);
  const container=dom.window.document.querySelector('.mw-parser-output');
  assert.ok(container);
  const p=[],retained=[];
  let started=false,translatorFound=false;
  for(const node of container.children){
    const heading=node.querySelector('h2,h3,h4');
    if(heading?.tagName==='H2'&&heading.textContent.trim()===`起世經卷第${numerals[i]}`){started=true;continue;}
    if(!started)continue;
    if(node.tagName==='P'){
      const text=node.textContent.trim();
      if(!text)continue;
      if(!translatorFound&&text==='隋天竺三藏闍那崛多等譯'){translatorFound=true;continue;}
      retained.push(text);
      // The source runs the second chapter heading into the preceding paragraph.
      const inlineHeading='起世經欝單越洲品第二之一';
      if(i===0&&text.endsWith(inlineHeading))p.push(text.slice(0,-inlineHeading.length),inlineHeading);
      else p.push(text);
    }else if(node.tagName==='PRE'){
      retained.push(node.textContent);
      p.push(...node.textContent.split('\n').map(line=>line.trim()).filter(Boolean));
    }else if(heading&&['H3','H4'].includes(heading.tagName)){
      const text=heading.textContent.trim();retained.push(text);p.push(text);
    }else if(node.textContent.trim()){
      throw new Error(`Unreviewed source block in volume ${i+1}: ${node.tagName} ${node.className}`);
    }
  }
  assert.ok(started&&(i!==0||translatorFound),`Volume ${i+1}: source title/byline`);
  assert.equal(compact(p.join('')),compact(retained.join('')),`Volume ${i+1}: no text lost`);
  const text=p.join('');assert.ok(text.length>7000,`Volume ${i+1}: unexpected truncation`);
  assert.doesNotMatch(text,/\[编辑\]|姊妹计划|mw-parser/);
  chapters.push({p});
  volumes.push({volume:i+1,url,permalink,revision:revisions[i],sourceHtmlSha256:hash(html),textSha256:hash(text),paragraphs:p.length,charactersWithPunctuation:text.length,start:text.slice(0,100),end:text.slice(-120)});
  dom.window.close();
}
assert.match(chapters[0].p.join(''),/如是我聞。一時婆伽婆/);
assert.match(chapters[9].p.at(-1),/佛說經已。諸比丘等。歡喜奉行。$/);
const metadata={
  id:'qsj',name:'起世经',full:'起世经',cat:'佛',tradition:'hanchuan',unit:'卷',
  by:'隋 · 闍那崛多等 译',
  intro:'全十卷、十二品，收于《大正藏》阿含部（T0024）。由比丘问世界如何成立、散坏与安住展开，叙述四洲、诸天、众生所居及世界成坏，呈现佛教经典中的宇宙观。',
  src:'维基文库《起世經》十卷电子本。保留原文、品名、偈颂及底本附注；移除网页导航和重复卷名，译者题署列于页首。偈颂按原行分段，卷一第二品的行内标题另起一段。每卷附固定版本链接。',
  sourceUrl:'https://zh.wikisource.org/wiki/起世經',sourceLabel:'查看本卷经文来源',
  licenseUrl:'https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans',
  licenseLabel:'古籍正文属公版；电子整理文本署名维基文库贡献者，依 CC BY-SA 4.0 分享。',
  chars:volumes.reduce((sum,v)=>sum+v.charactersWithPunctuation,0),plain:0,
  ch:volumes.map((v,i)=>({t:`卷第${numerals[i]}`,sourceUrl:v.permalink}))
};
const index=JSON.parse(await readFile(new URL('index.json',root),'utf8'));
const previous=index.findIndex(b=>b.id==='qsj');
if(previous>=0)index[previous]=metadata;
else index.splice(index.findIndex(b=>b.id==='lyj')+1,0,metadata);
await writeFile(new URL('books/qsj.json',root),JSON.stringify(chapters));
await writeFile(new URL('index.json',root),JSON.stringify(index));
await writeFile(new URL('qishi-sources.json',root),JSON.stringify({book:'qsj',canonicalNumber:'T0024',source:'维基文库贡献者',retrievedOn:'2026-12-05',extraction:metadata.src,volumes},null,2)+'\n');
console.log(JSON.stringify({book:metadata.name,volumes:chapters.length,paragraphs:chapters.reduce((sum,c)=>sum+c.p.length,0),charactersWithPunctuation:metadata.chars,sourceTextPreserved:true}));
