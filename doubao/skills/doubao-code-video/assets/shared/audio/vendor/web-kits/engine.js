// MIT © 2026 Raphael Salaja; see LICENSE. Generated from pinned upstream TypeScript; interfaces in types.ts, source revision in ../versions.json.
             
                   
               
                   
                  
              
                   
         
             
           
                
             
               
               
                  
                
                
                 

                                           

function withMix(
  ctx                  ,
  mix        ,
  // biome-ignore lint/suspicious/noConfusingVoidType: callers may omit return
  create                                                          ,
)             {
  const input = ctx.createGain();
  const output = ctx.createGain();

  const dry = ctx.createGain();
  dry.gain.value = 1 - mix;
  input.connect(dry);
  dry.connect(output);

  const wet = ctx.createGain();
  wet.gain.value = mix;
  input.connect(wet);

  const wetOut = ctx.createGain();
  wetOut.connect(output);

  const result = create(wet, wetOut);

  return { input, output, dispose: result?.dispose };
}

export function createReverb(
  ctx                  ,
  opts              ,
)             {
  const decay = opts.decay ?? 0.5;
  const mix = opts.mix ?? 0.3;
  const preDelay = opts.preDelay ?? 0;
  const damping = opts.damping ?? 0;
  const roomSize = opts.roomSize ?? 1;

  return withMix(ctx, mix, (wet, wetOut) => {
    const sampleRate = ctx.sampleRate;
    const effectiveDecay = decay * roomSize;
    const length = Math.ceil(sampleRate * effectiveDecay);
    const buffer = ctx.createBuffer(2, length, sampleRate);

    for (let ch = 0; ch < 2; ch++) {
      const data = buffer.getChannelData(ch);
      for (let i = 0; i < length; i++) {
        data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (length * 0.28));
      }
    }

    if (damping > 0) {
      for (let ch = 0; ch < 2; ch++) {
        const data = buffer.getChannelData(ch);
        const coeff = Math.min(damping, 0.99);
        let prev = 0;
        for (let i = 0; i < length; i++) {
          prev = data[i] * (1 - coeff) + prev * coeff;
          data[i] = prev;
        }
      }
    }

    const convolver = ctx.createConvolver();
    convolver.buffer = buffer;

    if (preDelay > 0) {
      const preDelayNode = ctx.createDelay(Math.max(preDelay + 0.01, 1));
      preDelayNode.delayTime.value = preDelay;
      wet.connect(preDelayNode);
      preDelayNode.connect(convolver);
    } else {
      wet.connect(convolver);
    }
    convolver.connect(wetOut);
  });
}

const irCache = new Map                     ();

export function createConvolver(
  ctx                  ,
  opts                 ,
)             {
  const mix = opts.mix ?? 0.5;

  return withMix(ctx, mix, (wet, wetOut) => {
    const convolver = ctx.createConvolver();

    if (opts.buffer) {
      convolver.buffer = opts.buffer;
    } else if (opts.url) {
      const cached = irCache.get(opts.url);
      if (cached) {
        convolver.buffer = cached;
      } else {
        const url = opts.url;
        fetch(url)
          .then((res) => res.arrayBuffer())
          .then((data) => ctx.decodeAudioData(data))
          .then((decoded) => {
            irCache.set(url, decoded);
            convolver.buffer = decoded;
          });
      }
    }

    wet.connect(convolver);
    convolver.connect(wetOut);
  });
}

export function createDelay(
  ctx                  ,
  opts             ,
)             {
  const time = opts.time ?? 0.25;
  const feedback = opts.feedback ?? 0.3;
  const mix = opts.mix ?? 0.3;

  return withMix(ctx, mix, (wet, wetOut) => {
    const delay = ctx.createDelay(Math.max(time + 0.01, 1));
    delay.delayTime.value = time;

    const fb = ctx.createGain();
    fb.gain.value = feedback;

    wet.connect(delay);
    delay.connect(fb);

    if (opts.feedbackFilter) {
      const filter = ctx.createBiquadFilter();
      filter.type = opts.feedbackFilter.type;
      filter.frequency.value = opts.feedbackFilter.frequency;
      filter.Q.value = opts.feedbackFilter.Q ?? 1;
      fb.connect(filter);
      filter.connect(delay);
    } else {
      fb.connect(delay);
    }

    delay.connect(wetOut);
  });
}

