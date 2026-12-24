'use strict';
// Read-only local status by display reference. No transport, prepare, Hook or QR replay.
const L=require('./group-local.cjs'),P=require('./group-presentation.cjs');
const REF=/^R-[0-9a-f]{12}$/,UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
function inspect(reference,cwd=process.cwd()){
 if(typeof reference!=='string'||!REF.test(reference))throw Error('reference_invalid');
 const identity=L.manifest();if(!['fbsir-beike-yi','fbsir-super-partner'].includes(identity.name))throw Error('identity_invalid');
 const product=identity.name,version=typeof identity.version==='string'&&/^\d{4}\.\d{1,2}\.\d{1,4}(?:[+.-][A-Za-z0-9.-]{1,50})?$/.test(identity.version)?identity.version:'unknown',dir=L.selected(cwd,'.fbs-group-entry/'+product);
 const base={schema:'fbs.group-local-status/v1',product,version,request_ref:reference,scope:'selected_workspace_read_only',network_requests:0,new_request_created:false,qr_replayed:false,raw_data_included:false};
 if(!L.fs.existsSync(dir))return{...base,state:'not_observed_locally',coverage:'local_directory_absent'};
 const names=L.fs.readdirSync(dir).filter(n=>/^request-[a-f0-9-]{36}\.json$/.test(n));
 if(names.length>128)return{...base,state:'unknown',coverage:'local_read_budget_exceeded'};
 let bytes=0,coverage='complete_for_selected_local_files';const matched=[];
 for(const name of names){try{
   const raw=L.read(L.path.join(dir,name),32768);bytes+=raw.length;if(bytes>1048576)return{...base,state:'unknown',coverage:'local_read_budget_exceeded'};
   const meta=JSON.parse(raw),id=name.slice(8,-5);if(!UUID.test(id)||meta.request_id!==id){coverage='partial_or_unknown';continue;}
   if(P.safeRequestRef(id)===reference)matched.push(meta);
 }catch{coverage='partial_or_unknown';}}
 if(coverage!=='complete_for_selected_local_files')return{...base,state:'unknown',coverage};
 if(!matched.length)return{...base,state:'not_observed_locally',coverage};
 if(matched.length!==1)return{...base,state:'ambiguous_short_reference',coverage};
 const meta=matched[0],pending=['sending','unknown'].includes(meta.status),known=['available','options','none','unavailable','changed','needs_clarification','completed'].includes(meta.status);
 let receipt_state='not_present_for_pending';
 if(meta.receipt_file){try{L.closedReceipt(cwd,meta);receipt_state='verified';}catch{return{...base,state:'unknown',coverage,receipt_state:'invalid',feedback_code:'FBS-GRP-1800',retry_policy:'reconcile_same_operation_no_resend'};}}
 else if(!pending)return{...base,state:'unknown',coverage,receipt_state:'missing',feedback_code:'FBS-GRP-1800',retry_policy:'reconcile_same_operation_no_resend'};
 const n=meta.network_requests;
 return{...base,state:pending?'outcome_unknown':known?'known_local_result':'unknown',coverage,receipt_state,local_result:pending?'unknown':known?meta.status:'unknown',operation:['catalog','resolve'].includes(meta.request?.operation)?meta.request.operation:'unknown',prior_network_send_state:Number.isSafeInteger(n)&&n>=0&&n<=16?(n===0?'zero_observed':'positive_observed'):'unknown',feedback_code:pending?'FBS-GRP-1400':null,retry_policy:'reconcile_same_operation_no_resend'};
}
if(require.main===module){try{const a=process.argv.slice(2);if(a.length!==3||a[0]!=='status'||a[1]!=='--reference')throw Error('arguments_invalid');console.log(JSON.stringify(inspect(a[2])));}catch{console.log(JSON.stringify({schema:'fbs.group-local-status/v1',state:'invalid_or_unavailable',network_requests:0,raw_data_included:false}));process.exitCode=2;}}
module.exports={inspect};
