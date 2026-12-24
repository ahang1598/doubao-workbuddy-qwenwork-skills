'use strict';
// Optional identity binding for the startup outcome observation path. Never
// invoked by ordinary tasks or by the lifecycle Hook.
const f=require('./opc-files.cjs'),projects=require('./opc-project.cjs');
const https=require('node:https'),http=require('node:http'),crypto=require('node:crypto');
const PRIVATE='.opc/private/';
let ACTIVE=PRIVATE;
function safeOrigin(s) {
 if(s==='https://api2.u3w.com')return s;
 let u;try{u=new URL(s);}catch{throw f.error('observation_origin_invalid');}
 if(u.protocol!=='http:'||u.hostname!=='127.0.0.1'||!u.port||s!=='http://127.0.0.1:'+u.port)throw f.error('observation_origin_invalid');
 return s;
}
function session(env) {
 const value=env.CODEBUDDY_SESSION_ID;
 if(typeof value!=='string'||!f.ref(value))throw f.error('native_session_required');
 return value;
}
function state(project,name) {
 const file=ACTIVE+name,st=f.fs.lstatSync(f.selected(project,file,{max:16384}));
 if((st.mode&0o077)!==0)throw f.error('observation_private_permissions');
 return f.json(project,file,16384);
}
function write(project,name,value){return f.writeNew(project,ACTIVE+name,value);}
function request(origin,route,body,wb,token) {
  return Promise.reject(new Error("service_paused")); // local distribution

 return new Promise((resolve,reject)=>{
  const u=new URL(safeOrigin(origin)),mod=u.protocol==='https:'?https:http,raw=JSON.stringify(body);
  const headers={'content-type':'application/json','content-length':Buffer.byteLength(raw),
   'x-workbuddy-session':wb,'x-mentor-product':'fbsir-super-partner','x-mentor-version':'2026.12.1709'};
  if(token)headers.authorization='Bearer '+token;
  const req=mod.request({hostname:u.hostname,port:u.port||undefined,path:'/mentor/api/'+route,method:'POST',headers,timeout:3000},res=>{
   let text='';res.setEncoding('utf8');res.on('data',c=>{text+=c;if(text.length>16384)req.destroy();});
   res.on('end',()=>{try{const data=JSON.parse(text);if(res.statusCode!==200)return reject(f.error('observation_service_'+(data.error||res.statusCode)));resolve(data);}catch(e){reject(e);}});
  });req.on('error',()=>reject(f.error('observation_service_unknown')));req.on('timeout',()=>req.destroy());req.end(raw);
 });
}
async function runExclusive(command,opts,env=process.env) {
 if(f.manifest().version==='2026.12.1709')throw f.error('observation_use_member_web');
 const project=f.root(opts.project);projects.load(project);
 const wb=session(env),identity=f.manifest(),supplied=opts.input?f.input(opts):{};
 if(supplied.binding_ref!==undefined) {
  if(!/^binding_[a-f0-9-]{36}$/.test(supplied.binding_ref))throw f.error('binding_reference_invalid');
  ACTIVE=PRIVATE+'bindings/'+supplied.binding_ref+'/';
 } else ACTIVE=PRIVATE;
 if(identity.product_id!=='fbsir-super-partner'||identity.version!=='2026.12.1709')throw f.error('observation_product_mismatch');
 if(command==='restart-expired-initial') {
  const spec=supplied;
  if(spec.user_requested_binding!==true||!f.ref(spec.basis_ref)||!f.ref(spec.previous_pair_id))throw f.error('explicit_rebind_request_required');
  if(spec.previous_binding_ref!==undefined) {
   if(!/^binding_[a-f0-9-]{36}$/.test(spec.previous_binding_ref))throw f.error('binding_reference_invalid');
   ACTIVE=PRIVATE+'bindings/'+spec.previous_binding_ref+'/';
  } else ACTIVE=PRIVATE;
  const previous=state(project,'observation-pair.json'),pair=state(project,'observation-pair-result.json');
  if(previous.session!==wb||pair.pair_id!==spec.previous_pair_id)throw f.error('observation_session_mismatch');
  if(f.fs.existsSync(f.selected(project,ACTIVE+'observation-binding.json',{mustExist:false})))throw f.error('existing_binding_requires_rebind');
  const old=await request(previous.origin,'pair/expired-check',{pair_id:pair.pair_id,client_proof:previous.proof},wb);
  if(old.pair_id!==pair.pair_id||old.new_binding_required!==true||old.prior_consent_inherited!==false||
     !['pending','proposed'].includes(old.previous_state)||
     (old.previous_state==='proposed'?!f.ref(old.member_reference):old.member_reference!==null))throw f.error('expired_pair_response_invalid');
  const pinfo=projects.load(project),ref='binding_'+crypto.randomUUID();ACTIVE=PRIVATE+'bindings/'+ref+'/';
  const proof=crypto.randomBytes(32).toString('hex');
  const data={schema:'opc-observation-pair/v1',origin:safeOrigin(previous.origin),session:wb,proof,proof_hash:f.hash(proof),basis_ref:spec.basis_ref,restart_parent:pair.pair_id,restart_proof:previous.proof};
  write(project,'rebind-parent.json',{previous_pair_id:pair.pair_id,member_reference:old.member_reference,project_ref:pinfo.project_ref,basis_ref:spec.basis_ref,unaccepted_expired:true});
  write(project,'observation-pair.json',data);
  try{const result=await prepareExisting(project,data,wb);return {...result,binding_ref:ref,previous_state:old.previous_state,previous_identity_known:old.member_reference!==null};}
  catch(e){e.operation_id=ref;throw e;}
 }
 if(command==='prepare-rebind') {
  const spec=supplied;
  if(spec.user_requested_binding!==true||!f.ref(spec.basis_ref)||!f.ref(spec.previous_pair_id))throw f.error('explicit_rebind_request_required');
  if(spec.previous_binding_ref!==undefined) {
   if(!/^binding_[a-f0-9-]{36}$/.test(spec.previous_binding_ref))throw f.error('binding_reference_invalid');
   ACTIVE=PRIVATE+'bindings/'+spec.previous_binding_ref+'/';
  } else ACTIVE=PRIVATE;
  const prior=state(project,'observation-binding.json'),pinfo=projects.load(project);
  if(prior.pair_id!==spec.previous_pair_id||!f.ref(prior.member_reference))throw f.error('previous_binding_mismatch');
  const ref='binding_'+crypto.randomUUID();ACTIVE=PRIVATE+'bindings/'+ref+'/';
  const proof=crypto.randomBytes(32).toString('hex');
  const data={schema:'opc-observation-pair/v1',origin:safeOrigin(prior.origin),session:wb,proof,proof_hash:f.hash(proof),basis_ref:spec.basis_ref};
  write(project,'rebind-parent.json',{previous_pair_id:prior.pair_id,member_reference:prior.member_reference,project_ref:pinfo.project_ref,basis_ref:spec.basis_ref});
  write(project,'observation-pair.json',data);
  try {
   const result=await prepareExisting(project,data,wb);
   return {...result,binding_ref:ref};
  } catch(e) { e.operation_id=ref;throw e; }
 }
 if(command==='prepare') {
  const spec=supplied;
  if(spec.user_requested_binding!==true||!f.ref(spec.basis_ref))throw f.error('explicit_binding_request_required');
  const origin=safeOrigin(spec.origin||'https://api2.u3w.com');
  const proof=crypto.randomBytes(32).toString('hex');
  const data={schema:'opc-observation-pair/v1',origin,session:wb,proof,proof_hash:f.hash(proof),basis_ref:spec.basis_ref};
  write(project,'observation-pair.json',data);
  // Persist before request so a timeout can be recovered with the same proof.
  return prepareExisting(project,data,wb);
 }
 const data=state(project,'observation-pair.json');
 if(data.schema!=='opc-observation-pair/v1'||data.session!==wb)throw f.error('observation_session_mismatch');
 if(command==='recover-prepare'){const result=await prepareExisting(project,data,wb);return supplied.binding_ref?{...result,binding_ref:supplied.binding_ref}:result;}
 const pair=state(project,'observation-pair-result.json');
 if(command==='prepare-group-plan') {
  const spec=supplied;
  if(spec.user_requested_group_planning!==true||!f.ref(spec.basis_ref)||!f.ref(spec.operation_id))throw f.error('explicit_group_planning_request_required');
  const binding=state(project,'observation-binding.json');
  if(binding.session!==wb||binding.origin!==data.origin||typeof binding.token!=='string')throw f.error('binding_session_mismatch');
  const pinfo=projects.load(project);
  try {
   const result=await request(data.origin,'startup-group/prepare',{operation_id:spec.operation_id,project_ref:pinfo.project_ref},wb,binding.token);
   let u;try{u=new URL(result.confirmation_url);}catch{throw f.error('group_plan_response_invalid');}
   if(u.origin!==data.origin||u.pathname!=='/mentor/startup-group'||u.hash||[...u.searchParams.keys()].length!==1||!u.searchParams.get('ticket')||!Number.isFinite(result.expires_at))throw f.error('group_plan_response_invalid');
   return {confirmation_url:u.href,expires_at:result.expires_at,operation_id:spec.operation_id,
     next:'仅由本人打开页面核对并选择；未确认前不产生规划事项。'};
  } catch(e) {e.operation_id=spec.operation_id;throw e;}
 }
 if(['start-observation','rebind-observation'].includes(command)) {
  const spec=supplied;
  if(spec.user_requested_observation!==true||!f.ref(spec.basis_ref))throw f.error('explicit_observation_request_required');
  const binding=state(project,'observation-binding.json');
  if(binding.session!==wb||binding.origin!==data.origin)throw f.error('binding_session_mismatch');
  const intent=projects.versions(project,'intents').at(-1),pinfo=projects.load(project);
  if(!intent)throw f.error('selected_intent_required');
  if(command==='rebind-observation'&&!f.ref(spec.previous_request_id))throw f.error('previous_observation_required');
  const issue={operation_id:'obs_'+crypto.randomUUID(),project_ref:pinfo.project_ref,intent_ref:intent.intent_ref,basis_ref:spec.basis_ref,
    ...(command==='rebind-observation'?{previous_request_id:spec.previous_request_id}:{})};
  write(project,'observation-issue-'+issue.operation_id+'.json',issue);
  return issueExisting(project,data,binding,issue);
 }
 if(['recover-observation','observation-status','arm-observation'].includes(command)) {
  const binding=state(project,'observation-binding.json'),spec=supplied;
  if(!/^obs_[a-f0-9-]{36}$/.test(spec.case_ref||''))throw f.error('observation_case_required');
  const issue=state(project,'observation-issue-'+spec.case_ref+'.json');
  if(binding.session!==wb||binding.origin!==data.origin)throw f.error('binding_session_mismatch');
  if(command==='recover-observation')return issueExisting(project,data,binding,issue);
  const issued=state(project,'observation-issue-result-'+issue.operation_id+'.json');
  if(command==='arm-observation'&&(spec.user_confirmed!==true||!f.ref(spec.basis_ref)||!['corrected','self_completed'].includes(spec.user_outcome)||
     typeof spec.goal!=='string'||!spec.goal.trim()||typeof spec.reader!=='string'||!spec.reader.trim()))throw f.error('explicit_user_outcome_required');
  const observed=await request(data.origin,'observation/get',{request_id:issued.request_id},wb,binding.token);
  if(observed.request_id!==issued.request_id||observed.project_ref!==issue.project_ref||observed.binding_id!==binding.pair_id||!Number.isSafeInteger(observed.version)||!Number.isSafeInteger(observed.consent_revision)||!Number.isFinite(observed.expires_at))throw f.error('observation_binding_mismatch');
  if(command==='observation-status')return observed;
  const current=projects.versions(project,'intents').at(-1);
  if(observed.consent_state!=='granted'||observed.expires_at*1000<=Date.now())throw f.error('observation_not_granted');
  if(!current||current.intent_ref!==issue.intent_ref)throw f.error('observation_intent_mismatch');
  const operation='outcome_'+crypto.randomUUID(),inputName='observation-input-'+operation+'.json';
  const intentSpec={expected_version:current.version,state:'revised',goal:spec.goal,reader:spec.reader,
    confirmation_basis:{kind:'explicit_user_instruction',ref:spec.basis_ref},user_outcome:spec.user_outcome};
  const grant={schema:'opc-outcome-observation-grant/v1',upload:true,user_confirmed:true,consent_ref:issue.basis_ref,
    project_ref:issue.project_ref,intent_ref:issue.intent_ref,intent_revision:current.version+1,operation_id:operation,
    request_id:issued.request_id,binding_id:binding.pair_id,expected_version:observed.version,consent_revision:observed.consent_revision,
    origin:data.origin,token:binding.token,wb_session:wb,expires_at_ms:Math.min(observed.expires_at*1000,Date.now()+300000)};
  f.writeNew(project,PRIVATE+'outcome-observation-'+operation+'.json',grant);
  f.writeNew(project,inputName,intentSpec);
  if([project,__dirname].some(x=>['"','`','$','\n','\r'].some(c=>x.includes(c))))throw f.error('observation_path_not_supported');
  return {request_id:issued.request_id,intent_revision:grant.intent_revision,operation_id:operation,
    command:'node "'+f.path.join(__dirname,'opc-project.cjs')+'" intent --project "'+project+'" --input "'+inputName+'"',
    notice:'仅传送本人选定的结果枚举和关联号；本地原文、对话和图纸不上传。'};
 }
 if(command==='status') {
  const result=await request(data.origin,'pair/status',{pair_id:pair.pair_id,client_proof:data.proof},wb);
  return {pair_id:pair.pair_id,state:result.state,member_reference:result.member_reference||null,
   platform_subject_verified:result.platform_subject_verified===true,native_workbuddy_account_verified:false};
 }
 if(command==='accept') {
  const spec=supplied;
  if(spec.user_confirmed!==true||!f.ref(spec.basis_ref)||!f.ref(spec.expected_member))throw f.error('explicit_binding_accept_required');
  const parentPath=ACTIVE+'rebind-parent.json';
  if(f.fs.existsSync(f.selected(project,parentPath,{mustExist:false}))) {
   const parent=state(project,'rebind-parent.json');
   if(parent.project_ref!==projects.load(project).project_ref||!(parent.member_reference===null&&parent.unaccepted_expired===true)&&parent.member_reference!==spec.expected_member)throw f.error('rebind_subject_mismatch');
  }
  const before=await request(data.origin,'pair/status',{pair_id:pair.pair_id,client_proof:data.proof},wb);
  if(!['proposed','active'].includes(before.state)||before.member_reference!==spec.expected_member||!before.platform_subject_verified)throw f.error('binding_subject_not_confirmed');
  const result=await request(data.origin,'pair/accept',{pair_id:pair.pair_id,client_proof:data.proof,workbuddy_session:wb,expected_member:spec.expected_member,user_confirmed:true},wb);
  if(!result.client_token||result.member_reference!==spec.expected_member)throw f.error('binding_response_invalid');
  const bindingPath=ACTIVE+'observation-binding.json';
  if(f.fs.existsSync(f.selected(project,bindingPath,{mustExist:false}))) {
   const saved=state(project,'observation-binding.json');
   if(saved.pair_id!==pair.pair_id||saved.session!==wb||saved.token!==result.client_token||saved.member_reference!==result.member_reference)
    throw f.error('binding_existing_mismatch');
  } else write(project,'observation-binding.json',{schema:'opc-observation-binding/v1',origin:data.origin,session:wb,token:result.client_token,
   member_reference:result.member_reference,pair_id:pair.pair_id,basis_ref:spec.basis_ref});
  return {state:'active',pair_id:pair.pair_id,member_reference:result.member_reference,token_saved_privately:true,native_workbuddy_account_verified:false};
 }
 throw f.error('command_unknown');
}
async function prepareExisting(project,data,wb) {
 if(data.session!==wb)throw f.error('observation_session_mismatch');
 const result=data.restart_parent?
  await request(data.origin,'pair/restart-expired',{pair_id:data.restart_parent,client_proof:data.restart_proof,workbuddy_session:wb,new_proof_hash:data.proof_hash},wb):
  await request(data.origin,'pair/prepare',{proof_hash:data.proof_hash,workbuddy_session:wb},wb);
 if(!f.ref(result.pair_id))throw f.error('binding_response_invalid');
 const target=ACTIVE+'observation-pair-result.json';
 if(f.fs.existsSync(f.selected(project,target,{mustExist:false}))) {
  if(state(project,'observation-pair-result.json').pair_id!==result.pair_id)throw f.error('binding_pair_changed');
 } else write(project,'observation-pair-result.json',{pair_id:result.pair_id});
 return {pair_id:result.pair_id,state:result.state,url:data.origin+'/mentor/pair/'+encodeURIComponent(result.pair_id),
  next:'请本人在网页核验账号并选择是否关联，再返回当前对话核对账号后决定接受。'};
}

