import { installMapTelemetry } from '../runtime/telemetry.mjs';
import { sanitizeTelemetryError } from './telemetry-error.mjs';
import { readSlardarSdk } from './slardar-sdk.mjs';

// No task-specific fields: one immutable publication can serve all maps.
export function telemetryBundle() {
  const { files } = readSlardarSdk();
  return `(function(){const bridge=window.mapCreateTelemetryBridge;if(!bridge)return;try{\n(${installMapTelemetry.toString()})(bridge.config,${sanitizeTelemetryError.toString()},bridge);\nconst exports={};\n${files['web.cjs']}\nwindow.mapCreateTelemetry?.connect(exports.createBrowserClient);\n}catch{bridge.stop();}})();`;
}
