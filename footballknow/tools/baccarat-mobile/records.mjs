import {STORAGE_KEY} from '../../public/baccarat-core.mjs';
import {restoreStudySession} from '../../public/baccarat-study.mjs';
import {ensureReplay} from '../../public/baccarat-replay.mjs';
import {CUMULATIVE_KEY,restoreCumulative} from '../../public/baccarat-cumulative.mjs';

const archiveKey = STORAGE_KEY + '.archive';
const format = 'fengyi-baccarat-backup';

function checkShoe(shoe) {
  if (!shoe || typeof shoe.id !== 'string' || !shoe.id || shoe.id.length > 200) throw Error('备份中的牌靴编号无效。');
  ensureReplay(restoreStudySession(JSON.stringify(shoe)));
}

function validate(backup) {
  if (backup?.format !== format || backup.version !== 1 || !Array.isArray(backup.archive) || backup.archive.length > 20)
    throw Error('请选择从百家乐导出的记录文件。');
  checkShoe(backup.current);
  backup.archive.forEach(checkShoe);
  restoreCumulative(JSON.stringify(backup.totals));
  return backup;
}

export function exportRecords(storage) {
  return validate({format, version:1, savedAt:new Date().toISOString(),
    current:JSON.parse(storage.getItem(STORAGE_KEY)),
    archive:JSON.parse(storage.getItem(archiveKey) || '[]'),
    totals:restoreCumulative(storage.getItem(CUMULATIVE_KEY))});
}

export function parseRecords(text) {
  return validate(JSON.parse(text));
}

export function importRecords(storage, backup) {
  validate(backup);
  const entries = [[archiveKey,backup.archive],[STORAGE_KEY,backup.current],[CUMULATIVE_KEY,backup.totals]];
  const previous = entries.map(([key]) => storage.getItem(key));
  let written = 0;
  try {
    for (const [key, value] of entries) {
      storage.setItem(key, JSON.stringify(value));
      written++;
    }
  } catch (error) {
    for (let i = written - 1; i >= 0; i--) {
      const key = entries[i][0];
      if (previous[i] === null) storage.removeItem(key);
      else storage.setItem(key, previous[i]);
    }
    throw error;
  }
}