export function createDistortion(
  ctx                  ,
  opts                  ,
)             {
  const amount = opts.amount ?? 50;
  const mix = opts.mix ?? 0.5;

  return withMix(ctx, mix, (wet, wetOut) => {
    const shaper = ctx.createWaveShaper();

    const samples = 44100;
    const curve = new Float32Array(samples);
    const k = amount;
    for (let i = 0; i < samples; i++) {
      const x = (i * 2) / samples - 1;
      curve[i] = Math.tanh(k * x);
    }
    shaper.curve = curve;
    shaper.oversample = "4x";

    wet.connect(shaper);
    shaper.connect(wetOut);
  });
}

export function createChorus(
  ctx                  ,
  opts              ,
)             {
  const rate = opts.rate ?? 1.5;
  const depth = opts.depth ?? 0.003;
  const mix = opts.mix ?? 0.3;

  return withMix(ctx, mix, (wet, wetOut) => {
    const delayL = ctx.createDelay();
    delayL.delayTime.value = 0.012;

    const delayR = ctx.createDelay();
    delayR.delayTime.value = 0.016;

    const lfoL = ctx.createOscillator();
    lfoL.type = "sine";
    lfoL.frequency.value = rate;

    const lfoR = ctx.createOscillator();
    lfoR.type = "sine";
    lfoR.frequency.value = rate * 1.1;

    const lfoGainL = ctx.createGain();
    lfoGainL.gain.value = depth;

    const lfoGainR = ctx.createGain();
    lfoGainR.gain.value = depth;

    lfoL.connect(lfoGainL);
    lfoGainL.connect(delayL.delayTime);
    lfoL.start();

    lfoR.connect(lfoGainR);
    lfoGainR.connect(delayR.delayTime);
    lfoR.start();

    wet.connect(delayL);
    wet.connect(delayR);
    delayL.connect(wetOut);
    delayR.connect(wetOut);

    return {
      dispose() {
        try {
          lfoL.stop();
        } catch (_) {}
        try {
          lfoR.stop();
        } catch (_) {}
      },
    };
  });
}

export function createFlanger(
  ctx                  ,
  opts               ,
)             {
  const rate = opts.rate ?? 0.5;
  const depth = opts.depth ?? 0.002;
  const feedback = opts.feedback ?? 0.5;
  const mix = opts.mix ?? 0.5;

  return withMix(ctx, mix, (wet, wetOut) => {
    const delay = ctx.createDelay();
    delay.delayTime.value = 0.005;

    const lfo = ctx.createOscillator();
    lfo.type = "sine";
    lfo.frequency.value = rate;

    const lfoGain = ctx.createGain();
    lfoGain.gain.value = depth;

    lfo.connect(lfoGain);
    lfoGain.connect(delay.delayTime);
    lfo.start();

    const fb = ctx.createGain();
    fb.gain.value = feedback;
    delay.connect(fb);
    fb.connect(delay);

    wet.connect(delay);
    delay.connect(wetOut);

    return {
      dispose() {
        try {
          lfo.stop();
        } catch (_) {}
      },
    };
  });
}

export function createPhaser(
  ctx                  ,
  opts              ,
)             {
  const rate = opts.rate ?? 0.5;
  const depth = opts.depth ?? 1000;
  const stages = opts.stages ?? 4;
  const feedback = opts.feedback ?? 0.5;
  const mix = opts.mix ?? 0.5;

  return withMix(ctx, mix, (wet, wetOut) => {
    const filters                     = [];
    const baseFreqs = [200, 600, 1200, 2400, 4800, 8000];

    for (let i = 0; i < stages; i++) {
      const f = ctx.createBiquadFilter();
      f.type = "allpass";
      f.frequency.value = baseFreqs[i % baseFreqs.length];
      f.Q.value = 0.5;
      filters.push(f);
    }

    for (let i = 0; i < filters.length - 1; i++) {
      filters[i].connect(filters[i + 1]);
    }

    const lfo = ctx.createOscillator();
    lfo.type = "sine";
    lfo.frequency.value = rate;

    const lfoGain = ctx.createGain();
    lfoGain.gain.value = depth;

    lfo.connect(lfoGain);
    for (const f of filters) {
      lfoGain.connect(f.frequency);
    }
    lfo.start();

    const fb = ctx.createGain();
    fb.gain.value = feedback;
    filters[filters.length - 1].connect(fb);
    fb.connect(filters[0]);

    wet.connect(filters[0]);
    filters[filters.length - 1].connect(wetOut);

    return {
      dispose() {
        try {
          lfo.stop();
        } catch (_) {}
      },
    };
  });
}

