import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {JSDOM} from 'jsdom';

test('closed chat keeps and clears this device’s archive without a paid request', async()=>{
  const dom=new JSDOM(await readFile(new URL('../public/index.html',import.meta.url),'utf8'),{url:'http://localhost/#/ask'});
  const w=dom.window;
  Object.assign(globalThis,{window:w,document:w.document,location:w.location,localStorage:w.localStorage});
  globalThis.fetch=()=>assert.fail('archive must not request an external reply');
  w.localStorage.setItem('fengyi.qa.v1',JSON.stringify([{role:'user',content:'先前的问题 <img src=x>'}]));
  const {renderInteractiveQA}=await import('../public/interactive-qa.mjs');
  const dispose=renderInteractiveQA();
  assert.match(w.document.querySelector('#qa-messages').textContent,/先前的问题/);
  assert.equal(w.document.querySelector('#qa-messages img, #qa-form, a[href="#\/ask"]'),null);
  w.document.querySelector('#qa-clear').click();
  assert.equal(w.localStorage.getItem('fengyi.qa.v1'),null);
  dispose();
});
