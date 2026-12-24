import fs from 'node:fs';
import path from 'node:path';

const fail = (code, message) => {throw new Error(`${code}: ${message}`);};
const plain = value => value.normalize('NFC').replace(/\s+/gu, '');

// This contract records the requested result independently of the available
// media. A missing narration file must never turn an explanation into silence.
export function validateDeliveryRequirements(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)
      || Object.keys(value).some(key => !['schemaVersion', 'purpose', 'audio', 'captions', 'reason'].includes(key))
      || value.schemaVersion !== 1 || !['explanation', 'showcase'].includes(value.purpose)) {
    fail('INVALID_DELIVERY_REQUIREMENTS', 'Use schemaVersion:1 and purpose:explanation|showcase.');
  }
  const defaultAudio = value.purpose === 'explanation' ? 'narration' : 'music';
  const audio = Object.hasOwn(value, 'audio') ? value.audio : defaultAudio;
  const captions = Object.hasOwn(value, 'captions') ? value.captions : audio === 'narration';
  if (!['narration', 'music', 'silent'].includes(audio) || typeof captions !== 'boolean'
      || (value.reason !== undefined && (typeof value.reason !== 'string' || !value.reason.trim()))) {
    fail('INVALID_DELIVERY_REQUIREMENTS', 'audio, captions, and reason must have valid values.');
  }
  if ((audio !== defaultAudio || audio === 'silent' || (audio === 'narration' && !captions)) && !value.reason?.trim()) {
    fail('DELIVERY_EXCEPTION_REQUIRES_REASON', "Record the user's explicit sound or subtitle choice; missing assets are not a reason to change it.");
  }
  return {schemaVersion: 1, purpose: value.purpose, audio, captions,
    ...(value.reason === undefined ? {} : {reason: value.reason.trim()})};
}

export function readDeliveryRequirements(root, {visualOnly = false} = {}) {
  const file = path.join(root, 'delivery-requirements.json');
  if (!fs.existsSync(file)) {
    if (visualOnly) return null;
    fail('DELIVERY_REQUIREMENTS_MISSING', 'Create delivery-requirements.json from the requested purpose before rendering. Only --visual-only permits an internal unfinished render.');
  }
  let value;
  try {value = JSON.parse(fs.readFileSync(file, 'utf8'));}
  catch {fail('INVALID_DELIVERY_REQUIREMENTS', 'delivery-requirements.json must contain valid JSON.');}
  return validateDeliveryRequirements(value);
}

export function assertDeliveryRequirementsUnchanged(root, expected, options = {}) {
  const current = readDeliveryRequirements(root, options);
  if (JSON.stringify(current) !== JSON.stringify(expected)) {
    fail('DELIVERY_REQUIREMENTS_CHANGED', 'The requested sound or subtitles changed during rendering. Render again for the current contract.');
  }
}

