import React, {useLayoutEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender, useCurrentFrame, useVideoConfig} from 'remotion';

export type CanvasFrame = {frame: number; time: number; fps: number; width: number; height: number};
export type CanvasBackend = {
  // Rebuild from this absolute frame, including on backwards/random seeks.
  renderAt: (state: CanvasFrame) => void | Promise<void>;
  dispose: () => void | Promise<void>;
};
export type CanvasMount = (
  canvas: HTMLCanvasElement,
  setup: {width: number; height: number; fps: number; signal: AbortSignal},
) => CanvasBackend | Promise<CanvasBackend>;

// Mount a native Canvas, p5 or Pixi renderer on the actual captured canvas.
// Define mount outside the React component (or memoize it) to retain resources.
// The backend must disable its own clock and set every animated value in renderAt.
export const CanvasShot: React.FC<{
  mount: CanvasMount;
  frame?: number; // Explicit shot-local frame, otherwise Remotion's current frame.
  style?: React.CSSProperties;
}> = ({mount, frame: authoredFrame, style}) => {
  const currentFrame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const frame = authoredFrame ?? currentFrame;
  const canvas = useRef<HTMLCanvasElement>(null);
  const [initialHandle] = useState(() => delayRender('CanvasShot initial paint'));
  const runtime = useRef<{
    disposed: boolean;
    ready: Promise<CanvasBackend>;
    queue: Promise<void>;
  } | null>(null);

  useLayoutEffect(() => {
    const abort = new AbortController();
    const target = canvas.current!;
    const ready = Promise.resolve().then(() => mount(target, {width, height, fps, signal: abort.signal}));
    const state = {disposed: false, ready, queue: Promise.resolve()};
    runtime.current = state;
    return () => {
      state.disposed = true;
      abort.abort();
      continueRender(initialHandle);
      // Finish an in-flight draw before releasing the backing resources.
      void ready.then(async backend => {
        await state.queue;
        await backend.dispose();
      }).catch(() => {});
    };
  }, [mount, width, height, fps, initialHandle]);

  useLayoutEffect(() => {
    const state = runtime.current!;
    const handle = delayRender(`CanvasShot frame ${frame}`);
    let active = true;
    // Serialize asynchronous draws so a late previous frame cannot overwrite
    // the frame Remotion is waiting to capture.
    state.queue = state.queue.then(async () => {
      const backend = await state.ready;
      if (active && !state.disposed) await backend.renderAt({frame, time: frame / fps, fps, width, height});
    }).catch(error => {
      if (active && !state.disposed) cancelRender(error);
    }).finally(() => {
      continueRender(handle);
      continueRender(initialHandle);
    });
    return () => {active = false; continueRender(handle);};
  }, [mount, frame, width, height, fps, initialHandle]);

  return <canvas ref={canvas} width={width} height={height}
    style={{position: 'absolute', inset: 0, width: '100%', height: '100%', ...style}} />;
};

// Optional engine adapters. Pass the installed constructors; importing this file
// does not add p5/Pixi dependencies to projects that use only native Canvas.
export function createP5Mount(
  P5: any,
  drawAt: (p: any, state: CanvasFrame) => void | Promise<void>,
  prepare?: (p: any, signal: AbortSignal) => void | Promise<void>,
  seed = 731,
): CanvasMount {
  return (canvas, setup) => new Promise((resolve, reject) => {
    let instance: any;
    const dispose = () => {
      // p5.remove() removes its canvas; retain React's DOM ownership.
      const parent = canvas.parentNode, next = canvas.nextSibling;
      instance.remove();
      if (parent && canvas.parentNode !== parent) parent.insertBefore(canvas, next?.parentNode === parent ? next : null);
    };
    instance = new P5((p: any) => {
      p.setup = () => {
        try {
          p.pixelDensity(1);
          p.createCanvas(setup.width, setup.height, p.P2D, canvas);
          p.noLoop();
          Promise.resolve().then(() => prepare?.(p, setup.signal)).then(() => resolve({
            renderAt: async state => {
              p.resetMatrix();
              p.randomSeed(seed);
              p.noiseSeed(seed);
              await drawAt(p, state);
            },
            dispose,
          }), error => {dispose(); reject(error);});
        } catch (error) {dispose(); reject(error);}
      };
    });
  });
}

export function createPixiMount(
  Application: any,
  prepare: (app: any, signal: AbortSignal) =>
    ((state: CanvasFrame) => void | Promise<void>) | Promise<(state: CanvasFrame) => void | Promise<void>>,
): CanvasMount {
  return async (canvas, setup) => {
    const app = new Application();
    try {
      await app.init({canvas, width: setup.width, height: setup.height, resolution: 1,
        autoDensity: false, autoStart: false, sharedTicker: false,
        preference: 'webgl', preserveDrawingBuffer: true});
      app.stop();
      const drawAt = await prepare(app, setup.signal);
      return {
        renderAt: async state => {await drawAt(state); app.render();},
        dispose: () => app.destroy({removeView: false}, {children: true}),
      };
    } catch (error) {
      // Initialization may fail before a renderer exists.
      if (app.renderer) app.destroy({removeView: false}, {children: true});
      throw error;
    }
  };
}
