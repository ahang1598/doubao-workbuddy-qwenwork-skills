'use strict';
const DIRECTORY_PAUSED=true;
if (require.main===module && DIRECTORY_PAUSED) {
  console.log(JSON.stringify({status:'unavailable',reason_code:'service_paused',network_requests:0,native_work_available:true}));
  return;
}
const local=require('./group-local.cjs'),P=require('./group-presentation.cjs');
// Prepare stays local; only the bound PostToolUse path may contact the service.
if(require.main===module){let input=null;try{const a=process.argv.slice(2);if(a.length===1&&a[0]==='catalog'){
 const result=require('./group-public-read.cjs').marker();process.stdout.write(JSON.stringify(result));return;
}if(a.length===5&&a.every((v,i)=>v===local.QUICK_ARGS.split(' ')[i]))input=null;else {if(a.length!==3||a[0]!=='prepare'||a[1]!=='--input')local.fail('closed_argv_required');input=a[2];}const prepared=local.prepare(input);console.log(JSON.stringify({schema:'fbs.group-entry-prepared/v1',status:prepared.status,network_requests:0}));}catch(e){const context=P.localFailureContext(e,'prepare',0);if(input)local.recordPrepareFailure(input,process.cwd(),context);console.log(JSON.stringify(P.message('unavailable',context)));process.exitCode=2;}}