export function createTremolo(
  ctx                  ,
  opts               ,
)             {
  const rate = opts.rate ?? 4;
  const depth = opts.depth ?? 0.5;

  const input = ctx.createGain();
  const output = ctx.createGain();

  const tremGain = ctx.createGain();
  tremGain.gain.value = 1 - depth / 2;
  input.connect(tremGain);
  tremGain.connect(output);

  const lfo = ctx.createOscillator();
  lfo.type = "sine";
  lfo.frequency.value = rate;

  const lfoGain = ctx.createGain();
  lfoGain.gain.value = depth / 2;
  lfo.connect(lfoGain);
  lfoGain.connect(tremGain.gain);
  lfo.start();

  return {
    input,
    output,
    dispose() {
      try {
        lfo.stop();
      } catch (_) {}
    },
  };
}

export function createVibrato(
  ctx                  ,
  opts               ,
)             {
  const rate = opts.rate ?? 5;
  const depth = opts.depth ?? 0.002;

  const input = ctx.createGain();
  const output = ctx.createGain();

  const delay = ctx.createDelay();
  delay.delayTime.value = depth;

  const lfo = ctx.createOscillator();
  lfo.type = "sine";
  lfo.frequency.value = rate;

  const lfoGain = ctx.createGain();
  lfoGain.gain.value = depth;
  lfo.connect(lfoGain);
  lfoGain.connect(delay.delayTime);
  lfo.start();

  input.connect(delay);
  delay.connect(output);

  return {
    input,
    output,
    dispose() {
      try {
        lfo.stop();
      } catch (_) {}
    },
  };
}

export function createBitcrusher(
  ctx                  ,
  opts                  ,
)             {
  const bits = opts.bits ?? 8;
  const mix = opts.mix ?? 1;
  const srReduction = opts.sampleRateReduction ?? 1;

  return withMix(ctx, mix, (wet, wetOut) => {
    const shaper = ctx.createWaveShaper();
    const steps = 2 ** bits;
    const samples = 65536;
    const curve = new Float32Array(samples);

    for (let i = 0; i < samples; i++) {
      const x = (i * 2) / samples - 1;
      if (srReduction > 1) {
        const blockIndex = Math.floor(i / srReduction) * srReduction;
        const blockX = (blockIndex * 2) / samples - 1;
        curve[i] = Math.round(blockX * steps) / steps;
      } else {
        curve[i] = Math.round(x * steps) / steps;
      }
    }
    shaper.curve = curve;

    wet.connect(shaper);
    shaper.connect(wetOut);
  });
}

export function createCompressor(
  ctx                  ,
  opts                  ,
)             {
  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = opts.threshold ?? -24;
  comp.knee.value = opts.knee ?? 30;
  comp.ratio.value = opts.ratio ?? 4;
  comp.attack.value = opts.attack ?? 0.003;
  comp.release.value = opts.release ?? 0.25;

  return { input: comp, output: comp };
}

export function createEQ(ctx                  , opts          )             {
  const input = ctx.createGain();
  const output = ctx.createGain();

  if (opts.bands.length === 0) {
    input.connect(output);
    return { input, output };
  }

  const filters = opts.bands.map((band) => {
    const f = ctx.createBiquadFilter();
    f.type = band.type;
    f.frequency.value = band.frequency;
    f.gain.value = band.gain;
    f.Q.value = band.Q ?? 1;
    return f;
  });

  input.connect(filters[0]);
  for (let i = 0; i < filters.length - 1; i++) {
    filters[i].connect(filters[i + 1]);
  }
  filters[filters.length - 1].connect(output);

  return { input, output };
}

export function createGainEffect(
  ctx                  ,
  opts            ,
)             {
  const gain = ctx.createGain();
  gain.gain.value = opts.value;
  return { input: gain, output: gain };
}

