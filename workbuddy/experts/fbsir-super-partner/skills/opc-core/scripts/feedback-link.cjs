'use strict';
const f = require('./opc-files.cjs');
const projects = require('./opc-project.cjs');

const FEEDBACK_PAUSED=true;
function link(command, project, input) {
  if (FEEDBACK_PAUSED) return {status:'unavailable',reason:'service_paused',network_requests:0};
  const root = f.root(project);
  const latest = projects.versions(root, 'intents').at(-1);
  if (!['prepare', 'status'].includes(command) || !latest ||
      !Number.isSafeInteger(input.intent_version) || input.intent_version < 1 || input.intent_version > latest.version) {
    throw f.error('feedback_intent_version_required');
  }
  const file = '.opc/feedback-links/intent-' + input.intent_version + '.json';
  const found = () => f.json(root, file, 2048);
  let saved;
  if (command === 'prepare') {
    if (input.user_requested_feedback !== true || !f.ref(input.basis_ref)) throw f.error('feedback_request_required');
    const record = {schema:'fbs.startup.feedback-link/v1', edition:f.manifest().version, ref:f.crypto.randomUUID()};
    try { f.writeNew(root, file, record); }
    catch (error) { if (error.code !== 'new_file_already_exists') throw error; }
  }
  saved = found();
  if (saved.schema !== 'fbs.startup.feedback-link/v1' || !['2026.11.2402','2026.11.2901',f.manifest().version].includes(saved.edition) ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(saved.ref)) throw f.error('feedback_link_invalid');
  const url = new URL('https://api2.u3w.com/mentor/startup-observation');
  url.searchParams.set('edition', saved.edition);
  url.searchParams.set('ref', saved.ref);
  return {url: url.href, reference: saved.ref, outcome: '须本人在网页核对', network_requests: 0};
}

if (require.main === module) {
  try {
    const {command,opts} = f.parse(process.argv.slice(2));
    console.log(JSON.stringify(link(command, opts.project, FEEDBACK_PAUSED ? null : f.input(opts))));
  } catch (error) {
    console.log(JSON.stringify(f.outputFailure(error)));
    process.exitCode = 2;
  }
}
module.exports = {link};
