import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

export function masterAudio(root, file, prepared, run = spawnSync) {
  if (!prepared.scenes.some(scene => scene.audioFile) && !prepared.music) return null;
  const local = path.join(root, 'scripts/audio_master.py');
  const bundled = path.resolve(root, '../../scripts/audio_master.py');
  const script = fs.existsSync(local) ? local : bundled;
  if (!fs.existsSync(script)) throw new Error('MISSING_AUDIO_MASTER: initialize the complete selected template.');
  const result = run(process.env.PYTHON_PATH || 'python3', [script, file], {cwd: root, encoding: 'utf8'});
  if (result.error || result.status !== 0) throw new Error('AUDIO_MASTER_FAILED: the encoded audio did not pass mastering.');
  return JSON.parse(result.stdout);
}