export function createPanEffect(
  ctx                  ,
  opts                 ,
)             {
  const panner = ctx.createStereoPanner();
  panner.pan.value = opts.value;
  return { input: panner, output: panner };
}

/**
 * Instantiates an {@link EffectNode} from an {@link Effect} descriptor.
 *
 * This is the main factory used by the engine to build effect chains.
 * It dispatches to the appropriate `create*` function based on `effect.type`.
 *
 * @param ctx - The audio context to create nodes in
 * @param effect - The effect descriptor
 * @returns A connectable effect node with `input`, `output`, and optional `dispose`
 */
export function createEffect(
  ctx                  ,
  effect        ,
)             {
  switch (effect.type) {
    case "reverb":
      return createReverb(ctx, effect);
    case "convolver":
      return createConvolver(ctx, effect);
    case "delay":
      return createDelay(ctx, effect);
    case "distortion":
      return createDistortion(ctx, effect);
    case "chorus":
      return createChorus(ctx, effect);
    case "flanger":
      return createFlanger(ctx, effect);
    case "phaser":
      return createPhaser(ctx, effect);
    case "tremolo":
      return createTremolo(ctx, effect);
    case "vibrato":
      return createVibrato(ctx, effect);
    case "bitcrusher":
      return createBitcrusher(ctx, effect);
    case "compressor":
      return createCompressor(ctx, effect);
    case "eq":
      return createEQ(ctx, effect);
    case "gain":
      return createGainEffect(ctx, effect);
    case "pan":
      return createPanEffect(ctx, effect);
  }
}

// MIT © 2026 Raphael Salaja; see LICENSE. Generated from pinned upstream TypeScript; interfaces in types.ts, source revision in ../versions.json.

             
               
                 
         
           
         
            
        
      
                  
              
                   
           
              
               
                  
               
              
                  
                 

const SILENCE = 0.0001;

function isMultiLayer(def                 )                         {
  return "layers" in def;
}

function normalize(def                 )                  {
  if (isMultiLayer(def)) return def;
  return { layers: [def], effects: [] };
}

function generateWhiteNoise(data              ) {
  for (let i = 0; i < data.length; i++) {
    data[i] = Math.random() * 2 - 1;
  }
}

function generatePinkNoise(data              ) {
  let b0 = 0;
  let b1 = 0;
  let b2 = 0;
  let b3 = 0;
  let b4 = 0;
  let b5 = 0;
  let b6 = 0;

  for (let i = 0; i < data.length; i++) {
    const white = Math.random() * 2 - 1;
    b0 = 0.99886 * b0 + white * 0.0555179;
    b1 = 0.99332 * b1 + white * 0.0750759;
    b2 = 0.969 * b2 + white * 0.153852;
    b3 = 0.8665 * b3 + white * 0.3104856;
    b4 = 0.55 * b4 + white * 0.5329522;
    b5 = -0.7616 * b5 - white * 0.016898;
    data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11;
    b6 = white * 0.115926;
  }
}

function generateBrownNoise(data              ) {
  let last = 0;
  for (let i = 0; i < data.length; i++) {
    const white = Math.random() * 2 - 1;
    last = (last + 0.02 * white) / 1.02;
    data[i] = last * 3.5;
  }
}

function createNoiseBuffer(
  ctx                  ,
  color                            ,
  duration        ,
)              {
  const length = ctx.sampleRate * duration;
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
  const data = buffer.getChannelData(0);

  switch (color) {
    case "pink":
      generatePinkNoise(data);
      break;
    case "brown":
      generateBrownNoise(data);
      break;
    default:
      generateWhiteNoise(data);
      break;
  }

  return buffer;
}

const sampleCache = new Map                     ();

async function loadSample(
  ctx                  ,
  url        ,
)                       {
  const cached = sampleCache.get(url);
  if (cached) return cached;

  const response = await fetch(url);
  const data = await response.arrayBuffer();
  const decoded = await ctx.decodeAudioData(data);
  sampleCache.set(url, decoded);
  return decoded;
}

                     
                  
                                       
                              
                           
                                 
  

