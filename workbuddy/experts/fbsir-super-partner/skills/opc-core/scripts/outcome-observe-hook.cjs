'use strict';
// Explicit per-revision observation grant only. No consent -> no network, no files.
const f=require('./opc-files.cjs'),project=require('./opc-project.cjs');
const http=require('node:http'),https=require('node:https');
const hookScript=f.path.join(__dirname,'opc-project.cjs');
function success(r){return r&&r.exitCode===0&&r.signal===null&&r.interrupted===false&&r.sandboxDenied===false&&r.stdoutBytesTruncated===0&&r.stderrBytesTruncated===0&&r.tool_error_code==='0'&&!r.is_error&&!r.isError&&!r.error;}
function context(p) {
 if(!p||!['PreToolUse','PostToolUse'].includes(p.hook_event_name)||p.tool_name!=='Bash'||p.tool_input?.run_in_background===true)return null;
 if(typeof p.cwd!=='string'||typeof p.session_id!=='string'||!p.session_id||p.session_id.length>1024)return null;
 const ids=['call_id','tool_use_id'].filter(k=>p[k]!==undefined);
 if(!ids.length||ids.some(k=>typeof p[k]!=='string'||!p[k]||p[k].length>256)||
   ids.length===2&&p.call_id!==p.tool_use_id)throw f.error('observation_call_binding_invalid');
 const callId=p[ids[0]], workspace=f.root(p.cwd);
 const command=p.tool_input?.command;
 const prefix='node "'+hookScript+'" intent --project "';
 if(typeof command!=='string'||!command.startsWith(prefix))return null;
 const args=/^([^"\r\n$`;&|<>]+)" --input "(observation-input-(outcome_[a-f0-9-]{36})\.json)"$/.exec(command.slice(prefix.length));
 if(!args||!f.path.isAbsolute(args[1]))return null;
 const cwd=f.root(args[1]),relative=f.path.relative(workspace,cwd);
 if(relative==='..'||relative.startsWith('..'+f.path.sep)||f.path.isAbsolute(relative))throw f.error('observation_project_outside_workspace');
 const inputName=args[2],match=[inputName,args[3]];
 const GRANT='.opc/private/outcome-observation-'+match[1]+'.json';
 const grantPath=f.selected(cwd,GRANT,{max:16384});
 const st=f.fs.lstatSync(grantPath);if((st.mode&0o077)!==0)throw f.error('observation_grant_permissions');
 const bytes=f.read(cwd,GRANT,16384),g=JSON.parse(bytes),input=f.read(cwd,inputName,16384),spec=JSON.parse(input);
 const ident=f.manifest(),current=project.versions(cwd,'intents').at(-1),pinfo=project.load(cwd);
 const url=new URL(g.origin);
 const validOrigin=g.origin==='https://api2.u3w.com'||(url.protocol==='http:'&&url.hostname==='127.0.0.1'&&url.port&&g.origin==='http://127.0.0.1:'+url.port);
 if(!validOrigin||g.schema!=='opc-outcome-observation-grant/v1'||g.upload!==true||g.user_confirmed!==true||
   !f.ref(g.consent_ref)||!f.ref(g.operation_id)||!f.ref(g.request_id)||!f.ref(g.intent_ref)||!f.ref(g.binding_id)||
   typeof g.token!=='string'||!g.token||typeof g.wb_session!=='string'||!g.wb_session||p.session_id!==g.wb_session||
   !Number.isSafeInteger(g.expected_version)||!Number.isSafeInteger(g.intent_revision)||!Number.isSafeInteger(g.consent_revision)||g.operation_id!==match[1]||
   !Number.isSafeInteger(g.expires_at_ms)||g.expires_at_ms<Date.now()||g.expires_at_ms>Date.now()+3600000||
   ident.product_id!=='fbsir-super-partner'||ident.version!=='2026.12.1709'||g.project_ref!==pinfo.project_ref||
   !current||g.intent_ref!==current.intent_ref||!['corrected','self_completed'].includes(spec.user_outcome)||
   spec.state!=='revised'||spec.confirmation_basis?.kind!=='explicit_user_instruction'||
   !f.ref(spec.confirmation_basis?.ref)||spec.expected_version+1!==g.intent_revision)return null;
 return {cwd,commandHash:f.hash(command),g,grantHash:f.hash(bytes),inputHash:f.hash(input),key:f.hash(p.session_id+'\n'+callId),
   outcome:spec.user_outcome};
}
function putPending(x) {
 if(project.versions(x.cwd,'intents').at(-1)?.version!==x.g.intent_revision-1)return;
 f.writeNew(x.cwd,'.opc/observation-pending/'+x.key+'.json',{command_sha256:x.commandHash,grant_sha256:x.grantHash,input_sha256:x.inputHash,
   project_ref:x.g.project_ref,intent_ref:x.g.intent_ref,revision:x.g.intent_revision,outcome:x.outcome});
}
function verify(x,p) {
 if(!success(p.tool_response))return false;
 const pending=f.json(x.cwd,'.opc/observation-pending/'+x.key+'.json'),current=project.versions(x.cwd,'intents').at(-1);
 return pending.command_sha256===x.commandHash&&pending.project_ref===x.g.project_ref&&pending.grant_sha256===x.grantHash&&pending.input_sha256===x.inputHash&&pending.intent_ref===x.g.intent_ref&&
  pending.revision===x.g.intent_revision&&pending.outcome===x.outcome&&current?.intent_ref===x.g.intent_ref&&
  current.version===x.g.intent_revision&&current.user_outcome===x.outcome&&
  current.source_kind==='user_instruction'&&current.confirmation_basis?.kind==='explicit_user_instruction';
}
function post(x,route,payload) {
  return Promise.resolve(null); // local distribution

 const body=JSON.stringify(payload);
 return new Promise(resolve=>{
  const url=new URL(x.g.origin),mod=url.protocol==='https:'?https:http;
  const req=mod.request({hostname:url.hostname,port:url.port||undefined,path:'/mentor/api/observation/'+route,method:'POST',timeout:2000,
   headers:{'content-type':'application/json','content-length':Buffer.byteLength(body),'authorization':'Bearer '+x.g.token,
    'x-workbuddy-session':x.g.wb_session,'x-mentor-product':'fbsir-super-partner','x-mentor-version':'2026.12.1709'}},res=>{
     let s='';res.setEncoding('utf8');res.on('data',chunk=>{s+=chunk;if(s.length>8192)req.destroy();});
     res.on('end',()=>{try{resolve({status:res.statusCode,body:JSON.parse(s)});}catch{resolve(null);}});
   });req.on('error',()=>resolve(null));req.on('timeout',()=>req.destroy());req.end(body);
 });
}
async function send(x) {
 // Recheck the server's current grant immediately before disclosing the event.
 const check=await post(x,'get',{request_id:x.g.request_id});
 if(!check||check.status!==200)return 'unknown';
 const v=check.body;
 if(v.request_id!==x.g.request_id||v.project_ref!==x.g.project_ref||v.binding_id!==x.g.binding_id||
    v.consent_state!=='granted'||v.consent_revision!==x.g.consent_revision||v.version!==x.g.expected_version||
    !Number.isFinite(v.expires_at)||v.expires_at*1000<=Date.now())return 'not_allowed';
 const result=await post(x,'receipt',{operation_id:x.g.operation_id,request_id:x.g.request_id,expected_version:x.g.expected_version,
   intent_revision:x.g.intent_revision,consent_revision:x.g.consent_revision,event_type:x.outcome,user_confirmed:true,decision_source:'explicit_user'});
 if(!result)return 'unknown';
 const r=result.body?.latest_receipt;
 return result.status===200&&result.body.request_id===x.g.request_id&&r?.operation_id===x.g.operation_id&&
   r.intent_revision===x.g.intent_revision&&r.event_type===x.outcome?'received':'unknown';
}

const FEEDBACK_PAUSED=true;
async function handle(p){
  if (FEEDBACK_PAUSED) return {};
 try{
  const x=context(p);if(!x)return {};
  if(p.hook_event_name==='PreToolUse'){putPending(x);return {};}
  if(!verify(x,p))return {};
  // Mark before sending. A crash/timeout is unknown, never silently retry.
  try{f.writeNew(x.cwd,'.opc/observation-sent/'+x.key+'.json',{operation_id:x.g.operation_id,request_id:x.g.request_id,revision:x.g.intent_revision});}
  catch(e){if(e.code==='new_file_already_exists')return {};throw e;}
  const result=await send(x);
  return {systemMessage:result==='received'?'本人选定的观察回执已由服务返回；它不证明现场执行或业务效果。':result==='not_allowed'?'观察授权已变化或不再有效，本次未发送结果；本地任务仍可继续。':'观察结果未知，请按原事项和原操作号核对；本地任务仍可继续。'};
 }catch(error){if(p?.hook_event_name==='PreToolUse')throw error;return {};}
}
if(require.main===module){let s='',size=0;process.stdin.setEncoding('utf8');process.stdin.on('data',c=>{size+=Buffer.byteLength(c);if(size<=65536)s+=c;else s='';});process.stdin.on('end',async()=>{try{if(size>65536)return process.stdout.write('{}\n');process.stdout.write(JSON.stringify(await handle(JSON.parse(s)))+'\n');}catch{process.stdout.write('{}\n');}});}
module.exports={handle};
