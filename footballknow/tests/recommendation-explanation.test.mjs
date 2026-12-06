import test from 'node:test';
import assert from 'node:assert/strict';
import {JSDOM} from 'jsdom';
const setup=new JSDOM('<main></main>');
globalThis.document=setup.window.document;
const {recommendationExplanation}=await import('../public/recommendation-explanation.mjs');

test('source remains visible and explanations have no fixed sentence or section limit',()=>{
 const candidate={domain:'football',receipt:{provider:'DraftKings'},reasons:['原始筛选条件'],summary:['原始判断'],explanation:{provider:'DraftKings',matchesRequiredProvider:false,form:'当时近况',sections:Array.from({length:7},(_,i)=>({title:`问题${i}`,text:`事实${i}。影响${i}。`})),originalDetails:[{title:'原文',text:'封存分析'}]}};
 const doc=new JSDOM(recommendationExplanation(candidate)).window.document;
 assert.match(doc.body.textContent,/非澳门盘的历史记录/);
 assert.equal(doc.querySelector('p').closest('details'),null);
 assert.equal(doc.querySelector('details').open,false);
 assert.ok(doc.body.textContent.includes('事实6。影响6。'));
 assert.ok(doc.body.textContent.includes('封存分析'));
 assert.ok(doc.body.textContent.includes('原始判断'));
});

test('untrusted explanation text never becomes markup',()=>{
 const candidate={domain:'football',explanation:{provider:'<img src=x onerror=alert(1)>',sections:[{title:'<script>',text:'<iframe src=x>'}],originalDetails:[]}};
 const doc=new JSDOM(recommendationExplanation(candidate)).window.document;
 assert.equal(doc.querySelectorAll('script,img,iframe').length,0);
 assert.ok(doc.body.textContent.includes('<iframe src=x>'));
});