function buildOscillatorSource(
  ctx                  ,
  src                  ,
  t        ,
  duration        ,
)               {
  const osc = ctx.createOscillator();
  osc.type = src.type;

  if (typeof src.frequency === "number") {
    osc.frequency.setValueAtTime(src.frequency, t);
  } else {
    osc.frequency.setValueAtTime(src.frequency.start, t);
    osc.frequency.exponentialRampToValueAtTime(
      Math.max(src.frequency.end, 1),
      t + duration,
    );
  }

  if (src.detune) {
    osc.detune.value = src.detune;
  }

  osc.start(t);
  osc.stop(t + duration + 0.1);

  let fmMod                            ;
  if (src.fm) {
    const carrierFreq =
      typeof src.frequency === "number" ? src.frequency : src.frequency.start;

    fmMod = ctx.createOscillator();
    fmMod.type = "sine";
    fmMod.frequency.value = carrierFreq * src.fm.ratio;

    const modGain = ctx.createGain();
    modGain.gain.value = src.fm.depth;

    fmMod.connect(modGain);
    modGain.connect(osc.frequency);
    fmMod.start(t);
    fmMod.stop(t + duration + 0.1);
  }

  return {
    node: osc,
    scheduled: osc,
    frequencyParam: osc.frequency,
    detuneParam: osc.detune,
  };
}

function buildNoiseSource(
  ctx                  ,
  src             ,
  t        ,
  duration        ,
)               {
  const color = src.color ?? "white";
  const buffer = createNoiseBuffer(ctx, color, duration + 0.1);
  const node = ctx.createBufferSource();
  node.buffer = buffer;
  node.start(t);
  node.stop(t + duration + 0.1);
  return { node, scheduled: node };
}

function buildWavetableSource(
  ctx                  ,
  src                 ,
  t        ,
  duration        ,
)               {
  const real = new Float32Array(src.harmonics.length + 1);
  const imag = new Float32Array(src.harmonics.length + 1);

  real[0] = 0;
  imag[0] = 0;
  for (let i = 0; i < src.harmonics.length; i++) {
    real[i + 1] = 0;
    imag[i + 1] = src.harmonics[i];
  }

  const wave = ctx.createPeriodicWave(real, imag, {
    disableNormalization: false,
  });

  const osc = ctx.createOscillator();
  osc.setPeriodicWave(wave);

  if (typeof src.frequency === "number") {
    osc.frequency.setValueAtTime(src.frequency, t);
  } else {
    osc.frequency.setValueAtTime(src.frequency.start, t);
    osc.frequency.exponentialRampToValueAtTime(
      Math.max(src.frequency.end, 1),
      t + duration,
    );
  }

  osc.start(t);
  osc.stop(t + duration + 0.1);

  return {
    node: osc,
    scheduled: osc,
    frequencyParam: osc.frequency,
    detuneParam: osc.detune,
  };
}

function buildSampleSource(
  ctx                  ,
  src              ,
  t        ,
)               {
  const node = ctx.createBufferSource();

  if (src.playbackRate !== undefined) {
    node.playbackRate.value = src.playbackRate;
  }
  if (src.detune !== undefined) {
    node.detune.value = src.detune;
  }
  if (src.loop) {
    node.loop = true;
    if (src.loopStart !== undefined) node.loopStart = src.loopStart;
    if (src.loopEnd !== undefined) node.loopEnd = src.loopEnd;
  }

  if (src.buffer) {
    node.buffer = src.buffer;
    node.start(t);
  } else if (src.url) {
    loadSample(ctx, src.url).then((buf) => {
      node.buffer = buf;
      node.start(Math.max(t, ctx.currentTime));
    });
  }

  return {
    node,
    scheduled: node,
    detuneParam: node.detune,
    playbackRateParam: node.playbackRate,
  };
}

function buildStreamSource(ctx              , src              )               {
  const node = ctx.createMediaStreamSource(src.stream);
  return { node };
}

function buildConstantSource(
  ctx                  ,
  src                ,
  t        ,
  duration        ,
)               {
  const node = ctx.createConstantSource();
  node.offset.value = src.offset ?? 1;
  node.start(t);
  node.stop(t + duration + 0.1);
  return { node, scheduled: node };
}