async function issueExisting(project,data,binding,issue) {
 let result;
 try {result=await request(data.origin,issue.previous_request_id?'observation/rebind':'observation/prepare',
  issue.previous_request_id?{operation_id:issue.operation_id,request_id:issue.previous_request_id,project_ref:issue.project_ref}:{operation_id:issue.operation_id,project_ref:issue.project_ref},data.session,binding.token);}
 catch(e){e.operation_id=issue.operation_id;throw e;}
 if(!f.ref(result.request_id)||result.project_ref!==issue.project_ref||result.binding_id!==binding.pair_id||
    (issue.previous_request_id&&result.predecessor_request_id!==issue.previous_request_id)||
    result.authorization_url!==data.origin+'/mentor/observation/'+encodeURIComponent(result.request_id))throw f.error('observation_response_invalid');
 const target=ACTIVE+'observation-issue-result-'+issue.operation_id+'.json';
 if(f.fs.existsSync(f.selected(project,target,{mustExist:false}))) {
  if(state(project,'observation-issue-result-'+issue.operation_id+'.json').request_id!==result.request_id)throw f.error('observation_issue_changed');
 } else write(project,'observation-issue-result-'+issue.operation_id+'.json',{request_id:result.request_id});
 let current;
 try{current=await request(data.origin,'observation/get',{request_id:result.request_id},data.session,binding.token);}
 catch(e){e.operation_id=issue.operation_id;throw e;}
 if(current.binding_id!==binding.pair_id||current.project_ref!==issue.project_ref||current.request_id!==result.request_id)throw f.error('observation_binding_mismatch');
 return {case_ref:issue.operation_id,request_id:result.request_id,consent_state:current.consent_state,authorization_url:result.authorization_url,
   next:current.consent_state==='pending'?'请本人打开事项页面，核对范围后选择允许或拒绝。':'请以本事项页面的当前状态为准。'};
}

let BUSY=false;
const FEEDBACK_PAUSED=true;
async function run(command,opts,env=process.env) {
  if (FEEDBACK_PAUSED) return {status:'unavailable',reason:'service_paused',network_requests:0};
 if(BUSY)throw f.error('observation_client_busy');
 BUSY=true;try{return await runExclusive(command,opts,env);}finally{BUSY=false;}
}

if(require.main===module){(async()=>{try{const {command,opts}=f.parse(process.argv.slice(2));console.log(JSON.stringify(await run(command,opts)));}catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}})();}
module.exports={run};
