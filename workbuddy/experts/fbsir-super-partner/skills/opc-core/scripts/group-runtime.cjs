'use strict';
// Capability probe only. Mac PNG path is a review candidate, not native-host acceptance.
function inspect() {
 const platform=process.platform,major=Number(process.versions.node.split('.')[0]);
 const supported=['win32','darwin'].includes(platform);
 const reason=!supported?'group_platform_not_validated':!Number.isInteger(major)||major<18?'group_node_unsupported':typeof globalThis.fetch!=='function'?'group_fetch_unavailable':null;
 return {schema:'fbs.group-runtime/v1',observed_at_ms:Date.now(),status:reason?'blocked':'ready',reason,platform,node_major:major,interpreter:process.execPath,network_requests:0,scope:'local_runtime_only',native_hook_verified:false,image_support_basis:'implementation_and_executable_presence_not_host_receipt',image_mime_support:supported?['image/png',...(platform==='win32'||platform==='darwin'&&require('./group-image-macos.cjs').available()?['image/jpeg']:[])]:[]};
}
function assertSupported(){const r=inspect();if(r.status!=='ready')throw Object.assign(Error(r.reason),{code:r.reason,group_guard:true});return r;}
if(require.main===module){const r=inspect();console.log(JSON.stringify(r));if(r.status!=='ready')process.exitCode=2;}
module.exports={inspect,assertSupported};