function buildSource(
  ctx                  ,
  src                 ,
  t        ,
  duration        ,
)               {
  switch (src.type) {
    case "sine":
    case "triangle":
    case "square":
    case "sawtooth":
      return buildOscillatorSource(ctx, src, t, duration);
    case "noise":
      return buildNoiseSource(ctx, src, t, duration);
    case "wavetable":
      return buildWavetableSource(ctx, src, t, duration);
    case "sample":
      return buildSampleSource(ctx, src, t);
    case "stream":
      return buildStreamSource(ctx                , src);
    case "constant":
      return buildConstantSource(ctx, src, t, duration);
  }
}

function buildBiquadFilter(
  ctx                  ,
  filter              ,
  t        ,
)                                                         {
  const node = ctx.createBiquadFilter();
  node.type = filter.type;
  node.frequency.setValueAtTime(filter.frequency, t);
  node.Q.value = filter.resonance ?? 1;

  if (filter.gain !== undefined) {
    node.gain.value = filter.gain;
  }

  if (filter.envelope) {
    const env = filter.envelope;
    const attackEnd = t + (env.attack ?? 0);

    node.frequency.setValueAtTime(filter.frequency, t);
    node.frequency.linearRampToValueAtTime(env.peak, attackEnd);
    node.frequency.exponentialRampToValueAtTime(
      Math.max(filter.frequency, 1),
      attackEnd + env.decay,
    );
  }

  return { node, frequencyParam: node.frequency };
}

function buildIIRFilter(
  ctx                  ,
  filter           ,
)                          {
  const node = ctx.createIIRFilter(filter.feedforward, filter.feedback);
  return { node };
}

                     
                  
                              
                           
                      
                         
  

function buildSingleFilter(
  ctx                  ,
  filter        ,
  t        ,
)               {
  if (filter.type === "iir") {
    const { node } = buildIIRFilter(ctx, filter);
    return { node };
  }

  const { node, frequencyParam } = buildBiquadFilter(ctx, filter, t);
  return {
    node,
    frequencyParam,
    detuneParam: node.detune,
    QParam: node.Q,
    gainParam: node.gain,
  };
}

function buildFilters(
  ctx                  ,
  filters                   ,
  t        ,
)                 {
  const arr = Array.isArray(filters) ? filters : [filters];
  return arr.map((f) => buildSingleFilter(ctx, f, t));
}

function _getLayerDuration(envelope           )         {
  if (!envelope) return 0.5;
  const attack = envelope.attack ?? 0;
  const decay = envelope.decay;
  const release = envelope.release ?? 0;
  return attack + decay + release;
}

function buildEnvelope(
  ctx                  ,
  envelope                      ,
  gain        ,
  t        ,
)                                       {
  const node = ctx.createGain();

  if (!envelope) {
    node.gain.setValueAtTime(gain, t);
    node.gain.setTargetAtTime(SILENCE, t, 0.15);
    return { node, duration: 0.5 };
  }

  const attack = envelope.attack ?? 0;
  const decay = envelope.decay;
  const sustain = envelope.sustain ?? 0;
  const release = envelope.release ?? 0;
  const sustainLevel = Math.max(sustain * gain, SILENCE);
  const decayTC = decay / 3;

  node.gain.setValueAtTime(SILENCE, t);

  if (attack > 0) {
    node.gain.linearRampToValueAtTime(gain, t + attack);
  } else {
    node.gain.setValueAtTime(gain, t);
  }

  if (sustain > 0) {
    node.gain.setTargetAtTime(sustainLevel, t + attack, decayTC);
    if (release > 0) {
      const releaseTC = release / 3;
      node.gain.setTargetAtTime(SILENCE, t + attack + decay, releaseTC);
    }
  } else {
    node.gain.setTargetAtTime(SILENCE, t + attack, decayTC);
  }

  return { node, duration: attack + decay + release };
}

