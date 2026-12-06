import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {Resvg} from '@resvg/resvg-js';

const source = new URL('./', import.meta.url);
const out = new URL('../../public/baccarat/', source);
const read = async file => (await readFile(new URL(file, source), 'utf8')).replace(/\r\n/g,'\n');
await mkdir(out, {recursive:true});
const result = await build({entryPoints:[fileURLToPath(new URL('entry.mjs',source))], bundle:true,
  format:'iife', platform:'browser', target:['safari15.4','chrome98'], charset:'utf8', minify:true, write:false});
const css = (await read('mobile.css')) + '\n' + (await read('../../public/baccarat.css'));
const javascript = result.outputFiles[0].text;
const template = (await read('shell.html')).replace('/* INLINE_STYLES */', () => css);
const token = '<script>/* INLINE_GAME */</script>';
const html = template.replace(token, '<script src="./game.js"></script>');
const portable = template.replace(/^\s*<link rel="(?:manifest|apple-touch-icon|icon)"[^>]*>/gm,'')
  .replace(token, () => '<script>'+javascript.replace(/<\/script/gi, '<\\/script')+'</script>');
await writeFile(new URL('index.html',out),html);
await writeFile(new URL('game.js',out),javascript);
await writeFile(new URL('baccarat-offline.html',out),portable);
const svg = await read('icon.svg');
const hash = createHash('sha256').update(html).update(javascript).update(portable).update(await read('../../public/baccarat/manifest.webmanifest'));
for (const size of [180,192,512]) {
  const png = new Resvg(svg,{fitTo:{mode:'width',value:size}}).render().asPng();
  await writeFile(new URL('icon-'+size+'.png',out),png);
  hash.update(png);
}
const worker = await read('sw-template.js');
const version = hash.update(worker).digest('hex').slice(0,16);
await writeFile(new URL('sw.js',out),worker.replace('__ASSET_HASH__',version));
console.log('Baccarat mobile built, portable file '+Buffer.byteLength(portable)+' bytes, '+version);
