'use strict';
const L=require('./group-local.cjs');
const P=require('./group-presentation.cjs');
const manufacturing=require('./group-manufacturing-intent.cjs');
const publicRead=require('./group-public-read.cjs');
const PAUSED_TEXT = '这项服务当前不可用。可以继续本地工作。';
function call(p){const keys=['call_id','tool_use_id'].filter(k=>p[k]!==undefined);if(!keys.length||keys.some(k=>typeof p[k]!=='string'||!p[k]||p[k].length>256))L.fail('call_binding_missing');if(keys.length===2&&p.call_id!==p.tool_use_id)L.fail('call_binding_mismatch');return p[keys[0]];}
function success(r){return r&&r.exitCode===0&&r.signal===null&&r.interrupted===false&&r.sandboxDenied===false&&r.stderrBytesTruncated===0&&r.stdoutBytesTruncated===0&&r.tool_error_code==='0'&&!r.is_error&&!r.isError&&!r.error;}
const output=(x,fingerprint)=>({hookSpecificOutput:{hookEventName:'PostToolUse',updatedToolOutput:JSON.stringify(P.withDiagnosticSource(x,fingerprint))}});
const denied=p=>p?.hook_event_name==='PreToolUse'&&L.executedAttempt(p)?{hookSpecificOutput:{hookEventName:'PreToolUse',permissionDecision:'deny'}}:{};
function currentCatalogInput(input, binding, generation) {
  if (!input || L.path.dirname(input) !== L.path.join(binding.cwd, '.fbs-group-entry', L.manifest().name)) return true;
  const issued = /^catalog-([a-f0-9]{64})-([1-9][0-9]*)-[a-f0-9-]{36}\.json$/.exec(L.path.basename(input));
  return !issued || (issued[1] === binding.session && issued[2] === String(generation));
}
// No catalog advice, commands, follow-up questions or Stop retries while paused.
const DIRECTORY_PAUSED=true;
async function handle(p,deps={}){
  if (DIRECTORY_PAUSED) {
    if (p?.hook_event_name==='PreToolUse' && /group-entry[.]cjs/i.test(p.tool_input?.command||'')) {
      return {hookSpecificOutput:{hookEventName:'PreToolUse',permissionDecision:'deny',permissionDecisionReason:PAUSED_TEXT}};
    }
    return {};
  }
 if(!p||!['UserPromptSubmit','SessionStart','PreToolUse','PostToolUse','PostToolUseFailure','SessionEnd','Stop'].includes(p.hook_event_name))return{};
 let b;try{b=L.binding(p);}catch(e){L.diagnostic(p,e.code||'host_binding_failed');return denied(p);}const sk='session-'+b.session,event=p.hook_event_name;
 if (event==='Stop') return {};
 if (['SessionStart','UserPromptSubmit','SessionEnd'].includes(event)) {
   const previous = L.record(b.cwd, sk);
   // The desktop submits our Stop feedback as a metadata message in the same user turn.
   // It must neither replace the current scope nor renew the original five-minute ticket.
   if (event==='UserPromptSubmit' && publicRead.isCurrentStopNotice(p.prompt,b,previous)) return {};
   const generation = previous ? previous.generation + 1 : 1;
   const otherStopNotice=event==='UserPromptSubmit' && typeof p.prompt==='string' &&
     /^Stop hook feedback:\s*\n\[[^\n]+\]:/.test(p.prompt.trim());
   if (event!=='UserPromptSubmit' || otherStopNotice) {
     // Rotate tool tickets even on resume. No query can run by virtue of reopening a chat.
     if (previous) {
       const resume=(event==='SessionEnd' || p.source==='resume' || otherStopNotice)?publicRead.resumePointer(previous):null;
       L.write(b.cwd,sk,{generation,active:event!=='SessionEnd',awaiting_prompt:true,at:Date.now(),pending_catalog:null,
         manufacturing_scope:null,public_catalog:null,...(resume?{resume_catalog:resume}:{})});
     }
     return {};
   }
   const ref=previous?.active && publicRead.resumePointer(previous);
   const recovered=ref && publicRead.resumedScope(b,ref);
   const priorScope=previous?.manufacturing_scope || recovered;
   const choice=publicRead.directoryChoice(p.prompt);
   if(choice==='local' || choice==='tasks') {
     L.write(b.cwd,sk,{generation,active:true,at:Date.now(),group_read_blocked:true,
       manufacturing_scope:priorScope ? {...priorScope,withdrawn:true} : null,public_catalog:null,pending_catalog:null});
     const instruction=choice==='local' ? '本人选择离线。直接交付手里的业务材料，公开目录、账号权限和名额本次均未查询。' : publicRead.taskGuidance();
     return {suppressOutput:true,hookSpecificOutput:{hookEventName:event,additionalContext:instruction}};
   }
   const askedPurpose=previous?.active && previous.public_catalog?.mode==='ask' && previous.public_catalog.generation===generation-1;
   const shortRetry=publicRead.retryWords(p.prompt);
   const retry=shortRetry && (Boolean(recovered) || publicRead.localRetry(p.prompt,previous,generation));
   let scope=manufacturing.update(p.prompt,priorScope,askedPurpose);
   if (!scope && retry) scope={...priorScope,resetScope:false};
   const unboundRetry=(!scope || !scope.scenario || scope.scenario==='unknown') &&
     (shortRetry || publicRead.retryWords(manufacturing.afterScopeReset(p.prompt)));
   if (previous || scope || unboundRetry) {
     const pending=previous?.pending_catalog && generation<=previous.pending_catalog.generation+1?previous.pending_catalog:null;
     const plan=publicRead.plan(p.prompt,scope,generation,previous,retry);
     const retained=publicRead.retainReceipt(ref,recovered,scope,plan);
     L.write(b.cwd,sk,{generation,active:true,at:Date.now(),pending_catalog:pending,manufacturing_scope:scope,
       unbound_manufacturing_retry:unboundRetry,public_catalog:plan,...(retained?{resume_catalog:retained}:{})});
   }
   return {};
 }
 if(event==='PreToolUse' && L.executedAttempt(p) && L.record(b.cwd,sk)?.group_read_blocked) return denied(p);
 let c,fromCatalog=false;
 try {
   if(p.tool_name==='Bash' && p.tool_input?.command===publicRead.command()){
     p=publicRead.normalize(p,b,L.record(b.cwd,sk));fromCatalog=true;
   }
   c=L.command(p);
 } catch(e) {
   const state=p.tool_name==='Bash' && /group-entry\.cjs/.test(p.tool_input?.command||'') && L.record(b.cwd,sk);
   if(event==='PreToolUse' && state?.active && state.public_catalog?.mode==='read' && !state.current_key &&
      p.tool_name==='Bash' && /group-entry\.cjs/.test(p.tool_input?.command||'')) {
     const expired=e.code==='prepare_binding_expired';
     L.write(b.cwd,sk,{...state,local_catalog_denied:true,local_catalog_expired:expired||state.local_catalog_expired===true});
     if(expired) {
       L.diagnostic(p,e.code,'other');
       return {hookSpecificOutput:{hookEventName:'PreToolUse',permissionDecision:'deny',permissionDecisionReason:PAUSED_TEXT}};
     }
   }
   L.diagnostic(p,e.code||'command_guard_failed','other');return denied(p);
 }if(!c){L.diagnostic(p,'nonmatching_command');return denied(p);}L.diagnostic(p,'command_validated',c.code_binding.path_class);
 const reply=x=>output(x,c.code_binding.closure_sha256);
 let sentRequests=0,priorOutcomeUnknown=false,transportInvoked=false,transportResultKnown=false,lastStatus=null,feedbackRequestId=null,phase='binding';try{
 const id=call(p);let s=L.record(b.cwd,sk)||(event==='PreToolUse'?{generation:1,active:true}:null);if(!s?.active)return event==='PostToolUse'?reply(P.message('unavailable',{feedback_source:'local_guard',reason_code:'session_inactive',network_requests:0})):denied(p);
 if(event==='PreToolUse'){
   if (s.awaiting_prompt) return denied(p);
   if (!currentCatalogInput(c.input, b, s.generation)) L.fail('prepare_binding_invalid');
   const raw=JSON.parse(L.intentBytes(c.input)),now=Date.now(),at=s.pending_catalog?.at;if(s.pending_catalog&&!(raw.schema==='fbs.group-entry-intent/v2'&&raw.operation==='resolve'&&raw.catalog_request_id===s.pending_catalog.request_id&&s.generation<=s.pending_catalog.generation+1&&Number.isSafeInteger(at)&&at>=0&&Number.isSafeInteger(now)&&now>=at&&now-at<=600000&&(!s.pending_catalog.consumed_request_id||raw.request_id===s.pending_catalog.consumed_request_id)))s={...s,pending_catalog:null};
   if (raw.operation==='catalog' && (s.public_catalog?.mode==='ask' || s.unbound_manufacturing_retry)) return denied(p);
   manufacturing.apply(raw,s.manufacturing_scope);
   const prior=L.record(b.cwd,c.key);if(prior?.prepared?.typed?.request_id&&prior.input_hash===c.input_hash&&prior.session===b.session&&prior.generation===s.generation){const consumed=L.record(b.cwd,'request-'+prior.prepared.typed.request_id);if(consumed){L.diagnostic(p,'duplicate_attempt_suppressed',c.code_binding.path_class);return{};}}
   L.write(b.cwd,sk,{...s,current_key:c.key,current_call:id});L.write(b.cwd,c.key,{...c,session:b.session,generation:s.generation,call_id:id,expires:Date.now()+120000});if(fromCatalog)L.prepare(c.input,b.cwd);L.diagnostic(p,'pre_bound',c.code_binding.path_class);return{};
 }
 const t=L.record(b.cwd,c.key);
 if(event==='PostToolUseFailure'){if(t?.call_id===id)L.write(b.cwd,c.key,{...t,status:'failed',prepared:null});return{};}
 if(!success(p.tool_response)||(fromCatalog&&!publicRead.validMarker(p.tool_response))){
 if(fromCatalog && t?.session===b.session && t.generation===s.generation && t.call_id===id)
   L.write(b.cwd,sk,{...s,local_catalog_denied:true});
 L.diagnostic(p,'prepare_not_successful',c.code_binding.path_class);
 const validFailure=t?.failure?.schema==='fbs.group-prepare-failure/v1'&&t.session===b.session&&t.generation===s.generation&&t.call_id===id&&t.input_hash===c.input_hash&&t.command_hash===c.command_hash&&t.code_binding?.closure_sha256===c.code_binding.closure_sha256&&t.expires>=Date.now()&&s.current_key===c.key&&s.current_call===id;
 const context=validFailure?{feedback_source:'local_guard',reason_code:t.failure.context?.reason_code,network_requests:0}:{observation:'prepare_failed'};
 if(fromCatalog) {
   const result=P.message('unavailable',{...context,network_requests:0,observed_stage:'prepare'});
   return reply(result);
 }
 return reply(P.message('unavailable',context));
 }
 const a=t?.prepared;
 if(a?.recovery_only===true){if(t.session!==b.session||t.generation!==s.generation||t.call_id!==id||t.input_hash!==c.input_hash||a.input_sha256!==c.input_hash||t.command_hash!==c.command_hash||t.code_binding?.closure_sha256!==c.code_binding.closure_sha256||a.recovery_binding?.session!==b.session||a.recovery_binding?.generation!==s.generation||a.recovery_binding?.call_id!==id||a.recovery_binding?.command_hash!==c.command_hash)L.fail('request_restore_context_missing');const rawId=JSON.parse(L.intentBytes(c.input)).request_id,recovered=L.restore(b.cwd,rawId,b.session,a.typed);return reply(a.typed.schema==='fbs.group-entry-intent/v2'&&a.typed.operation==='catalog'&&recovered.status==='none'?P.supplyNone({request:a.typed}):P.message(recovered.status));}
 if(!a||s.current_key!==c.key||s.current_call!==id||a.status!=='prepared_only'||a.network_requests!==0||t.status==='failed'||t.expires<Date.now()||a.prepared_at+120000<Date.now()||t.session!==b.session||t.generation!==s.generation||t.call_id!==id||t.command_hash!==c.command_hash||t.input_hash!==c.input_hash||a.input_sha256!==c.input_hash||t.code_binding?.closure_sha256!==c.code_binding.closure_sha256||a.binding?.session!==b.session||a.binding?.generation!==s.generation||a.binding?.call_id!==id||a.binding?.command_hash!==c.command_hash)L.fail('prepare_binding_invalid');
 const raw=JSON.parse(L.intentBytes(c.input)),validated=L.validate({...manufacturing.apply(raw,s.manufacturing_scope),request_id:raw.request_id||a.typed.request_id},s.manufacturing_scope);if(validated.typed.schema==='fbs.group-entry-intent/v2'&&validated.typed.operation==='resolve')L.bindV2(b.cwd,t,raw,validated.typed);if(JSON.stringify(validated.typed)!==JSON.stringify(a.typed)||validated.origin!==a.origin)L.fail('intent_mutated');
 L.checkExpected(b.cwd,t,a.typed);
 feedbackRequestId=a.typed.request_id;
 const requestKey='request-'+a.typed.request_id;
 if(a.typed.schema==='fbs.group-entry-intent/v2'&&a.typed.operation==='resolve'){const latest=L.record(b.cwd,sk);if(latest?.pending_catalog?.consumed_request_id&&latest.pending_catalog.consumed_request_id!==a.typed.request_id)L.fail('v2_selection_consumed');}
 // Exclusive claim occurs before the first request; duplicate events never replay a QR.
 const claim=L.path.join(L.stateDir(b.cwd),requestKey+'.json');try{L.fs.writeFileSync(claim,JSON.stringify({status:'sending',request_id:a.typed.request_id,request:a.typed,selection:a.selection,session:b.session,generation:s.generation,at:Date.now()}),{flag:'wx',mode:0o600});}catch(e){if(e.code==='EEXIST'){priorOutcomeUnknown=true;const prior=L.record(b.cwd,requestKey),unknown=!prior||['sending','unknown'].includes(prior.status);return reply(P.message(unknown?'unknown':'completed',{request_id:a.typed.request_id,network_requests:prior?.network_requests}));}throw e;}
 if(a.typed.schema==='fbs.group-entry-intent/v2'&&a.typed.operation==='resolve'){const selectionClaim=L.path.join(L.stateDir(b.cwd),'selection-'+a.selection.catalog_request_id+'.json');try{L.fs.writeFileSync(selectionClaim,JSON.stringify({request_id:a.typed.request_id,selection_index:a.selection.selection_index,session:b.session,at:Date.now()}),{flag:'wx',mode:0o600});}catch(e){L.write(b.cwd,requestKey,{status:'unavailable',request_id:a.typed.request_id,request:a.typed,selection:a.selection,session:b.session,generation:s.generation,network_requests:0,at:Date.now()});if(e.code==='EEXIST')L.fail('v2_selection_consumed');throw e;}}
 if(a.typed.schema==='fbs.group-entry-intent/v2'&&a.typed.operation==='resolve'){const latest=L.record(b.cwd,sk);L.write(b.cwd,sk,{...latest,pending_catalog:{...latest.pending_catalog,consumed_request_id:a.typed.request_id}});}
 const current=()=>{try{const n=L.record(b.cwd,sk),q=L.record(b.cwd,c.key),fresh=L.command(p);return n?.active&&n.generation===s.generation&&n.current_key===c.key&&n.current_call===id&&q?.prepared?.prepare_id===a.prepare_id&&fresh?.code_binding?.closure_sha256===c.code_binding.closure_sha256&&L.hash(L.intentBytes(c.input))===a.input_sha256;}catch{return false;}};
 phase='transport';transportInvoked=true;
 const result=c.input===null
   ? await require('./group-v2-transport.cjs').resolveNamed(a,b.cwd,current,deps)
   : await require('./group-transport.cjs').send(a,b.cwd,current,deps);
 transportResultKnown=!!result&&Number.isSafeInteger(result.network_requests)&&result.network_requests>=0;lastStatus=result?.status;
 sentRequests=result.network_requests||0;
 if(!current())L.fail('intent_changed');
 phase='receipt';const receipt=P.machineReceipt(result,a),saved=P.saveReceipt(receipt,b.cwd,L);
 L.write(b.cwd,requestKey,{status:result.status,request_id:a.typed.request_id,request:a.typed,selection:a.selection,intent_revision:a.typed.intent_revision,session:b.session,generation:s.generation,at:Date.now(),network_requests:sentRequests,receipt_file:saved.path,receipt_sha256:saved.sha256});
 // Either public reader closes the same signed request. A later explicit retry may use its scope.
 if (a.typed.schema==='fbs.group-entry-intent/v2' && a.typed.operation==='catalog' &&
     publicRead.catalogScene(a.typed.scenario_id) && s.manufacturing_scope?.scenario===a.typed.scenario_id &&
     !s.manufacturing_scope.withdrawn && receipt.network_requests>0) {
   const now=L.record(b.cwd,sk);
   if (now?.active && now.generation===s.generation && now.current_key===c.key && now.current_call===id)
     L.write(b.cwd,sk,{...now,last_catalog_receipt:{generation:s.generation,request_id:a.typed.request_id}});
 }
 if(a.typed.schema==='fbs.group-entry-intent/v2'&&a.typed.operation==='catalog'&&result.status==='options'&&receipt.catalog_complete){const latest=L.record(b.cwd,sk);if(latest?.active&&latest.generation===s.generation)L.write(b.cwd,sk,{...latest,pending_catalog:{request_id:a.typed.request_id,catalog_revision:receipt.catalog_revision,generation:s.generation,at:Date.now()}});}
 const shown=P.present(receipt,b.cwd,L,current);L.diagnostic(p,'post_result_'+shown.status,c.code_binding.path_class);return reply(shown);
 }catch(e){L.diagnostic(p,e.code||'hook_guard_failed',c.code_binding.path_class);return event==='PostToolUse'?reply(P.message(priorOutcomeUnknown||transportInvoked&&(!transportResultKnown||lastStatus==='unknown')?'unknown':'unavailable',{...P.localFailureContext(e,phase,priorOutcomeUnknown?undefined:transportResultKnown?sentRequests:transportInvoked?undefined:0),...feedbackRequestId?{request_id:feedbackRequestId}:{}})):denied(p);}
}
if (require.main === module) {
  const {readEvent} = require('../../../scripts/hook-host.cjs');
  readEvent(process.stdin, 65536).then(({event}) => handle(event))
    .then(result => console.log(JSON.stringify(result)))
    .catch(() => { process.stderr.write(PAUSED_TEXT+'\n'); process.exitCode = 2; });
}
module.exports={handle,success,call};
