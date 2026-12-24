import {fileURLToPath} from 'node:url';
import {registerAudio} from './project.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const args = process.argv.slice(2);
const sceneArg = args.find((value) => value.startsWith('--scene='));
try {
  if (!sceneArg || args.length !== 1) throw new Error('Usage: npm run register-audio -- --scene=<stable-scene-id>. Generate/supply the new TTS file first; this command does not synthesize audio.');
  const entry = registerAudio(root, sceneArg.slice('--scene='.length));
  console.log(`Registered supplied audio for ${sceneArg.slice('--scene='.length)}: ${entry.durationSec.toFixed(3)}s. Text and media SHA256 are now bound. Run npm run render, or render:preview for a preview; each prepares the updated timing.`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
