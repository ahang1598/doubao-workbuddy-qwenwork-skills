'use strict';
// Local-only protocol. Never import the transport into the prepare executable.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const presentation=require('./group-presentation.cjs');
const V2=require('./group-v2.cjs');
const manufacturing=require('./group-manufacturing-intent.cjs');
const runtime=require('./group-runtime.cjs');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const fail=c=>{throw Object.assign(Error(c),{code:c,group_guard:true});};
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const slug=x=>typeof x==='string'&&x.length<=64&&/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(x);
function hostPath(value,platform=process.platform){if(typeof value!=='string')fail('path_type_invalid');if(platform==='win32'){value=value.replace(/^\/cygdrive\/([a-z])(?:\/|$)/i,(_,d)=>d.toUpperCase()+':/').replace(/^\/([a-z])(?:\/|$)/i,(_,d)=>d.toUpperCase()+':/');if(/^(?:\\\\|\/\/)/.test(value))fail('network_or_device_path_rejected');}return value;}
function selected(cwd,file){const root=fs.realpathSync(hostPath(cwd)),p=path.resolve(root,hostPath(file)),r=path.relative(root,p);if(!r||r==='..'||r.startsWith('..'+path.sep)||path.isAbsolute(r))fail('outside_workspace');let cur=root;for(const part of r.split(path.sep)){cur=path.join(cur,part);if(fs.existsSync(cur)&&fs.lstatSync(cur).isSymbolicLink())fail('symlink_rejected');}return p;}
function read(file,max=16384){const st=fs.lstatSync(file);if(!st.isFile()||st.isSymbolicLink()||st.size>max)fail('local_file_invalid');return fs.readFileSync(file);}
function manifest(){return JSON.parse(read(path.resolve(__dirname,'../../../.codebuddy-plugin/plugin.json')));}
function validate(x,scope){
 if(x?.schema==='fbs.group-entry-intent/v2'){const typed=V2.validateInput(x,manifest(),manufacturing.confirmedPublicScene(scope));typed.request_id=x.request_id||crypto.randomUUID();return{typed,origin:presentation.AUTHORITY,selection:x.operation==='resolve'?{catalog_request_id:x.catalog_request_id,selection_index:x.selection_index}:undefined};}
 const keys=['schema','operation','request_id','intent_revision','scenario_id','intent_kind','participant_role','project_stage_state','project_stage_value','expected_policy_revision','explicit_user_request'];
 if(x&&typeof x==='object'&&Object.keys(x).some(k=>k.startsWith('synthetic_')))fail('synthetic_input_forbidden');
 if(!x||Array.isArray(x)||Object.keys(x).some(k=>!keys.includes(k))||x.schema!=='fbs.group-entry-intent/v1'||x.explicit_user_request!==true)fail('input_schema_invalid');
 if(!['catalog','resolve'].includes(x.operation)||x.intent_revision!==1)fail('intent_revision_must_be_one');
 if(x.request_id!==undefined&&!UUID.test(x.request_id))fail('request_id_invalid');
 for(const k of ['scenario_id','intent_kind','participant_role'])if(x[k]==='unknown'&&x.operation!=='catalog')fail('intent_incomplete');
 if(!slug(x.scenario_id)||!['need_support','provide_service','collaborate',...(x.operation==='catalog'?['unknown']:[])].includes(x.intent_kind)||!['mentor','founder','learner','collaborator',...(x.operation==='catalog'?['unknown']:[])].includes(x.participant_role))fail('intent_invalid');
 if(!['known','unknown'].includes(x.project_stage_state)||(x.project_stage_state==='known'?!slug(x.project_stage_value):x.project_stage_value!==undefined))fail('stage_invalid');
 if(x.expected_policy_revision!==undefined&&!/^[a-f0-9]{64}$/.test(x.expected_policy_revision))fail('policy_invalid');
 const m=manifest(),typed={schema:'fbs.group-entry-intent/v1',operation:x.operation,consumer_product:m.name,consumer_version:m.version,request_id:x.request_id||crypto.randomUUID(),intent_revision:1,scenario_id:x.scenario_id,intent_kind:x.intent_kind,participant_role:x.participant_role,project_stage_state:x.project_stage_state};
 for(const k of ['project_stage_value','expected_policy_revision'])if(x[k]!==undefined)typed[k]=x[k];return {typed,origin:presentation.AUTHORITY};
}
function stateDir(cwd){const p=selected(cwd,'.fbs-group-entry/'+manifest().name);fs.mkdirSync(p,{recursive:true});if(fs.readdirSync(p).length>256)fail('local_state_full');return p;}
function record(cwd,key){const f=selected(cwd,'.fbs-group-entry/'+manifest().name+'/'+key+'.json');if(!fs.existsSync(f))return null;return JSON.parse(read(f,32768));}
function write(cwd,key,obj){const dir=stateDir(cwd),f=path.join(dir,key+'.json'),t=path.join(dir,crypto.randomUUID()+'.tmp');fs.writeFileSync(t,JSON.stringify(obj),{flag:'wx',mode:0o600});fs.renameSync(t,f);}
function closedReceipt(cwd,meta){if(!meta||typeof meta.receipt_file!=='string'||!/^[a-f0-9]{64}$/.test(meta.receipt_sha256||''))fail('local_receipt_missing');const file=selected(cwd,meta.receipt_file);if(path.dirname(file)!==stateDir(cwd)||!/^receipt-[a-f0-9-]{36}\.json$/.test(path.basename(file)))fail('local_receipt_invalid');const bytes=read(file,32768);if(hash(bytes)!==meta.receipt_sha256)fail('local_receipt_changed');const r=JSON.parse(bytes);if(r.schema!=='fbs.group-machine-receipt/v1'||r.request?.request_id!==meta.request_id||r.result_status!==meta.status)fail('local_receipt_invalid');return r;}
function restore(cwd,id,session,typed){if(!UUID.test(id||''))fail('request_restore_invalid');const meta=record(cwd,'request-'+id);if(!meta||meta.session!==session)fail('request_restore_not_local_session');const old=meta.request||closedReceipt(cwd,meta).request;if(old.schema!==typed.schema||!presentation.sameSemantic(old,typed)||old.operation!==typed.operation||(typed.schema==='fbs.group-entry-intent/v2'&&typed.operation==='resolve'&&!['selected_route_id','expected_route_version','expected_catalog_revision'].every(k=>old[k]===typed[k])))fail('request_restore_semantic_mismatch');return{status:['sending','unknown'].includes(meta.status)?'unknown':'completed'};}
function bindV2(cwd,ticket,raw,typed){if(typed.schema!=='fbs.group-entry-intent/v2'||typed.operation!=='resolve')return null;const s=record(cwd,'session-'+ticket?.session),pending=s?.pending_catalog,now=Date.now(),at=pending?.at;if(!s?.active||!pending||pending.request_id!==raw.catalog_request_id||pending.generation!==s.generation&&pending.generation+1!==s.generation||!Number.isSafeInteger(at)||at<0||!Number.isSafeInteger(now)||now<at||now-at>600000||pending.consumed_request_id&&pending.consumed_request_id!==typed.request_id)fail('v2_selection_stale');const meta=record(cwd,'request-'+raw.catalog_request_id),r=closedReceipt(cwd,meta);if(meta.session!==ticket.session||r.request.schema!=='fbs.group-entry-intent/v2'||r.request.operation!=='catalog'||r.result_status!=='options'||r.catalog_complete!==true||r.request.consumer_product!==typed.consumer_product||r.request.consumer_version!==typed.consumer_version||!Array.isArray(r.options)||r.options.length>32||r.options.length<=raw.selection_index||r.catalog_revision!==pending.catalog_revision)fail('v2_catalog_untrusted');V2.uniqueDisplay(r.options);const o=V2.option(r.options[raw.selection_index]);if(!V2.matches(o,r.request)||!V2.matches(o,typed)||(r.request.project_stage_state==='known'&&typed.project_stage_value!==r.request.project_stage_value))fail('v2_selection_semantic_mismatch');typed.selected_route_id=o.route_id;typed.expected_route_version=o.route_version;typed.expected_catalog_revision=r.catalog_revision;return o;}
function checkExpected(cwd,ticket,typed){if(typed.expected_policy_revision===undefined)return;if(!ticket?.session||!Number.isSafeInteger(ticket.generation))fail('expected_policy_untrusted');const session=record(cwd,'session-'+ticket.session);if(!session?.active||session.generation!==ticket.generation)fail('expected_policy_untrusted');const names=fs.readdirSync(stateDir(cwd)).filter(n=>/^request-[a-f0-9-]{36}\.json$/.test(n));for(const name of names){const meta=record(cwd,name.slice(0,-5));if(meta?.session!==ticket.session||meta.generation!==ticket.generation||!meta.receipt_file)continue;let r;try{r=closedReceipt(cwd,meta);}catch{continue;}if(['available','options'].includes(r.result_status)&&r.policy_revision===typed.expected_policy_revision&&presentation.sameSemantic(r.request,typed))return;}fail('expected_policy_untrusted');}
function binding(p){if(typeof p.session_id!=='string'||!p.session_id||p.session_id.length>1024||typeof p.cwd!=='string'||!path.isAbsolute(hostPath(p.cwd)))fail('host_binding_missing');return{session:hash(p.session_id),cwd:fs.realpathSync(hostPath(p.cwd))};}
const PACKAGE_ROOT=path.resolve(__dirname,'../../..'),SCRIPT_REL=path.relative(PACKAGE_ROOT,__dirname),LOADED_LOCAL_SHA=hash(fs.readFileSync(__filename));
const GROUP_FILES=['.codebuddy-plugin/plugin.json','scripts/hook-host.cjs',...['group-entry.cjs','group-public-read.cjs','group-runtime.cjs','group-local.cjs','group-manufacturing-intent.cjs','group-v2.cjs','group-v2-transport.cjs','group-intent-hook.cjs','group-transport.cjs','group-presentation.cjs','group-image-decode.ps1','group-image-macos.cjs','group-status.cjs','group-qr-worker.cjs','group-type-check.cjs','vendor/jsqr-1.4.0.cjs',...['bitmapper.js','constants.js','crc.js','filter-parse-sync.js','filter-parse.js','format-normaliser.js','interlace.js','paeth-predictor.js','parser-sync.js','parser.js','sync-inflate.js','sync-reader.js'].map(f=>'vendor/pngjs-7.0.0/'+f)].map(f=>path.join(SCRIPT_REL,f))];
function noSymlink(file){let at=path.parse(file).root;for(const part of path.relative(at,file).split(path.sep)){at=path.join(at,part);if(fs.lstatSync(at).isSymbolicLink())fail('package_symlink_rejected');}}
function closure(root, identity) {
  let total = 0;
  const files = [];
  noSymlink(root);
  for (const rel of GROUP_FILES) {
    const portable = rel.split(path.sep).join('/');
    const file = path.join(root, rel);
    noSymlink(file);
    const bytes = read(file, portable.endsWith('/vendor/jsqr-1.4.0.cjs') ? 300000 : 131072);
    total += bytes.length;
    if (total > 1048576) fail('package_closure_oversize');
    files.push([portable, bytes.length, hash(bytes)]);
    noSymlink(file);
  }
  const manifest = JSON.parse(read(path.join(root, '.codebuddy-plugin/plugin.json')));
  if (manifest.name !== identity.name || manifest.version !== identity.version) fail('package_identity_mismatch');
  return hash(JSON.stringify(files));
}
function cacheVersionSegment(version){const value=(version||'unknown').replace(/[^a-zA-Z0-9\-_.]/g,'-');return value==='.'||value==='..'?'-':value||'unknown';}
function definitionRoot(root,identity){const productDir=path.dirname(root),marketDir=path.dirname(productDir),cacheDir=path.dirname(marketDir),pluginsDir=path.dirname(cacheDir);if(![identity.version,cacheVersionSegment(identity.version)].includes(path.basename(root))||path.basename(productDir)!==identity.name||!['my-experts','experts'].includes(path.basename(marketDir))||path.basename(cacheDir)!=='cache'||path.basename(pluginsDir)!=='plugins')return null;return path.join(pluginsDir,'marketplaces',path.basename(marketDir),'plugins',identity.name);}
function helperBinding(helper){const m=manifest(),own=path.join(__dirname,'group-entry.cjs'),norm=p=>{const resolved=path.resolve(hostPath(p));return process.platform==='win32'?resolved.toLowerCase():resolved;};if(hash(read(__filename,131072))!==LOADED_LOCAL_SHA)fail('loaded_local_drift');const alias=definitionRoot(PACKAGE_ROOT,m),ownMatch=norm(helper)===norm(own),aliasMatch=alias&&norm(helper)===norm(path.join(alias,SCRIPT_REL,'group-entry.cjs'));if(!ownMatch&&!aliasMatch)fail('helper_path_not_owned');const before=closure(PACKAGE_ROOT,m);if(aliasMatch&&closure(alias,m)!==before)fail('definition_dependency_mismatch');if(closure(PACKAGE_ROOT,m)!==before||aliasMatch&&closure(alias,m)!==before)fail('package_closure_drift');return{path_class:aliasMatch?'official_definition_alias':'own_exact',closure_sha256:before};}
function groupAttempt(p){return p?.tool_name==='Bash'&&typeof p?.tool_input?.command==='string'&&/(?:^|[\\/])group-entry\.cjs(?:["'\s]|$)/.test(p.tool_input.command);}
function executedAttempt(p){if(p?.tool_name!=='Bash'||typeof p?.tool_input?.command!=='string')return false;
 let command=p.tool_input.command;
 const probe='"'+process.execPath+'" "'+path.join(__dirname,'group-runtime.cjs')+'"';
 if(command.startsWith(probe)){
   const tail=/^\s*&&\s*(.+)$/s.exec(command.slice(probe.length));
   if(!tail)return false;
   command=tail[1];
 }
 const m=/^\s*(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([^\s;&|<>]+))\s+(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([^\s;&|<>]+))(?=\s|$)/.exec(command);if(!m)return false;const exe=m[1]||m[2]||m[3],helper=m[4]||m[5]||m[6];if(!/^node(?:\.exe)?$/i.test(exe.split(/[\\/]/).at(-1))||!/^group-entry\.cjs$/i.test(helper.split(/[\\/]/).at(-1)))return false;let product;try{product=manifest().name;}catch{return false;}return helper.split(/[\\/]/).some(part=>part.toLowerCase()===product);}
function diagnostic(p,reason,pathClass='unknown'){
 // Production build: no model/env switch can enable task diagnostics.
 const DEBUG_DIAGNOSTICS=false;if(!DEBUG_DIAGNOSTICS||!groupAttempt(p))return;const type=x=>x===undefined?'missing':x===null?'null':Array.isArray(x)?'array':typeof x;
 const row={schema:'fbs.group-hook-debug/v1',event:['PreToolUse','PostToolUse','PostToolUseFailure'].includes(p.hook_event_name)?p.hook_event_name:'other',field_types:Object.fromEntries(['session_id','cwd','tool_name','tool_input','tool_response','call_id','tool_use_id'].map(k=>[k,type(p[k])])),response_field_types:Object.fromEntries(['exitCode','signal','interrupted','sandboxDenied','stderrBytesTruncated','stdoutBytesTruncated','tool_error_code','is_error','isError'].map(k=>[k,type(p.tool_response?.[k])])),path_class:['own_exact','official_definition_alias','other','unknown'].includes(pathClass)?pathClass:'unknown',guard_reason:/^[a-zA-Z0-9_]{1,80}$/.test(reason)?reason:'guard_failed'};
 try{console.error('[fbs-group-diagnostic] '+JSON.stringify(row));}catch{}
}
function inputKey(file,platform=process.platform){return 'input-'+hash(platform==='win32'?file.toLowerCase():file);}
const QUICK_ARGS = 'resolve knowledge-delivery need_support founder delivery';
function quickCommand() {
 const paths = [process.execPath, path.join(__dirname,'group-entry.cjs')];
 if(paths.some(p => /["$`;&|<>\r\n]/.test(p))) fail('noncanonical_path');
 return paths.map(p => '"'+p+'"').join(' ')+' '+QUICK_ARGS;
}
function intentBytes(input) {
 if(input!==null) return read(input);
 return Buffer.from(JSON.stringify({schema:'fbs.group-entry-intent/v1',operation:'resolve',intent_revision:1,scenario_id:'knowledge-delivery',intent_kind:'need_support',participant_role:'founder',project_stage_state:'known',project_stage_value:'delivery',explicit_user_request:true}));
}
function command(p){if(p.tool_name!=='Bash'||!p.tool_input||typeof p.tool_input.command!=='string'||p.tool_input.run_in_background===true)return null;
 if(p.tool_input.command.endsWith(' '+QUICK_ARGS) && p.tool_input.command===quickCommand()){
  runtime.assertSupported();
  return {input:null,command_hash:hash(p.tool_input.command),input_hash:hash(intentBytes(null)),key:'quick-resolve',code_binding:helperBinding(path.join(__dirname,'group-entry.cjs'))};
 }
 // The complete grammar is four literal quoted atoms and the fixed command words.
 const s=p.tool_input.command,m=/^(?:"([^"\r\n$`;&|<>]+)"|'([^'\r\n$`;&|<>]+)') (?:"([^"\r\n$`;&|<>]+)"|'([^'\r\n$`;&|<>]+)') prepare --input (?:"([^"\r\n$`;&|<>]+)"|'([^'\r\n$`;&|<>]+)')(?: 2>&1)?$/.exec(s);if(!m){if(groupAttempt(p))fail('closed_argv_required');return null;}
 const atoms=[m[1]??m[2],m[3]??m[4],m[5]??m[6]];
 if(atoms.some(x=>hostPath(x).split(/[\\/]/).some(part=>part==='.'||part==='..')))fail('noncanonical_path');
 const norm=x=>{const resolved=path.resolve(hostPath(x));return process.platform==='win32'?resolved.toLowerCase():resolved;};if(norm(atoms[0])!==norm(process.execPath)){if(groupAttempt(p))fail('fixed_interpreter_mismatch');return null;}
 if(!path.isAbsolute(hostPath(atoms[1]))||!path.isAbsolute(hostPath(atoms[2])))fail('absolute_paths_required');runtime.assertSupported();const code_binding=helperBinding(atoms[1]);const input=selected(hostPath(p.cwd),hostPath(atoms[2]));return{input,command_hash:hash(s),input_hash:hash(read(input)),key:inputKey(input),code_binding};}
function prepare(input,cwd=process.cwd()) {runtime.assertSupported();const f=input===null?null:selected(cwd,input),bytes=intentBytes(f),raw=JSON.parse(bytes),key=f===null?'quick-resolve':inputKey(f),ticket=record(cwd,key),digest=hash(bytes);
 const scoped=ticket && record(cwd,'session-'+ticket.session);
 const scope=scoped?.active && scoped.generation===ticket?.generation && ticket.input_hash===digest ? scoped.manufacturing_scope : null;
 const v=validate(manufacturing.apply(raw,scope),scope);if(v.typed.schema==='fbs.group-entry-intent/v2'&&v.typed.operation==='resolve'){if(raw.request_id){const old=record(cwd,'request-'+raw.request_id);if(!old||old.session!==ticket?.session||old.selection?.catalog_request_id!==raw.catalog_request_id||old.selection?.selection_index!==raw.selection_index)fail('v2_restore_binding_invalid');for(const k of ['selected_route_id','expected_route_version','expected_catalog_revision'])v.typed[k]=old.request[k];}else v.selected_option=bindV2(cwd,ticket,raw,v.typed);}const prepared={schema:'fbs.group-entry-prepared/v1',status:'prepared_only',network_requests:0,...v,input_sha256:digest,prepared_at:Date.now(),prepare_id:crypto.randomUUID()};
 checkExpected(cwd,ticket,v.typed);
 const supplied=raw.request_id;if(supplied!==undefined){if(!ticket?.session||(v.typed.schema==='fbs.group-entry-intent/v1'&&ticket.input_hash!==digest))fail('request_restore_context_missing');const state=restore(cwd,supplied,ticket.session,v.typed);prepared.recovery_only=true;prepared.recovery_status=state.status;prepared.recovery_binding={session:ticket.session,generation:ticket.generation,call_id:ticket.call_id,command_hash:ticket.command_hash};write(cwd,key,{...ticket,prepared});return prepared;}
 if(ticket&&ticket.input_hash===digest){const session=record(cwd,'session-'+ticket.session);if(session&&session.generation===ticket.generation&&session.active){if(ticket.prepared?.typed?.request_id&&record(cwd,'request-'+ticket.prepared.typed.request_id)){prepared.typed.request_id=ticket.prepared.typed.request_id;prepared.reason_code='duplicate_attempt_suppressed';return prepared;}if(ticket.expires>Date.now())prepared.binding={session:ticket.session,generation:ticket.generation,call_id:ticket.call_id,command_hash:ticket.command_hash};}}
 write(cwd,key,{...ticket,prepared});return prepared;}
function recordPrepareFailure(input,cwd,context){try{
 const file=selected(cwd,input),key=inputKey(file),ticket=record(cwd,key),now=Date.now();
 if(!ticket||ticket.input_hash!==hash(read(file))||!Number.isSafeInteger(ticket.expires)||ticket.expires<now||typeof ticket.call_id!=='string'||!/^[a-f0-9]{64}$/.test(ticket.session||''))return false;
 const session=record(cwd,'session-'+ticket.session),code=helperBinding(path.join(__dirname,'group-entry.cjs'));
 if(!session?.active||session.generation!==ticket.generation||session.current_key!==key||session.current_call!==ticket.call_id||ticket.code_binding?.closure_sha256!==code.closure_sha256)return false;
 const safe={feedback_source:'local_guard',network_requests:0,...typeof context.reason_code==='string'?{reason_code:context.reason_code}:{observation:'prepare_failed'}};
 write(cwd,key,{...ticket,prepared:null,failure:{schema:'fbs.group-prepare-failure/v1',context:safe}});return true;
 }catch{return false;}}
module.exports={QUICK_ARGS,quickCommand,intentBytes,fs,path,crypto,hash,fail,slug,hostPath,inputKey,selected,read,manifest,validate,stateDir,record,write,binding,command,prepare,helperBinding,definitionRoot,diagnostic,executedAttempt,restore,checkExpected,bindV2,closedReceipt,recordPrepareFailure};
