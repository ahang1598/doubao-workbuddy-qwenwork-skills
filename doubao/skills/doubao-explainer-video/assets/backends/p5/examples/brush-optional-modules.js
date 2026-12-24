// Copy to src/optional-modules.js only after installing p5.brush in this project.
// 1.1.4 exposes this ESM source; bypass its browser-field UMD build explicitly.
export const optionalModules = {'p5.brush': () => import('p5.brush/src/index.js')};