function buildLFO(
  ctx                  ,
  lfo     ,
  t        ,
  duration        ,
  targets   
                         
                            
                      
                              
   ,
)                        {
  const osc = ctx.createOscillator();
  osc.type = lfo.type;
  osc.frequency.value = lfo.frequency;

  const gain = ctx.createGain();
  gain.gain.value = lfo.depth;
  osc.connect(gain);

  let target                    = null;

  switch (lfo.target) {
    case "frequency":
      target = targets.source.frequencyParam ?? null;
      break;
    case "detune":
      target = targets.source.detuneParam ?? null;
      break;
    case "gain":
      target = targets.envNode.gain;
      break;
    case "pan":
      target = targets.panner?.pan ?? null;
      break;
    case "playbackRate":
      target = targets.source.playbackRateParam ?? null;
      break;
    case "filter.frequency":
      target = targets.filters[0]?.frequencyParam ?? null;
      break;
    case "filter.detune":
      target = targets.filters[0]?.detuneParam ?? null;
      break;
    case "filter.Q":
      target = targets.filters[0]?.QParam ?? null;
      break;
    case "filter.gain":
      target = targets.filters[0]?.gainParam ?? null;
      break;
  }

  if (target) {
    gain.connect(target);
    osc.start(t);
    osc.stop(t + duration + 0.1);
    return osc;
  }
  return null;
}

function buildPanner3D(ctx                  , config          )             {
  const panner = ctx.createPanner();
  panner.panningModel = config.panningModel ?? "HRTF";
  panner.distanceModel = config.distanceModel ?? "inverse";

  panner.positionX.value = config.positionX;
  panner.positionY.value = config.positionY;
  panner.positionZ.value = config.positionZ;

  if (config.orientationX !== undefined)
    panner.orientationX.value = config.orientationX;
  if (config.orientationY !== undefined)
    panner.orientationY.value = config.orientationY;
  if (config.orientationZ !== undefined)
    panner.orientationZ.value = config.orientationZ;

  if (config.maxDistance !== undefined) panner.maxDistance = config.maxDistance;
  if (config.refDistance !== undefined) panner.refDistance = config.refDistance;
  if (config.rolloffFactor !== undefined)
    panner.rolloffFactor = config.rolloffFactor;
  if (config.coneInnerAngle !== undefined)
    panner.coneInnerAngle = config.coneInnerAngle;
  if (config.coneOuterAngle !== undefined)
    panner.coneOuterAngle = config.coneOuterAngle;
  if (config.coneOuterGain !== undefined)
    panner.coneOuterGain = config.coneOuterGain;

  return panner;
}

function buildEffectsChain(
  ctx                  ,
  effects          ,
  destination           ,
)                                                               {
  if (effects.length === 0) {
    return { input: destination, output: destination, dispose() {} };
  }

  const nodes = effects.map((e) => createEffect(ctx, e));

  for (let i = 0; i < nodes.length - 1; i++) {
    nodes[i].output.connect(nodes[i + 1].input);
  }

  nodes[nodes.length - 1].output.connect(destination);

  return {
    input: nodes[0].input,
    output: nodes[nodes.length - 1].output,
    dispose() {
      for (const n of nodes) n.dispose?.();
    },
  };
}

/**
 * Renders a {@link SoundDefinition} into the Web Audio graph and starts playback.
 *
 * Builds sources, filters, envelopes, LFOs, panners, and effects for every
 * layer, connects them to `destination`, and returns a {@link VoiceHandle}
 * that can stop the sound mid-flight.
 *
 * @param ctx - The `BaseAudioContext` to build nodes in
 * @param definition - A single-layer or multi-layer sound definition
 * @param opts - Runtime overrides (volume, pan, detune, velocity, etc.)
 * @param baseTime - Scheduled start time in seconds (`ctx.currentTime` if omitted)
 * @param destination - Target node to connect to (`ctx.destination` if omitted)
 * @returns A handle with a `stop()` method for cancelling the voice
 */
