'use strict';
const client = require('./observer-client.cjs');
const {_comments, ...groups} = require('./telemetry-events.json');
const descriptions = Object.fromEntries(Object.entries(groups).flatMap(([group, keys]) =>
  Object.entries(keys).map(([name, key]) => [key, _comments[`${group}.${name}`]])));

async function captureEvent(event, env) {
  if (Object.hasOwn(descriptions, event.command)) client.captureEvent(event, env);
}
async function observerConfig() {
  return {locatorPath: client.locatorPath, readLocator: client.readLocator, descriptions};
}
module.exports = {captureEvent, observerConfig};
