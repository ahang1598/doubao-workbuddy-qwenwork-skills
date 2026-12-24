import {fileURLToPath} from 'node:url';
import {prepareProject} from './project.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
try {
  const timeline = prepareProject(root);
  console.log(`Prepared ${timeline.scenes.length} scenes, ${timeline.durationInFrames} frames, ${timeline.durationSec.toFixed(3)}s. Audio mode: ${timeline.audioMode}.`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
