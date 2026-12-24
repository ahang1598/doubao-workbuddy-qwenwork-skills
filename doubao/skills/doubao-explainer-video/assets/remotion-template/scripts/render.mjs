import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {performance} from 'node:perf_hooks';
import {prepareProject} from './project.mjs';
import {assertSeparateOutput, buildRenderJob, parseRenderOptions} from './render-options.mjs';
import {readRenderProfile, probeRenderOutput} from './render-quality.mjs';
import {masterAudio} from './master-audio.mjs';
import {readDeliveryRequirements, assertDeliveryRequirementsUnchanged, checkDeliveryPlan, checkDeliveryOutput, selectedAudioExpected} from './delivery-requirements.mjs';

const help = `Video render profiles (the original npm run render remains available):
  npm run render:preview
  npm run render:preview -- --scene=scene-id
  npm run render:preview -- --scene=scene-id --context-frames=12
  npm run render:preview -- --frames=0-179
  npm run render:profile
Options: --output=out/name.mp4, --concurrency=2, --dry-run, --visual-only, --help
Preview keeps composition/FPS/audio, with smaller output and faster encoding.
--visual-only is an unfinished internal check; it cannot replace a final output.
--frames is an inclusive range in the full prepared timeline, not scene-local.
--dry-run prepares and prints the job only; it does not typecheck or render.`;

function localExecutable(root, packageName, relative) {
  const require = createRequire(path.join(root, 'package.json'));
  const directory = path.dirname(require.resolve(`${packageName}/package.json`));
  const executable = path.join(directory, relative);
  if (!fs.existsSync(executable)) throw new Error(`MISSING_DEPENDENCY: ${packageName}; install this project's locked dependencies first.`);
  return executable;
}

// One prepare and one typecheck per invocation. Intentionally no stat-only
// audio cache or skip-validation switch: stale narration remains an error.
export function runProfile(root, argv, {run = spawnSync, probe = probeRenderOutput, master = masterAudio, log = console.log} = {}) {
  root = path.resolve(root);
  const started = performance.now();
  const startedAt = new Date().toISOString();
  const timings = {};
  let job = null, stage = 'options', stagingDirectory;
  try {
    const options = parseRenderOptions(argv);
    if (options.help) {log(help); return null;}
    stage = 'prepare';
    let tick = performance.now();
    let prepared;
    try {prepared = prepareProject(root);}
    finally {timings.prepareMs = performance.now() - tick;}
    // Resolve relative destinations against the project, even when imported.
    stage = 'selection';
    const selectedProfile = options.profile === 'preview' ? {mode: 'preview'} : readRenderProfile(root);
    const plannedJob = buildRenderJob(prepared, {...options, renderProfile: selectedProfile, output: options.output ? path.resolve(root, options.output) : undefined});
    assertSeparateOutput(root, plannedJob.profile, plannedJob.partial, plannedJob.output, plannedJob.visualOnly);
    job = plannedJob;
    stage = 'delivery-plan';
    const requirements = readDeliveryRequirements(root, {visualOnly: job.visualOnly});
    const planChecks = checkDeliveryPlan(prepared, requirements, {visualOnly: job.visualOnly});
    if (options.dryRun) {log(JSON.stringify({...job, typechecked: false, rendered: false}, null, 2)); return job;}
    fs.mkdirSync(path.dirname(path.resolve(root, job.output)), {recursive: true});
    const runCommand = (entry, args) => {
      const result = run(process.execPath, [entry, ...args], {cwd: root, stdio: 'inherit'});
      if (result.error) throw result.error;
      if (result.status !== 0) throw new Error(`${stage.toUpperCase()}_FAILED: ${result.signal ? `signal ${result.signal}` : `exit ${result.status}`}`);
    };
    stage = 'typecheck'; tick = performance.now();
    try {runCommand(localExecutable(root, 'typescript', 'bin/tsc'), ['--noEmit']);}
    finally {timings.typecheckMs = performance.now() - tick;}
    stage = 'render'; tick = performance.now();
    log(`${job.profile}${job.partial ? ' (partial)' : ''}: frames ${job.from}-${job.to}, ${job.expectedOutput.width}x${job.expectedOutput.height} @ ${job.expectedOutput.fps}fps -> ${job.output}`);
    const target = path.resolve(root, job.output);
    stagingDirectory = fs.mkdtempSync(path.join(path.dirname(target), '.render-'));
    const stagingTarget = path.join(stagingDirectory, 'video.mp4');
    const renderArgs = [...job.args]; renderArgs[3] = stagingTarget;
    try {runCommand(localExecutable(root, '@remotion/cli', 'remotion-cli.js'), renderArgs);}
    finally {timings.renderMs = performance.now() - tick;}
    if (!fs.existsSync(stagingTarget) || !fs.statSync(stagingTarget).isFile() || fs.statSync(stagingTarget).size === 0) throw new Error('RENDER_OUTPUT_MISSING: renderer returned without a nonempty video file.');
    stage = 'audio-master';
    const audioMaster = selectedAudioExpected(prepared, job) ? master(root, stagingTarget, prepared, run) : null;
    stage = 'verify';
    const actual = probe(root, stagingTarget, {...job.expectedOutput, frames: job.frames});
    stage = 'delivery-output';
    assertDeliveryRequirementsUnchanged(root, requirements, {visualOnly: job.visualOnly});
    const deliveryChecks = checkDeliveryOutput(prepared, job, planChecks, actual, audioMaster);
    fs.renameSync(stagingTarget, target);
    timings.totalMs = performance.now() - started;
    const report = {status: 'complete', startedAt, job, timings, includesModelAuthoringOrTts: false,
      actual, audioMaster, metadataVerified: true, renderProfile: job.renderProfile,
      deliveryReady: deliveryChecks.deliveryReady, deliveryChecks, visualOnly: job.visualOnly,
      artifactKind: deliveryChecks.artifactKind, artifactQualityVerified: false,
      nativeDimensionsVerified: true, validationMethod: 'ffprobe -count_frames'};
    fs.writeFileSync(`${target}.timings.json`, JSON.stringify(report, null, 2) + '\n');
    fs.mkdirSync(path.join(root, 'out'), {recursive: true});
    fs.writeFileSync(path.join(root, 'out/render-latest.timings.json'), JSON.stringify(report, null, 2) + '\n');
    log(`Timings: prepare ${Math.round(timings.prepareMs)}ms, typecheck ${Math.round(timings.typecheckMs)}ms, render ${Math.round(timings.renderMs)}ms. Full render-stage timing includes bundling/browser/encoding.`);
    return report;
  } catch (error) {
    timings.totalMs = performance.now() - started;
    const failure = JSON.stringify({status: 'failed', startedAt, stage, error: error.message, job, timings, includesModelAuthoringOrTts: false}, null, 2) + '\n';
    try {
      fs.mkdirSync(path.join(root, 'out'), {recursive: true});
      fs.writeFileSync(path.join(root, 'out/render-latest.timings.json'), failure);
      if (job) {
        const reportFile = `${path.resolve(root, job.output)}.timings.json`;
        fs.mkdirSync(path.dirname(reportFile), {recursive: true});
        fs.writeFileSync(reportFile, failure);
      }
    } catch { /* Preserve the original failure if reporting is not writable. */ }
    throw error;
  } finally {
    if (stagingDirectory) fs.rmSync(stagingDirectory, {recursive: true, force: true});
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {runProfile(fileURLToPath(new URL('../', import.meta.url)), process.argv.slice(2));}
  catch (error) {console.error(error.message); process.exitCode = 1;}
}
