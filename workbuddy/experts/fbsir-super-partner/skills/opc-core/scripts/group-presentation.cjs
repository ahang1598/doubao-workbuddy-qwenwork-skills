'use strict';
// Approved semantic/condition literals only. Remote prose never becomes presentation.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const V2=require('./group-v2.cjs');
const fail=code=>{throw Object.assign(Error(code),{code,group_guard:true});};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const AUTHORITY='https://api2.u3w.com';
const APPROVED=Object.freeze([
 Object.freeze({product:'fbsir-beike-yi',scenario:'venture-validation',intent:'need_support',role:'mentor',stage:'validation',route_id:'e35-mentor-validation-support',group_style:'mentor-validation-support',scene_id:'knowledge-sample-review',
  conditions:'仅限导师创业验证支持，项目阶段为validation；其他场景或阶段暂不提供入口。本人自愿选择入群，具体人工帮助另行确认范围和时间；仍须通过当前许可、容量和复核检查。',
  purpose:'导师的创业验证支持入口（验证阶段）',display_conditions:'仅限导师的创业验证支持；其他用途或阶段暂不提供入口。本人自愿选择入群，具体人工帮助另行确认范围和时间。入口仍受当前许可、容量和复核约束。'}),
 Object.freeze({product:'fbsir-super-partner',scenario:'knowledge-delivery',intent:'need_support',role:'founder',stage:'delivery',route_id:'e35-founder-delivery-support',group_style:'founder-delivery-support',scene_id:'knowledge-sample-review',catalog_scene_id:'founder-delivery-track',
  conditions:'仅限创业者知识交付支持，项目阶段为delivery；其他场景或阶段暂不提供入口。本人自愿选择入群，具体人工帮助另行确认范围和时间；仍须通过当前许可、容量和复核检查。',
  purpose:'创业者的知识交付支持入口（交付阶段）',display_conditions:'仅限创业者的知识交付支持；其他用途或阶段暂不提供入口。本人自愿选择入群，具体人工帮助另行确认范围和时间。入口仍受当前许可、容量和复核约束。'})
]);
function tuple(t){return APPROVED.find(r=>t.consumer_product===r.product&&t.scenario_id===r.scenario&&t.intent_kind===r.intent&&t.participant_role===r.role&&t.project_stage_state==='known'&&t.project_stage_value===r.stage)||null;}
function route(t,r,e){const a=tuple(t);if(!a||r?.route_id!==a.route_id||r.group_style!==a.group_style||r.entry_conditions!==a.conditions||e?.scene_id!==a.scene_id||e.audience!==a.role)fail('approved_route_changed');return a;}
function catalogSelector(t){const own=APPROVED.filter(r=>r.product===t.consumer_product);return(t.scenario_id==='unknown'||own.some(r=>r.scenario===t.scenario_id))&&(t.project_stage_state==='unknown'||own.some(r=>r.stage===t.project_stage_value));}
function sameSemantic(a,b){const keys=['consumer_product','consumer_version','scenario_id','intent_kind','participant_role','project_stage_state','project_stage_value'];return keys.every(k=>a?.[k]===b?.[k]);}
const pick=(o,keys)=>Object.fromEntries(keys.filter(k=>o?.[k]!==undefined).map(k=>[k,o[k]]));
function machineReceipt(result,prepared){
 if(result.named_selection && prepared.typed.schema==='fbs.group-entry-intent/v1'){
   const selection=result.named_selection;
   if(!sameSemantic(selection.typed,prepared.typed) || selection.typed.request_id!==prepared.typed.request_id ||
      selection.typed.operation!=='resolve' || selection.typed.schema!=='fbs.group-entry-intent/v2')fail('named_selection_mismatch');
   return machineReceipt(result,{typed:selection.typed,selected_option:selection.option});
 }
 const base={schema:'fbs.group-machine-receipt/v1',request:prepared.typed,result_status:result.status,network_requests:result.network_requests||0,observed_at:new Date().toISOString(),scan_observed:false,admission_observed:false,display_observed:false,...feedbackContext(result)};
 if(result.named_catalog)base.named_catalog=pick(result.named_catalog,['request_id','status','complete','page_count','network_requests','revision','selected']);
 if(prepared.typed.schema==='fbs.group-entry-intent/v2'){
  if(result.catalog_revision)base.catalog_revision=result.catalog_revision;
  if(prepared.typed.operation==='catalog' && result.schema==='fbs.group-entry-result/v2') {
    if(Number.isInteger(result.catalog_http_status) && result.catalog_http_status>=100 && result.catalog_http_status<=599) base.catalog_http_status=result.catalog_http_status;
    else if(result.catalog_no_reply===true && result.network_requests===1) base.catalog_no_reply=true;
  }
  if(prepared.typed.scenario_id === 'manufacturing-trial' && result.manufacturing_supply) {
    base.manufacturing_supply = result.manufacturing_supply;
  }
  if(result.status==='none'&&['confirmed_none','unconfirmed'].includes(result.supply_status))base.supply_status=result.supply_status;
  if(prepared.typed.operation==='catalog'){base.catalog_complete=result.catalog_complete===true&&(result.status==='options'||result.status==='none'&&prepared.typed.scenario_id==='manufacturing-trial');base.page_count=result.page_count||0;base.options=base.catalog_complete?(result.options||[]).map(V2.option):[];}
  if(result.status==='available'){const o=V2.option(prepared.selected_option);if(result.selected_option?.route_id!==o.route_id)fail('v2_selected_option_changed');base.selected_option=o;base.policy_revision=result.policy_revision;base.route=result.route;base.entry=pick(result.entry,['schema','authority_product','authority_version','consumer_product','consumer_version','scene_id','intent_kind','audience','status','source_version','valid_until','manual_review_until','qr_expiry_known','qr_expires_at','capacity_state','permission_version','slot_version','rule_version','capacity_version','title']);base.local_image=pick(result.local_image,['path','sha256','bytes','mime','width','height','decoder']);}
  return base;
 }

 if(result.policy_revision)base.policy_revision=result.policy_revision;
 if(result.status==='available'){
  route(prepared.typed,result.route,result.entry);
  base.route=pick(result.route,['route_id','group_style']);
  base.entry=pick(result.entry,['schema','authority_product','authority_version','consumer_product','consumer_version','scene_id','intent_kind','audience','status','source_version','valid_until','manual_review_until','qr_expiry_known','qr_expires_at','capacity_state','permission_version','slot_version','rule_version','capacity_version','title']);
  base.local_image=pick(result.local_image,['path','sha256','bytes','mime','width','height','decoder']);
 }
 if(prepared.typed.operation==='catalog'){
  base.catalog_complete=result.catalog_complete===true;base.page_count=result.page_count||0;
  base.options=base.catalog_complete?(result.options||[]).map(o=>({scenario_id:o.scenario_id,intent_kind:o.intent_kind,participant_role:o.participant_role,stage_policy:pick(o.stage_policy,['policy_id','version','mode','values']),group_style:o.group_style,state:o.state})):[];
 }
 return base;
}
function saveReceipt(receipt,cwd,L){const dir=L.stateDir(cwd),file=path.join(dir,'receipt-'+crypto.randomUUID()+'.json'),bytes=Buffer.from(JSON.stringify(receipt)+'\n');if(bytes.length>32768)fail('receipt_oversize');const fd=fs.openSync(file,'wx',0o600);try{fs.writeFileSync(fd,bytes);fs.fsyncSync(fd);}finally{fs.closeSync(fd);}const actual=L.read(file,32768);if(actual.length!==bytes.length||sha(actual)!==sha(bytes))fail('receipt_readback_failed');const data=JSON.parse(actual);if(data.schema!==receipt.schema||data.request.request_id!==receipt.request.request_id)fail('receipt_readback_failed');return{path:file,sha256:sha(actual)};}
function dateText(seconds){const date=new Date(seconds*1000);if(!Number.isFinite(date.getTime()))fail('display_time_invalid');const parts=Object.fromEntries(new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(date).filter(p=>p.type!=='literal').map(p=>[p.type,p.value]));return`${parts.year}年${parts.month}月${parts.day}日 ${parts.hour}:${parts.minute}（北京时间）`;}
function markdownPath(file){if(typeof file!=='string'||!path.isAbsolute(file)||/^(?:\\\\|\/\/|[a-z][a-z0-9+.-]*:\/\/)/i.test(file)||/[<>\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(file))fail('display_path_invalid');return file.replace(/\\/g,'/').split('/').map((part,index)=>index===0&&/^[A-Za-z]:$/.test(part)?part:encodeURIComponent(part).replace(/[!'()*]/g,c=>'%'+c.charCodeAt(0).toString(16).toUpperCase())).join('/');}
// Feedback is local metadata. It never grants permission or changes service requests.
const PAUSED_TEXT='这项服务当前不可用。可以继续本地工作。';
const FEEDBACK = Object.freeze(Object.fromEntries(Object.entries({
 incomplete:['1000','error','unknown'],
 not_called:['1001','error','not_started'],
 host_blocked:['1002','error','host'],
 platform_unavailable:['1003','error','runtime'],
 runtime_unavailable:['1004','error','runtime'],
 prepare_failed:['1100','error','prepare'],
 input_invalid:['1101','error','prepare'],
 input_unavailable:['1102','error','prepare'],
 hook_result_missing:['1200','error','hook'],
 pre_send_rejected:['1300','error','binding'],
 source_binding_failed:['1301','error','binding'],
 call_binding_failed:['1302','error','binding'],
 selection_stale:['1303','error','selection'],
 outcome_unknown:['1400','unknown','transport'],
 http_rejected:['1500','error','transport'],
 contract_rejected:['1501','error','contract'],
 image_rejected:['1600','error','image'],
 image_format_unsupported:['1601','error','image'],
 presentation_not_adopted:['1700','error','presentation'],
 receipt_failed:['1800','error','receipt'],
 no_match:['2001','business','business'],
 needs_clarification:['2002','business','business'],
 resource_unavailable:['2003','business','business'],
 changed:['2004','business','business'],
 completed:['2005','business','business'],
 web_handoff:['1006','handoff','channel']
}).map(([key,[suffix,kind,phase]])=>[key,Object.freeze({code:'FBS-GRP-'+suffix,kind,phase,markdown:PAUSED_TEXT,next_action:'可以继续本地工作。'})])));
const SERVICE_REASONS=Object.freeze({
 group_type_unverified:'resource_unavailable',no_published_match:'resource_unavailable',current_resource_unavailable:'resource_unavailable',
 selected_route_unavailable:'resource_unavailable',selected_resource_unavailable:'resource_unavailable',
 selected_route_mismatch:'changed',policy_changed_during_read:'changed',policy_revision_changed:'changed',
 catalog_changed_during_read:'changed',catalog_revision_changed:'changed',
 multiple_routes_match:'needs_clarification',catalog_display_ambiguous:'contract_rejected',
 catalog_size_limit:'contract_rejected',response_size_limit:'contract_rejected'
});
const LOCAL_REASONS=Object.freeze(Object.fromEntries([
 ['group_type_unverified','resource_unavailable'],['qr_not_detected','image_rejected'],['qr_decoder_failed','image_rejected'],
 ['group_platform_not_validated','platform_unavailable'],
 ...['group_node_unsupported','group_fetch_unavailable'].map(k=>[k,'runtime_unavailable']),
 ['jpeg_decoder_unavailable','image_format_unsupported'],
 ...['input_schema_invalid','input_json_invalid','intent_revision_must_be_one','request_id_invalid','intent_incomplete','intent_invalid','stage_invalid','policy_invalid','synthetic_input_forbidden','v2_input_schema_invalid'].map(k=>[k,'input_invalid']),
 ...['input_file_unavailable','local_file_invalid','outside_workspace','symlink_rejected','path_type_invalid'].map(k=>[k,'input_unavailable']),
 ...['helper_path_not_owned','fixed_interpreter_mismatch','absolute_paths_required','noncanonical_path','closed_argv_required','loaded_local_drift','definition_dependency_mismatch','package_identity_mismatch','package_closure_drift','package_closure_oversize','package_symlink_rejected'].map(k=>[k,'source_binding_failed']),
 ...['host_binding_missing','call_binding_missing','call_binding_mismatch','prepare_binding_invalid','request_restore_context_missing','request_restore_not_local_session','request_restore_semantic_mismatch','request_restore_invalid','v2_restore_binding_invalid','expected_policy_untrusted','session_inactive'].map(k=>[k,'call_binding_failed']),
 ...['v2_selection_stale','v2_selection_consumed','v2_catalog_untrusted'].map(k=>[k,'selection_stale']),
 ...['receipt_oversize','receipt_readback_failed','local_receipt_missing','local_receipt_invalid','local_receipt_changed','local_record_failed'].map(k=>[k,'receipt_failed']),
 ...['http_response_invalid','v2_http_invalid'].map(k=>[k,'http_rejected']),
 ...['approved_route_changed','expected_policy_mismatch','entry_expired_or_changed','display_not_current','catalog_policy_drift','v2_catalog_drift','v2_route_changed','intent_changed','intent_mutated'].map(k=>[k,'changed']),
 ...['image_url_binding_invalid','image_mime_invalid','image_hash_mismatch','artifact_readback_failed','image_magic_invalid','jpeg_decode_invalid','display_path_invalid','display_image_changed','png_truncated','png_crc_invalid','png_header_invalid','png_palette_invalid','png_end_invalid','png_unknown_critical_chunk','png_structure_invalid','png_decoder_unsupported','png_decode_invalid','png_filter_invalid','png_palette_index_invalid','v2_qr_invalid','v2_image_url_invalid','v2_image_hash_invalid','v2_image_readback_invalid'].map(k=>[k,'image_rejected']),
 ...['response_binding_invalid','response_unknown_fields','available_response_invalid','resolve_options_invalid','reason_code_invalid','catalog_page_schema_invalid','catalog_page_invalid','catalog_cursor_invalid','catalog_duplicate_option','catalog_incomplete','catalog_display_ambiguous','entry_binding_invalid','entry_urls_invalid','entry_invalid','metadata_mime_invalid','body_oversize','body_missing','v2_response_binding_invalid','v2_response_state_invalid','v2_reason_invalid','v2_catalog_error_invalid','v2_catalog_incomplete','v2_catalog_page_invalid','v2_catalog_order_invalid','v2_catalog_oversize','v2_catalog_cursor_invalid','v2_option_invalid','v2_stage_policy_invalid','v2_entry_invalid','v2_entry_urls_invalid','v2_body_oversize','v2_body_missing','v2_mime_invalid'].map(k=>[k,'contract_rejected'])
]));
function safeRequestRef(id){
 if(typeof id!=='string'||! /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id))return undefined;
 return 'R-'+sha('fbs.group-feedback/v1\0'+id).slice(0,12);
}
function feedbackContext(result){
 const local=['fbs.group-entry-result/v1','fbs.group-entry-result/v2'].includes(result?.schema),service=['fbs.group-entry-response/v1','fbs.group-entry-response/v2'].includes(result?.schema);
 const reason=local&&/^http_[3-5][0-9]{2}$/.test(result.reason_code||'')?'http_response_invalid':result?.reason_code,whitelist=local?LOCAL_REASONS:service?SERVICE_REASONS:{};
 return {...local?{feedback_source:'local_guard'}:service?{feedback_source:'service'}:{},...typeof reason==='string'&&Object.hasOwn(whitelist,reason)?{reason_code:reason}:{}};
}
function localFailureContext(error,phase='prepare',network_requests=null){
 const reason=error?.group_guard&&Object.hasOwn(LOCAL_REASONS,error.code)?error.code:phase==='receipt'?'local_record_failed':error instanceof SyntaxError?'input_json_invalid':['ENOENT','EACCES','EPERM'].includes(error?.code)?'input_file_unavailable':undefined;
 return {feedback_source:'local_guard',observed_stage:['runtime','prepare','binding','transport','receipt','image','presentation'].includes(phase)?phase:'unknown',...reason?{reason_code:reason}:{observation:phase==='prepare'?'prepare_failed':'pre_send_rejected'},network_requests:Number.isSafeInteger(network_requests)&&network_requests>=0&&network_requests<=16?network_requests:undefined};
}
function feedbackFor(status,context={}){
 if(['available','display_ready','options'].includes(status))return null;
 let key='incomplete',basis='unknown';
 if(status==='handoff'){key='web_handoff';basis=context.handoff_reason==='explicit_web_request'?'explicit_user_web_request':'local_execution_capability_unavailable';}
 else if(status==='unknown'){key='outcome_unknown';basis='outcome_unknown';}
 else if(['local_guard','local_display'].includes(context.feedback_source)&&Object.hasOwn(LOCAL_REASONS,context.reason_code)){key=LOCAL_REASONS[context.reason_code];basis='whitelisted_local_reason';}
 else if(['not_called','host_blocked','platform_unavailable','runtime_unavailable','image_format_unsupported','prepare_failed','hook_result_missing','presentation_not_adopted'].includes(context.observation)){key=context.observation;basis='explicit_local_observation';}
 else if(status==='none'){key='no_match';basis='result_status';}
 else if(status==='needs_clarification'){key='needs_clarification';basis='result_status';}
 else if(status==='completed'){key='completed';basis='result_status';}
 else if(status==='changed'){key='changed';basis='result_status';}
 else if(context.feedback_source==='service'&&Object.hasOwn(SERVICE_REASONS,context.reason_code)){key=SERVICE_REASONS[context.reason_code];basis='whitelisted_service_reason';}
 else if((context.observation==='pre_send_rejected'||context.feedback_source==='local_guard')&&context.network_requests===0){key='pre_send_rejected';basis='zero_sends_observed';}
 const item=FEEDBACK[key],ref=safeRequestRef(context.request_id);
 return {schema:'fbs.group-feedback/v2',code:item.code,kind:item.kind,phase:item.phase,evidence_basis:basis,retry_policy:status==='unknown'||key==='receipt_failed'?'reconcile_same_operation_no_resend':'no_automatic_retry',...ref?{request_ref:ref}:{}};
}
function diagnosticSummary(feedback,context){
 let product='unknown',version='unknown';
 try{const raw=require('node:fs').readFileSync(path.resolve(__dirname,'../../../.codebuddy-plugin/plugin.json'));if(raw.length<=16384){const m=JSON.parse(raw);if(['fbsir-beike-yi','fbsir-super-partner'].includes(m.name))product=m.name;if(typeof m.version==='string'&&/^\d{4}\.\d{1,2}\.\d{1,4}(?:[+.-][A-Za-z0-9.-]{1,50})?$/.test(m.version))version=m.version;}}catch{}
 const local=['local_guard','local_display'].includes(context.feedback_source),service=context.feedback_source==='service',reasons=local?LOCAL_REASONS:service?SERVICE_REASONS:{},n=context.network_requests;
 const executionPlatform=['win32','darwin','linux'].includes(process.platform)?process.platform:'other';
 return {schema:'fbs.group-diagnostic/v1',product,version,platform:executionPlatform,platform_scope:'execution_platform_alias',execution_platform:executionPlatform,client_platform:null,client_platform_source:'not_collected',node_major:Number(process.versions.node.split('.')[0])||null,host_version:null,model_id:null,feedback_code:feedback.code,phase:feedback.phase,observed_stage:['runtime','prepare','binding','transport','receipt','image','presentation','channel'].includes(context.observed_stage)?context.observed_stage:'unknown',evidence_basis:feedback.evidence_basis,reason_code:Object.hasOwn(reasons,context.reason_code)?context.reason_code:'unknown',network_send_state:Number.isSafeInteger(n)&&n>=0&&n<=16?(n===0?'zero_observed':'positive_observed'):'unknown',retry_policy:feedback.retry_policy,...feedback.request_ref?{request_ref:feedback.request_ref}:{},observed_at_utc:new Date().toISOString(),scope:'local_current_operation',raw_data_included:false};
}
function message(status,context={}){
 const safeStatus=['unknown','changed','needs_clarification','unavailable','none','completed'].includes(status)?status:'unavailable',feedback=feedbackFor(safeStatus,context);
 // Keep detailed codes in structured diagnostics; the ordinary reply is for the user.
 return {schema:'fbs.group-presentation/v1',status:'unavailable',reason_code:'service_paused',native_work_available:true,display_ready:false,feedback,diagnostic_summary:diagnosticSummary(feedback,context),markdown:PAUSED_TEXT};
}

const WEB_HANDOFF=Object.freeze({'fbsir-beike-yi':true,'fbsir-super-partner':true});
const HANDOFF_REASONS=Object.freeze(['no_local_helper','local_runtime_blocked','local_platform_not_validated','explicit_web_request']);
function channelHandoff(product,reason='local_runtime_blocked'){
 if(!Object.hasOwn(WEB_HANDOFF,product)||!HANDOFF_REASONS.includes(reason))fail('handoff_request_invalid');
 let manifest;try{manifest=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../../../.codebuddy-plugin/plugin.json')));}catch{fail('handoff_identity_invalid');}
 if(manifest.name!==product||manifest.version!=='2026.12.1709')fail('handoff_identity_invalid');
 return {...message('unavailable',{feedback_source:'local_guard',observed_stage:'channel',network_requests:0}),network_requests:0,automatic_request_performed:false};
}

function withDiagnosticSource(result,fingerprint){
 if(result?.schema!=='fbs.group-presentation/v1'||result.diagnostic_summary?.schema!=='fbs.group-diagnostic/v1')return result;
 const valid=typeof fingerprint==='string'&&/^[a-f0-9]{64}$/.test(fingerprint);
 return {...result,diagnostic_summary:{...result.diagnostic_summary,source_fingerprint:valid?fingerprint:null,source_fingerprint_scope:valid?'group_executable_closure':'unknown'}};
}

function receiptContext(receipt){return {feedback_source:receipt.feedback_source,reason_code:receipt.reason_code,
 network_requests:receipt.network_requests,request_id:receipt.request?.request_id};}

// A past receipt can identify a record. It cannot re-open a listing, image or handoff.
function present(receipt){
 const context=receiptContext(receipt||{});
 return message(receipt?.result_status,context);
}
function supplyNone(receipt){return present(receipt);}
module.exports={supplyNone,AUTHORITY,APPROVED,tuple,route,catalogSelector,sameSemantic,machineReceipt,saveReceipt,present,message,markdownPath,FEEDBACK,feedbackFor,feedbackContext,safeRequestRef,localFailureContext,diagnosticSummary,channelHandoff,withDiagnosticSource};
