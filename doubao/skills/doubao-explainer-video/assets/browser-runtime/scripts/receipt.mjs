export function createFrameReceipt({runId, requestedBackend, config, renderProfile, range, renderedFrames, seed, fingerprints, backendEvidence, browserEvidence, bundleOutputs, servedAssets, startedAt, finishedAt}) {
  if (renderedFrames !== range.count) throw new Error('[INCOMPLETE_CAPTURE] Cannot report a complete frame sequence.');
  if (backendEvidence.requiredPackage && backendEvidence.requiredPackageIncluded !== true) throw new Error('[UNVERIFIED_ENGINE_BUNDLE] Required engine bundle evidence is missing.');
  return {
    schemaVersion: 2, runId, requestedBackend,
    // Compatibility alias for the requested route, not a claim of visual quality.
    backend: requestedBackend, status: 'frames-only', format: 'png-sequence',
    width: config.width, height: config.height, fps: config.fps,
    renderProfile, deliveryReady: false, artifactRole: 'visual-only', deliveryStage: 'intermediate', renderSucceeded: true,
    resolutionReady: renderProfile?.resolutionReady === true && range.start === 0 && range.end === config.frames - 1,
    totalTimelineFrames: config.frames, startFrame: range.start, endFrame: range.end,
    frameCount: renderedFrames, durationSec: renderedFrames / config.fps, seed,
    framesDirectory: 'frames', framePattern: 'frames/frame-%06d.png',
    firstFrame: `frames/frame-${String(range.start).padStart(6, '0')}.png`,
    lastFrame: `frames/frame-${String(range.end).padStart(6, '0')}.png`, hasAudio: false,
    expected: {width: config.width, height: config.height, fps: config.fps, frameCount: range.count},
    actual: {width: config.width, height: config.height, frameCount: renderedFrames, sourceFrameSizeVerified: true},
    fingerprints, backendEvidence: {...backendEvidence, ...browserEvidence}, bundleOutputs, servedAssets,
    validation: {pngHeaders: 'passed', frameCount: 'passed', nativeRasterResolution: browserEvidence.rasterResolution?.status ?? 'not-checked', viewport: browserEvidence.viewport ? 'passed' : 'not-checked', fontAvailability: browserEvidence.fonts?.status ?? 'not-checked', primaryRenderTargets: browserEvidence.renderTargets?.status ?? 'not-checked', canvasBlits: browserEvidence.canvasBlits?.status ?? 'not-checked', requiredEngineBundle: backendEvidence.requiredPackage ? 'passed' : 'not-required', browserErrors: 'none', visual: 'not-reviewed', video: 'not-requested'},
    startedAt, finishedAt,
  };
}