export function checkDeliveryPlan(prepared, requirements, {visualOnly = false} = {}) {
  if (visualOnly) return {passed: false, requirements, visualOnly: true, captionEvents: 0,
    reason: 'Internal visual-only render; audio and subtitle delivery requirements have not been checked.'};
  requirements = validateDeliveryRequirements(requirements);
  if (prepared.audioMode !== requirements.audio) {
    fail('DELIVERY_AUDIO_MISMATCH', `The requested ${requirements.audio} audio does not match audioMode:${prepared.audioMode}. Prepare the required sound; do not change the requirement to match missing assets.`);
  }
  const narrated = prepared.scenes.filter(scene => scene.audioFile && scene.narration?.text?.trim());
  const hasMusic = Boolean(prepared.music?.file && prepared.music.volume > 0 && prepared.music.playbackFrames > 0);
  if (requirements.audio === 'narration' && !narrated.length) fail('NARRATION_REQUIRED', 'The current explanation needs registered, measured narration.');
  if (requirements.audio === 'music' && (!hasMusic || narrated.length)) fail('MUSIC_REQUIRED', 'The current showcase needs audible music and no unrequested narration.');
  if (requirements.audio === 'silent' && (prepared.music || prepared.scenes.some(scene => scene.audioFile))) {
    fail('SILENT_DELIVERY_HAS_AUDIO', 'Remove all audio for the explicitly requested silent result.');
  }
  let captionEvents = 0;
  for (const scene of prepared.scenes) {
    const events = scene.captionFrames ?? [];
    if (!requirements.captions && events.length) fail('UNEXPECTED_CAPTIONS', 'The plan still renders captions although the delivery contract disables them.');
    if (!requirements.captions) continue;
    // Narrated scenes must preserve their transcript. Music/silent scenes may
    // carry authored subtitle events; their task requirement stays independent.
    const expected = scene.narration?.text ?? scene.captions?.map(event => event.text).join('');
    if (!events.length && expected) fail('CAPTIONS_REQUIRED', `${scene.id}: current text needs complete subtitle events.`);
    if (events.length && typeof expected !== 'string') fail('CAPTION_TEXT_MISMATCH', `${scene.id}: subtitle events have no current source text.`);
    let previous = scene.leadFrames;
    for (const event of events) {
      if (typeof event.text !== 'string' || !plain(event.text)
          || !Number.isSafeInteger(event.startFrame) || !Number.isSafeInteger(event.endFrame)
          || event.startFrame < previous || event.endFrame <= event.startFrame
          || event.endFrame > scene.leadFrames + scene.contentFrames) {
        fail('INVALID_DELIVERY_CAPTIONS', `${scene.id}: captions must occupy valid frames inside the scene content.`);
      }
      previous = event.endFrame;
    }
    if (events.length && plain(events.map(event => event.text).join('')) !== plain(expected)) {
      fail('CAPTION_TEXT_MISMATCH', `${scene.id}: subtitle events must preserve the full current source text.`);
    }
    captionEvents += events.length;
  }
  if (requirements.captions && !captionEvents) fail('CAPTIONS_REQUIRED', 'The requested video has no subtitle events.');
  return {passed: true, requirements, visualOnly: false, captionEvents, narrationFiles: narrated.length};
}

export function selectedAudioExpected(prepared, job) {
  const from = job.from ?? 0, end = (job.to ?? prepared.durationInFrames - 1) + 1;
  const overlaps = (start, duration) => start < end && start + duration > from;
  return Boolean((prepared.music?.volume > 0 && overlaps(0, prepared.music.playbackFrames))
    || prepared.scenes.some(scene => scene.audioFile && overlaps(scene.startFrame + scene.leadFrames, scene.contentFrames)));
}

export function checkDeliveryOutput(prepared, job, planChecks, actual, audioMaster) {
  if (job.visualOnly) return {...planChecks, passed: false, audioStreams: actual.audioStreams,
    artifactKind: 'intermediate', deliveryReady: false};
  if (!planChecks.passed) fail('DELIVERY_PLAN_NOT_CHECKED', 'Validate the current sound and subtitle plan before rendering.');
  if (!Number.isSafeInteger(actual.audioStreams) || actual.audioStreams < 0) fail('AUDIO_STREAM_CHECK_MISSING', 'Inspect audio streams in the encoded output.');
  const expectedAudio = selectedAudioExpected(prepared, job);
  if (expectedAudio && actual.audioStreams !== 1) fail('ENCODED_AUDIO_MISSING', 'The encoded result must contain exactly one mixed audio stream.');
  if (!expectedAudio && actual.audioStreams !== 0) fail('UNEXPECTED_ENCODED_AUDIO', 'The selected output contains unplanned audio.');
  if (expectedAudio && audioMaster?.verified !== true) fail('AUDIO_MASTER_REQUIRED', 'Run and verify loudness mastering on the encoded audio.');
  const deliveryReady = !job.partial && job.renderProfile.mode !== 'preview';
  return {...planChecks, audioStreams: actual.audioStreams, audioMastered: expectedAudio,
    // Events prove text/timing inclusion in the renderer, not OCR or listening.
    captionPixelsVerified: false, artifactKind: deliveryReady ? 'delivery' : 'preview', deliveryReady};
}