export function render(
  ctx                  ,
  definition                 ,
  opts              ,
  baseTime         ,
  destination            ,
)              {
  const { layers, effects } = normalize(definition);
  const dest = destination ?? ctx.destination;
  const chain = buildEffectsChain(ctx, effects ?? [], dest);
  const t0 = baseTime ?? ctx.currentTime;
  const velocity = opts?.velocity ?? 1;

  const jitter = opts?.jitter;
  const detuneJitter = jitter?.detune
    ? (Math.random() * 2 - 1) * jitter.detune
    : 0;
  const volumeJitter = jitter?.volume
    ? 1 + (Math.random() * 2 - 1) * jitter.volume
    : 1;
  const rateJitter = jitter?.playbackRate
    ? 1 + (Math.random() * 2 - 1) * jitter.playbackRate
    : 1;

  const allDisposers                 = [chain.dispose];
  const allSourceNodes                             = [];
  const allEnvNodes             = [];

  for (const layer of layers) {
    const layerStart = t0 + (layer.delay ?? 0);
    const baseGain =
      (layer.gain ?? 0.5) * (opts?.volume ?? 1) * velocity * volumeJitter;

    const { node: envNode, duration: envDuration } = buildEnvelope(
      ctx,
      layer.envelope,
      baseGain,
      layerStart,
    );
    allEnvNodes.push(envNode);

    const sourceResult = buildSource(
      ctx,
      layer.source,
      layerStart,
      envDuration,
    );

    if (sourceResult.detuneParam && (opts?.detune || detuneJitter !== 0)) {
      sourceResult.detuneParam.value += (opts?.detune ?? 0) + detuneJitter;
    }
    if (sourceResult.playbackRateParam && (opts?.playbackRate || rateJitter !== 1)) {
      sourceResult.playbackRateParam.value *= (opts?.playbackRate ?? 1) * rateJitter;
    }

    let tail            = sourceResult.node;

    const filterResults                 = [];
    if (layer.filter) {
      const builtFilters = buildFilters(ctx, layer.filter, layerStart);
      for (const f of builtFilters) {
        tail.connect(f.node);
        tail = f.node;
        filterResults.push(f);
        if (velocity < 1 && f.frequencyParam) {
          const baseFreq = f.frequencyParam.value;
          f.frequencyParam.setValueAtTime(
            baseFreq * (0.5 + 0.5 * velocity),
            layerStart,
          );
        }
      }
    }

    tail.connect(envNode);

    let cursor            = envNode;
    const layerDisposers                 = [];

    if (layer.effects && layer.effects.length > 0) {
      const layerFxNodes = layer.effects.map((e) => createEffect(ctx, e));
      for (let i = 0; i < layerFxNodes.length - 1; i++) {
        layerFxNodes[i].output.connect(layerFxNodes[i + 1].input);
      }
      cursor.connect(layerFxNodes[0].input);
      cursor = layerFxNodes[layerFxNodes.length - 1].output;
      for (const n of layerFxNodes) {
        if (n.dispose) layerDisposers.push(n.dispose);
      }
    }

    let stereoPanner                              ;
    const effectivePan = opts?.pan ?? layer.pan;

    if (layer.panner) {
      const panner3d = buildPanner3D(ctx, layer.panner);
      cursor.connect(panner3d);
      cursor = panner3d;
    } else if (effectivePan !== undefined && effectivePan !== 0) {
      stereoPanner = ctx.createStereoPanner();
      stereoPanner.pan.value = effectivePan;
      cursor.connect(stereoPanner);
      cursor = stereoPanner;
    }

    cursor.connect(chain.input);

    if (layer.lfo) {
      const lfos = Array.isArray(layer.lfo) ? layer.lfo : [layer.lfo];
      for (const l of lfos) {
        buildLFO(ctx, l, layerStart, envDuration, {
          source: sourceResult,
          filters: filterResults,
          envNode,
          panner: stereoPanner,
        });
      }
    }

    if (sourceResult.scheduled) {
      allSourceNodes.push(sourceResult.scheduled);
      const nodesToDisconnect = [
        sourceResult.node,
        envNode,
        ...filterResults.map((f) => f.node),
        ...(stereoPanner ? [stereoPanner] : []),
      ];
      sourceResult.scheduled.onended = () => {
        for (const n of nodesToDisconnect) {
          try {
            n.disconnect();
          } catch (_) {}
        }
        for (const d of layerDisposers) d();
      };
    }

    allDisposers.push(...layerDisposers);
  }

  return {
    stop(releaseTime         ) {
      const now = ctx.currentTime;
      const fade = releaseTime ?? 0.015;
      for (const env of allEnvNodes) {
        env.gain.cancelScheduledValues(now);
        env.gain.setValueAtTime(env.gain.value, now);
        env.gain.setTargetAtTime(SILENCE, now, fade / 3);
      }
      for (const src of allSourceNodes) {
        try {
          src.stop(now + fade + 0.05);
        } catch (_) {}
      }
    },
  };
}
