import {installBrowserRuntime} from './browser-core.mjs';

// Guards are installed before any scene/engine top-level initialization runs.
const runtime = installBrowserRuntime(window);
runtime.prepare().then(() => Promise.all([import('../src/scene.js'), import('../src/optional-modules.js')]))
  .then(([scene, modules]) => runtime.start(scene.setup, modules.optionalModules))
  .catch(runtime.report);
