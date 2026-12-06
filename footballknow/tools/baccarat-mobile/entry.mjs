import {renderBaccarat} from '../../public/baccarat-page.mjs';
import {exportRecords,parseRecords,importRecords} from './records.mjs';

let dispose = renderBaccarat();
const byId = id => document.getElementById(id);
const status = byId('record-status');
const picker = byId('record-file');
byId('export-records').onclick = () => {
  try {
    const data = exportRecords(localStorage);
    const link = document.createElement('a');
    const url = URL.createObjectURL(new Blob([JSON.stringify(data)], {type:'application/json'}));
    link.href = url;
    link.download = '峰弈百家乐-' + data.savedAt.slice(0,10) + '.json';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    status.textContent = '已生成备份文件，可保存或传到新手机。';
  } catch {
    status.textContent = '未能读取完整记录。请先检查本机的牌靴和累计盈亏。';
  }
};
byId('import-records').onclick = () => picker.click();
picker.onchange = async () => {
  const file = picker.files[0];
  picker.value = '';
  if (!file) return;
  try {
    if (file.size > 20 * 1024 * 1024) throw Error();
    const backup = parseRecords(await file.text());
    if (!window.confirm('用这份备份替换本机的百家乐记录？当前牌靴、历史靴和累计盈亏都会改为备份中的记录。')) return;
    importRecords(localStorage, backup);
    dispose();
    dispose = renderBaccarat();
    status.textContent = '已恢复牌靴、模拟记录和累计盈亏。';
  } catch {
    status.textContent = '导入失败。请检查是否选择了完整的百家乐备份，以及设备是否还有存储空间。';
  }
};
const offline = byId('offline-status');
if (location.protocol === 'file:') {
  byId('offline-file').hidden = true;
  byId('install-help').hidden = true;
  offline.textContent = '正在使用本地离线文件。';
} else if ('serviceWorker' in navigator && window.isSecureContext) {
  offline.textContent = '正在准备离线使用…';
  navigator.serviceWorker.register('./sw.js', {scope:'./',updateViaCache:'none'}).then(registration => {
    const ownScope = new URL('./', location.href).href;
    const ready = () => {
      if (navigator.serviceWorker.controller?.scriptURL === new URL('sw.js', ownScope).href)
        offline.textContent = '已可离线使用。';
    };
    const installing = registration.installing;
    if (installing) installing.addEventListener('statechange', () => {
      if (installing.state === 'redundant' && !registration.active)
        offline.textContent = '离线保存未完成，请联网后重新打开。';
    });
    navigator.serviceWorker.addEventListener('controllerchange', ready);
    navigator.serviceWorker.ready.then(ready);
    ready();
  }).catch(() => { offline.textContent = '离线保存未完成，请联网后重新打开。'; });
} else {
  offline.textContent = '此浏览器可下载独立网页版离线使用。';
}
