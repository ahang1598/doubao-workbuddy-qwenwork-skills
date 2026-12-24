import fs from 'node:fs';
import path from 'node:path';
import {randomUUID} from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {performance} from 'node:perf_hooks';
import {prepareProject} from './project.mjs';
import {markEvent} from './mark.mjs';
import {buildNativeRenderJob} from './render-options.mjs';
import {readRenderProfile, probeRenderOutput} from './render-quality.mjs';
import {masterAudio} from './master-audio.mjs';
import {readDeliveryRequirements, assertDeliveryRequirementsUnchanged, checkDeliveryPlan, checkDeliveryOutput, selectedAudioExpected} from './delivery-requirements.mjs';

// Advanced options remain available; delivery dimensions and quality cannot
// silently become a low-resolution preview.
export function runNativeRender(root, argv, {run = spawnSync, probe = probeRenderOutput, master = masterAudio, log = console.log} = {}) {
  root = path.resolve(root);
  const started = performance.now();
  const runId = randomUUID();
  const directory = path.join(root, 'diagnostics');
  let stagingDirectory;
  const record = {
    schemaVersion: 1, runId, startedAt: new Date().toISOString(), status: 'running',
    stage: 'prepare', timings: {}, forwardedArgumentsCount: argv.length,
    helpRequested: argv.includes('--help') || argv.includes('-h'),
    includesModelAuthoringOrTts: false, artifactQualityVerified: false,
    deliveryReady: false, visualOnly: argv.includes('--visual-only'),
    artifactKind: argv.includes('--visual-only') ? 'intermediate' : 'unverified',
  };
  const save = () => {
    fs.mkdirSync(directory, {recursive: true});
    const content = JSON.stringify(record, null, 2) + '\n';
    fs.writeFileSync(path.join(directory, `render-${runId}.json`), content);
    fs.writeFileSync(path.join(directory, 'render-latest.json'), content);
  };
  const measure = (stage, operation) => {
    record.stage = stage;
    save();
    markEvent(root, `${stage}-start`, runId);
    const tick = performance.now();
    try {return operation();}
    finally {record.timings[`${stage}Ms`] = performance.now() - tick;}
  };
  const executable = (packageName, file) => {
    const require = createRequire(path.join(root, 'package.json'));
    return path.join(path.dirname(require.resolve(`${packageName}/package.json`)), file);
  };
  const invoke = (entry, args) => {
    const result = run(process.execPath, [entry, ...args], {cwd: root, stdio: 'inherit'});
    if (result.error) throw result.error;
    if (result.status !== 0) throw new Error(`${record.stage.toUpperCase()}_FAILED: ${result.signal ? `signal ${result.signal}` : `exit ${result.status}`}`);
  };
  try {
    const prepared = measure('prepare', () => prepareProject(root));
    record.plannedVideo = {...prepared.video, frames: prepared.durationInFrames, durationSec: prepared.durationSec};
    record.narrationFiles = new Set(prepared.scenes.map(s => s.audioFile).filter(Boolean)).size;
    record.stage = 'quality';
    const job = record.helpRequested ? null : buildNativeRenderJob(root, prepared, argv, readRenderProfile(root));
    let planChecks;
    if (job) {
      record.renderProfile = job.renderProfile;
      record.output = job.output;
      record.partial = job.partial;
      record.expectedOutput = job.expectedOutput;
      record.stage = 'delivery-plan';
      const requirements = readDeliveryRequirements(root, {visualOnly: job.visualOnly});
      planChecks = checkDeliveryPlan(prepared, requirements, {visualOnly: job.visualOnly});
      fs.mkdirSync(path.dirname(path.resolve(root, job.output)), {recursive: true});
      stagingDirectory = fs.mkdtempSync(path.join(path.dirname(path.resolve(root, job.output)), '.render-'));
    }
    measure('typecheck', () => invoke(executable('typescript', 'bin/tsc'), ['--noEmit']));
    const renderArgs = job ? [...job.args] : [
      'render', 'src/index.ts', 'CodeVideo', 'out/video.mp4', ...argv,
    ];
    if (job) renderArgs[3] = path.join(stagingDirectory, 'video.mp4');
    measure('render', () => invoke(executable('@remotion/cli', 'remotion-cli.js'), renderArgs));
    if (job) {
      record.audioMaster = selectedAudioExpected(prepared, job)
        ? measure('audio-master', () => master(root, renderArgs[3], prepared, run)) : null;
      record.actual = measure('verify', () => probe(root, renderArgs[3], job.expectedOutput));
      record.stage = 'delivery-output';
      assertDeliveryRequirementsUnchanged(root, planChecks.requirements, {visualOnly: job.visualOnly});
      record.deliveryChecks = checkDeliveryOutput(prepared, job, planChecks, record.actual, record.audioMaster);
      fs.renameSync(renderArgs[3], path.resolve(root, job.output));
      record.metadataVerified = true;
      record.nativeDimensionsVerified = true;
      record.validationMethod = 'ffprobe -count_frames';
      record.deliveryReady = record.deliveryChecks.deliveryReady;
      record.artifactKind = record.deliveryChecks.artifactKind;
    }
    record.status = record.helpRequested ? 'help' : 'command-complete';
    record.stage = 'complete';
    markEvent(root, 'render-command-complete', runId);
  } catch (error) {
    record.status = 'failed';
    // Keep detailed diagnostics in the actual CLI stream, not shared source JSON.
    record.failure = {stage: record.stage, kind: error.code || error.name || 'Error'};
    try {markEvent(root, 'render-command-failed', runId);} catch { /* Preserve the original error. */ }
    throw error;
  } finally {
    if (stagingDirectory) fs.rmSync(stagingDirectory, {recursive: true, force: true});
    record.finishedAt = new Date().toISOString();
    record.timings.totalMs = performance.now() - started;
    try {save();} catch (error) {log(`Timing report could not be saved (${error.code || 'IO_ERROR'}).`);}
  }
  log(`Timing record: diagnostics/render-latest.json; render ${Math.round(record.timings.renderMs)}ms.`);
  return record;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {runNativeRender(fileURLToPath(new URL('../', import.meta.url)), process.argv.slice(2));}
  catch (error) {console.error(error.message); process.exitCode = 1;}
}
