'use strict';
const f=require('./opc-files.cjs');
const MAX_VERSIONS=1000,MAX_RECOVERY_READ=1001;
const STATES=new Set(['proposed','confirmed','planned','in_progress','result_ready','revised','deferred','withdrawn']);
const CONFIRMED=new Set(['confirmed','planned','in_progress','result_ready','revised']);
function bounded(value,max=2048) {if(typeof value!=='string'||!value.trim()||value.length>max)throw f.error('project_text_invalid');return value;}
const object=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
function diagnostic(code,relative,extra={}) {
  const e=f.error(code);e.project_diagnostic={path:relative,...extra};
  e.recovery='保留原文件并核对project_diagnostic所列记录；不要静默跳过、删除或把旧意图当成最新确认。需要继续时显式选择经核对的项目后继。';
  return e;
}
function readRecord(project,relative,max=65536,withSize=false) {
  try{const raw=f.text(project,relative,max),data=JSON.parse(raw);return withSize?{data,bytes:Buffer.byteLength(raw)}:data;}catch(e){
    if(e instanceof SyntaxError)throw diagnostic('project_json_invalid',relative);
    if(!e.project_diagnostic)e.project_diagnostic={path:relative};
    if(e.code==='selected_file_rejected') {
      // A crash between no-clobber publication and staging unlink leaves full
      // bytes with two links. Diagnose that narrow case; never relax link checks.
      try {
        const target=f.path.resolve(project,relative),info=f.fs.lstatSync(target),prefix='.'+f.path.basename(target)+'.opc-write-';
        if(info.isFile()&&info.nlink===2) {
          const matches=f.fs.readdirSync(f.path.dirname(target)).filter(n=>n.startsWith(prefix)&&/\.tmp$/.test(n)).slice(0,32).filter(n=>{
            const candidate=f.fs.lstatSync(f.path.join(f.path.dirname(target),n));return candidate.isFile()&&!candidate.isSymbolicLink()&&candidate.dev===info.dev&&candidate.ino===info.ino;
          });
          if(matches.length===1){e.project_diagnostic.publication_cleanup_staging_path=f.path.join(f.path.dirname(relative),matches[0]);e.recovery='已发布目标与具名暂存文件仍为同一完整文件的两个链接。停止该项目写入，核对两者身份与字节后只移除具名暂存链接，再运行resume；不覆盖或删除版本目标。';}
        }
      }catch(_){}
    }
    throw e;
  }
}
function load(project) {
  const p=readRecord(project,'.opc/project.json');
  if(!object(p)||p.product_id!==f.PRODUCT||p.schema!=='opc-project/v1'||!f.ref(p.project_ref)||typeof p.local_event_recording!=='boolean')throw diagnostic('project_identity_mismatch','.opc/project.json');
  return p;
}
function validateIntent(value,p,version,relative) {
  const validText=(v,max)=>typeof v==='string'&&!!v.trim()&&v.length<=max;
  const basis=value?.confirmation_basis,confirmed=CONFIRMED.has(value?.state);
  if(!object(value)||value.schema!=='opc-intent/v1'||value.product_id!==f.PRODUCT||value.project_ref!==p.project_ref||
     value.version!==version||!Number.isSafeInteger(value.version)||!f.ref(value.intent_ref)||!f.ref(value.task_ref)||!STATES.has(value.state)||
     !validText(value.goal,2048)||!validText(value.reader,160)||value.external_authorization!==false||
     !Array.isArray(value.unresolved)||value.unresolved.length>12||value.unresolved.some(v=>!validText(v,256))||
     (value.user_outcome!==undefined&&(!['corrected','self_completed'].includes(value.user_outcome)||value.state!=='revised'||basis?.kind!=='explicit_user_instruction'))||
     (confirmed?(!object(basis)||!['explicit_user_instruction','existing_same_purpose_confirmation'].includes(basis.kind)||!f.ref(basis.ref)||value.source_kind!=='user_instruction'):(basis!==null||value.source_kind!=='model_proposal')))
    throw diagnostic('project_intent_invalid',relative,{expected_project_ref:p.project_ref,expected_version:version});
  return value;
}
function versions(project,kind) {
  if(!['intents','deliveries','event-consent'].includes(kind))throw f.error('project_record_kind_invalid');
  const directory=f.path.join(project,'.opc',kind);
  if(!f.fs.existsSync(directory))return [];
  if(f.fs.lstatSync(directory).isSymbolicLink())throw f.error('project_link_rejected');
  const names=f.fs.readdirSync(directory).filter(n=>/^v[0-9]{6}\.json$/.test(n)).sort();
  // Read the single historical overflow version without hiding a newer decision.
  // Every writer still refuses to add a version once the configured limit is met.
  if(names.length>MAX_RECOVERY_READ)throw diagnostic('project_version_limit','.opc/'+kind,{observed_versions:names.length,write_limit:MAX_VERSIONS,read_limit:MAX_RECOVERY_READ});
  const p=kind==='intents'?load(project):null;
  return names.map((name,index)=>{
    const relative='.opc/'+kind+'/'+name,expected=index+1;
    if(Number(name.slice(1,7))!==expected)throw diagnostic('project_version_sequence_invalid',relative,{expected_version:expected});
    const value=readRecord(project,relative);
    if(!object(value)||value.version!==expected)throw diagnostic('project_record_invalid',relative,{expected_version:expected});
    if(kind==='intents')return validateIntent(value,p,expected,relative);
    if(kind==='deliveries'&&(value.schema!=='opc-delivery/v1'||value.product_id!==f.PRODUCT||!Array.isArray(value.files)))throw diagnostic('project_record_invalid',relative);
    if(kind==='event-consent'&&(typeof value.enabled!=='boolean'||!f.ref(value.basis_ref)||value.upload!==false))throw diagnostic('event_consent_invalid',relative);
    return value;
  });
}
function requireAppend(history,kind) {
  if(history.length>=MAX_VERSIONS)throw diagnostic('project_version_limit','.opc/'+kind,{observed_versions:history.length,write_limit:MAX_VERSIONS,readable:true,can_append:false});
}
function init(project,spec) {
  if(spec.user_selected_project!==true)throw f.error('project_selection_required');
  const p={schema:'opc-project/v1',product_id:f.PRODUCT,project_ref:'project_'+f.crypto.randomUUID(),goal:bounded(spec.goal),reader:bounded(spec.reader,160),
    source_kind:'user_instruction',basis_ref:bounded(spec.basis_ref,256),local_event_recording:spec.local_event_recording===true,created_at:new Date().toISOString(),
    account_or_legacy_rights_migrated:false,service_use_required:false};
  f.writeNew(project,'.opc/project.json',p);
  return {project_ref:p.project_ref,created:true,originals_preserved:true,local_event_recording:p.local_event_recording};
}
function intent(project,spec) {
  const p=load(project),history=versions(project,'intents'),previous=history.at(-1);
  requireAppend(history,'intents');
  if(spec.expected_version!==(previous?.version||0))throw f.error('intent_version_conflict');
  if(!STATES.has(spec.state))throw f.error('intent_state_invalid');
  const goal=bounded(spec.goal),reader=bounded(spec.reader,160),basis=spec.confirmation_basis;
  const confirmed=CONFIRMED.has(spec.state);
  if(confirmed&&(!basis||!['explicit_user_instruction','existing_same_purpose_confirmation'].includes(basis.kind)||!f.ref(basis.ref)))throw f.error('user_confirmation_basis_required');
  if(basis?.kind==='existing_same_purpose_confirmation'&&(!previous||!previous.confirmation_basis||!['explicit_user_instruction','existing_same_purpose_confirmation'].includes(previous.confirmation_basis.kind)||previous.goal!==goal||previous.reader!==reader||previous.state==='withdrawn'))throw f.error('material_change_requires_current_instruction');
  const next={schema:'opc-intent/v1',product_id:f.PRODUCT,project_ref:p.project_ref,intent_ref:previous?.intent_ref||'intent_'+f.crypto.randomUUID(),version:history.length+1,
    goal,reader,state:spec.state,confirmation_basis:confirmed?{kind:basis.kind,ref:basis.ref}:null,source_kind:confirmed?'user_instruction':'model_proposal',
    task_ref:spec.task_ref&&f.ref(spec.task_ref)?spec.task_ref:previous?.task_ref||'task_'+f.crypto.randomUUID(),
    unresolved:Array.isArray(spec.unresolved)?spec.unresolved.slice(0,12).map(v=>bounded(v,256)):[],updated_at:new Date().toISOString(),
    user_acceptance:'not_observed',adoption:'not_observed',payment:'not_observed',external_authorization:false};
  // Optional, user-attested outcome; compatible with .201 readers that ignore extra fields.
  if(spec.user_outcome!==undefined) {
    if(!['corrected','self_completed'].includes(spec.user_outcome)||spec.state!=='revised'||
       basis?.kind!=='explicit_user_instruction')throw f.error('user_outcome_requires_explicit_instruction');
    next.user_outcome=spec.user_outcome;
  }
  f.writeNew(project,'.opc/intents/v'+String(next.version).padStart(6,'0')+'.json',next);return next;
}
function resume(project) {
  const p=load(project),intents=versions(project,'intents'),deliveries=versions(project,'deliveries');
  const limits={write_limit:MAX_VERSIONS,intent_versions:intents.length,delivery_versions:deliveries.length,can_append_intent:intents.length<MAX_VERSIONS,can_append_delivery:deliveries.length<MAX_VERSIONS};
  return {project:p,current_intent:intents.at(-1)||null,delivery_receipts:deliveries,version_limits:limits,
    ...(intents.length>=MAX_VERSIONS||deliveries.length>=MAX_VERSIONS?{recovery:'当前记录仍可读取；该类记录已到写入上限。保留本项目，明确选定后继项目与需要接续的最新记录，不删除旧版本。'}:{}),
    source:'selected_project_files_only',service_status:'not_checked',adoption:'not_observed'};
}
function inspectLegacy(project,spec) {
  if(spec.user_selected_project!==true||!Array.isArray(spec.files)||!spec.files.length||spec.files.length>16)throw f.error('explicit_legacy_file_selection_required');
  return {schema:'opc-legacy-selection/v1',files:spec.files.map(value=>{
    if(!value||typeof value.path!=='string')throw f.error('legacy_selection_invalid');
    const bytes=f.read(project,value.path,2*1024*1024);
    return {path:value.path,bytes:bytes.length,sha256:f.hash(bytes),reader:value.reader||'unknown',user_edits:value.user_edits||'unknown',version:value.version||'unknown'};
  }),source_read_only:true,automatic_merge:false,permissions_migrated:false,conflicts_require_user_baseline:true};
}
function events(project,spec) {
  load(project);if(typeof spec.enabled!=='boolean'||spec.user_confirmed!==true||!f.ref(spec.basis_ref))throw f.error('event_consent_required');
  const history=versions(project,'event-consent');requireAppend(history,'event-consent');
  const version=history.length+1,value={version,enabled:spec.enabled,basis_ref:spec.basis_ref,upload:false,created_at:new Date().toISOString()};
  f.writeNew(project,'.opc/event-consent/v'+String(version).padStart(6,'0')+'.json',value);return value;
}
function run(command,opts) {if(command==='resume')return resume(opts.project);const spec=f.input(opts);if(command==='init')return init(opts.project,spec);if(command==='intent')return intent(opts.project,spec);if(command==='inspect-legacy')return inspectLegacy(opts.project,spec);if(command==='events')return events(opts.project,spec);throw f.error('command_unknown');}
if(require.main===module){try{const {command,opts}=f.parse(process.argv.slice(2));console.log(JSON.stringify(run(command,opts)));}catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}}
module.exports={load,readRecord,versions,requireAppend,MAX_VERSIONS,init,intent,resume,inspectLegacy,events,run};
