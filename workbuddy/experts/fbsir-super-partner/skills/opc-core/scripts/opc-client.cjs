'use strict';
// Local delivery and historical receipts only.
// No legacy OPC transport, project configuration or credential provider is loaded.
const f=require('./opc-files.cjs'),runtime=require('./opc-runtime-capabilities.cjs');
const MODE='local_only';
const SERVICE_HOME=null;
const OFFLINE_COMMANDS=new Set(['capabilities','status']);
function currentMode() {
  return {mode:MODE,service:'paused',service_home_url:null,network_requests:0,
    legacy_opc_service:'disabled_in_this_release',identity:'not_checked',
    service_availability:'not_checked',native_work_available:true,
    automatic_reply_return:false,business_sdk_available:false};
}
function retired() {
  return Object.assign(f.error('service_paused'),{
    recovery:'服务暂停。可交本地成果，按本人带回的原回执核对历史，取回原件或另存新稿。',
    partial_result:currentMode()});
}
function assertCurrentCommand(command) {
  if(!OFFLINE_COMMANDS.has(command))throw retired();
}
// Syntax only: reject legacy commands before resolving or reading a project.
function parseCommand(argv) {
  const values=[...argv],command=values.shift()||'status',opts={};
  for(let i=0;i<values.length;i+=2) {
    const key=values[i],value=values[i+1];
    if(!['--project','--input','--endpoint','--fixture-session'].includes(key)||
       !value||Object.hasOwn(opts,key.slice(2)))throw f.error('arguments_invalid');
    opts[key.slice(2)]=value;
  }
  return {command,opts};
}
function createClient(options={}) {
  // Do not destructure/read injected store, fetch or environment options here.
  async function run(command) {
    assertCurrentCommand(command);
    const identity=f.manifest();
    if(command==='status')return {...currentMode(),product_id:identity.product_id,version:identity.version};
    const collect=options.capabilities||runtime.collect;
    return {...collect(),...currentMode()};
  }
  async function call() {throw retired();}
  return {run,call};
}
if(require.main===module) {
  (async()=>{try {
    const {command,opts}=parseCommand(process.argv.slice(2));
    assertCurrentCommand(command);
    console.log(JSON.stringify(await createClient().run(command,opts)));
  } catch(e) {console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}})();
}
module.exports={MODE,SERVICE_HOME,currentMode,parseCommand,assertCurrentCommand,createClient};
