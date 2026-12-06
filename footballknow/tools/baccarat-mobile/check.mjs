import {strict as assert} from 'node:assert';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {readFile,stat,mkdtemp,unlink,rmdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {existsSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright-core';

const publicRoot = new URL('../../public/',import.meta.url);
const assets = new Set(['index.html','game.js','baccarat-offline.html','sw.js','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png']);
let server;
let address = process.argv[2];
if (!address) {
  server = createServer(async (req,res) => {
    try {
      const match = /^\/baccarat\/([^/?]*)$/.exec(req.url.split('?')[0]);
      const name = match && (match[1] || 'index.html');
      if (!assets.has(name)) { res.writeHead(404); res.end(); return; }
      const mime = name.endsWith('.js') ? 'application/javascript' : name.endsWith('.png') ? 'image/png' :
        name.endsWith('.webmanifest') ? 'application/manifest+json' : 'text/html; charset=utf-8';
      res.writeHead(200,{'Content-Type':mime,'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'"});
      res.end(await readFile(new URL('baccarat/'+name,publicRoot)));
    } catch { res.writeHead(500); res.end(); }
  });
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  address = 'http://127.0.0.1:'+server.address().port+'/baccarat/';
}
const executable = [process.env.BACCARAT_BROWSER,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome'].find(p=>p&&existsSync(p));
const browser = await chromium.launch({executablePath:executable,headless:true});
const mobileOptions = {viewport:{width:390,height:844},isMobile:true,hasTouch:true,acceptDownloads:true};
const errors = [];
const current = page => page.evaluate(() => JSON.parse(localStorage.getItem('fengyi.baccarat.simulation.v1')));
const totals = page => page.evaluate(() => JSON.parse(localStorage.getItem('fengyi.baccarat.simulation.v1.totals')));
try {
  const ctx = await browser.newContext(mobileOptions);
  const page = await ctx.newPage();
  page.on('pageerror',e=>errors.push(e.message));
  const fetched = [];
  page.on('request',request=>fetched.push(request.url()));
  await page.goto(address);
  await page.locator('[data-replay-skip]').waitFor();
  assert.equal(await page.locator('h1').innerText(),'百家乐');
  assert.equal(await page.locator('.bac-road-cell').count(),0);
  for(const width of [320,360,390,430]) {
    await page.setViewportSize({width,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),'overflow at '+width);
  }
  await page.setViewportSize(mobileOptions.viewport);
  await page.waitForFunction(()=>document.getElementById('offline-status').textContent==='已可离线使用。',{},{timeout:35000});
  assert(fetched.every(url => new URL(url).pathname.startsWith('/baccarat/')),'fetched another section');
  const original = await current(page);
  assert.equal(new Set(original.deck).size,416);
  await page.locator('.bac-replay-options summary').first().click();
  await page.locator('#bac-start-select').selectOption('26');
  assert.equal((await current(page)).replay.active.cursor,26);
  assert.equal(await page.locator('.bac-current-roads .bac-lower').count(),3);
  assert.equal(await page.locator('.bac-current-roads .bac-big-road').count(),1);
  await page.locator('.bac-bet-options > summary').click();
  await page.locator('#bac-amount').fill('37.50');
  await page.locator('#bac-replay-bet-form button:not([type=button])').click();
  await page.locator('[data-replay-reveal]').click();
  let shoe = await current(page);
  assert.deepEqual(shoe.deck,original.deck);
  assert.equal(shoe.replay.active.cursor,27);
  assert.equal(shoe.replay.active.rounds[0].bets[0].stake,3750);
  await ctx.setOffline(true);
  await page.reload({waitUntil:'domcontentloaded'});
  await page.locator('[data-replay-skip]').click();
  assert.equal((await current(page)).replay.active.cursor,28);
  assert.deepEqual((await current(page)).deck,original.deck);
  await page.locator('[data-bac=new]').click();
  assert.equal((await current(page)).replay.active.cursor,0);
  assert.notEqual((await current(page)).id,original.id);
  const expectedCurrent = await current(page),expectedTotals=await totals(page);
  assert(expectedTotals.shoes.some(s=>s.id===original.id&&s.runs.some(r=>r.stake===3750)));
  await page.locator('.mobile-tools summary').click();
  const downloaded=page.waitForEvent('download');
  await page.locator('#export-records').click();
  const backup=await downloaded, backupFile=await backup.path();
  const data=JSON.parse(await readFile(backupFile,'utf8'));
  assert.deepEqual(data.totals,expectedTotals);
  assert(data.archive.some(s=>s.id===original.id&&s.replay.active.cursor===28));
  const htmlDownload=page.waitForEvent('download');
  await page.locator('#offline-file').click();
  const copyDir=await mkdtemp(join(tmpdir(),'fengyi-offline-'));
  const htmlFile=join(copyDir,'baccarat.html');
  await (await htmlDownload).saveAs(htmlFile);
  assert((await stat(htmlFile)).size>40000);
  const other = await browser.newContext(mobileOptions);
  const dest = await other.newPage();
  dest.on('pageerror',e=>errors.push(e.message));
  await dest.goto(address);
  await dest.locator('.mobile-tools summary').click();
  await dest.locator('#record-file').setInputFiles({name:'broken.json',mimeType:'application/json',buffer:Buffer.from('{}')});
  await dest.getByText(/^导入失败/).waitFor();
  const priorId=(await current(dest)).id;
  dest.once('dialog',dialog=>dialog.dismiss());
  await dest.locator('#record-file').setInputFiles({name:'records.json',mimeType:'application/json',buffer:await readFile(backupFile)});
  await dest.waitForTimeout(150);
  assert.equal((await current(dest)).id,priorId);
  dest.once('dialog',dialog=>dialog.accept());
  await dest.locator('#record-file').setInputFiles({name:'records.json',mimeType:'application/json',buffer:await readFile(backupFile)});
  await dest.getByText('已恢复牌靴、模拟记录和累计盈亏。').waitFor();
  assert.equal((await current(dest)).id,expectedCurrent.id);
  assert.deepEqual(await totals(dest),expectedTotals);
  const local = await other.newPage();
  await other.setOffline(true);
  await local.goto(pathToFileURL(htmlFile).href);
  await local.locator('[data-replay-skip]').click();
  assert.equal((await current(local)).replay.active.cursor,1);
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({address,engine:browser.version(),widths:[320,360,390,430],blankStart:true,fixedDeck:416,
    startAt:26,betCents:3750,offlineContinuation:28,separateRoads:4,recordsTransfer:true,offlineDownloadBytes:(await stat(htmlFile)).size}));
  await unlink(htmlFile); await rmdir(copyDir);
} finally {
  await browser.close();
  server?.close();
}
