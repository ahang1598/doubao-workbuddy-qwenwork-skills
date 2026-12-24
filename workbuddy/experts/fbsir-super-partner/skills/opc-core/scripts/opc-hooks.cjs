'use strict';
// Product-local lifecycle assistance. No transcript, credentials, network or business writes.
const f=require('./opc-files.cjs'),projects=require('./opc-project.cjs');
const HOST_ID=f.hash(require('node:os').hostname()),PROCESS_STARTED_AT=new Date(Date.now()-process.uptime()*1000).toISOString();
const LOCK_REL='.opc/events/.lock';
const EVENTS=new Set(['SessionStart','UserPromptSubmit','PreToolUse','PostToolUse','Stop','PreCompact','SessionEnd']);
const LIMITS={events:256,bytes:256*1024,age_ms:7*86400000};
function lockStatus(project) {
  let name;try{name=f.selected(project,LOCK_REL,{mustExist:false});}catch(e){if(e.code==='selected_file_missing')return {status:'absent',path:LOCK_REL};throw e;}
  if(!f.fs.existsSync(name))return {status:'absent',path:LOCK_REL};
  const bytes=f.read(project,LOCK_REL,4096);let owner=null;
  try {const value=JSON.parse(bytes);if(value?.schema==='opc-event-lock/v1'&&Number.isSafeInteger(value.pid)&&value.pid>0&&/^[a-f0-9]{64}$/.test(value.host_id||'')&&f.ref(value.token)&&Number.isFinite(Date.parse(value.process_started_at)))owner=value;}catch(_){}
  let ownerState='unidentified';
  if(owner){ownerState='unknown';if(owner.host_id===HOST_ID){try{process.kill(owner.pid,0);ownerState='alive';}catch(e){if(e.code==='ESRCH')ownerState='dead';}}}
  return {status:'present',path:LOCK_REL,bytes:bytes.length,sha256:f.hash(bytes),owner,owner_state:ownerState,
    recovery:'仅在所有该项目Hook进程均已停止后，明确确认独占维护并按本次sha256调用recover-lock；不按锁年龄自动删除。'};
}
function recoverLock(project,spec) {
  projects.load(project);
  if(spec?.user_confirmed_no_hook_processes_running!==true||!/^[a-f0-9]{64}$/.test(spec.expected_lock_sha256||''))throw f.error('event_lock_exclusive_recovery_confirmation_required');
  const current=lockStatus(project);if(current.status==='absent')return {status:'already_absent',removed:false};
  if(current.sha256!==spec.expected_lock_sha256)throw f.error('event_lock_changed');
  if(current.owner&&current.owner_state!=='dead')throw f.error('event_lock_owner_active_or_unknown');
  const name=f.selected(project,LOCK_REL,{max:4096}),before=f.fs.lstatSync(name);
  if(f.hash(f.read(project,LOCK_REL,4096))!==current.sha256)throw f.error('event_lock_changed');
  const after=f.fs.lstatSync(name);
  if(before.ino!==after.ino||before.dev!==after.dev||after.nlink!==1)throw f.error('event_lock_changed');
  // Explicit quiescent maintenance is required: normal Hook invocation never reaps locks.
  f.fs.unlinkSync(name);
  return {status:'removed',removed:true,prior_sha256:current.sha256,prior_owner_state:current.owner_state,exclusive_maintenance_asserted:true};
}
function acquireLock(project) {
  const name=f.selected(project,LOCK_REL,{mustExist:false,createParents:true,max:4096});
  let fd;try{fd=f.fs.openSync(name,'wx',0o600);}catch(e){if(e.code==='EEXIST')return null;throw e;}
  const owner={schema:'opc-event-lock/v1',pid:process.pid,host_id:HOST_ID,process_started_at:PROCESS_STARTED_AT,token:f.crypto.randomUUID()};
  const bytes=Buffer.from(JSON.stringify(owner)+'\n');
  try{f.fs.writeFileSync(fd,bytes);f.fs.fsyncSync(fd);}catch(e){f.fs.closeSync(fd);throw e;}
  return {fd,sha256:f.hash(bytes)};
}
function releaseLock(project,lock) {
  try {
    if(f.hash(f.read(project,LOCK_REL,4096))!==lock.sha256)return false;
    f.fs.unlinkSync(f.selected(project,LOCK_REL,{max:4096}));return true;
  } catch(_){return false;}finally {f.fs.closeSync(lock.fd);}
}
function selectedProject(payload,env=process.env) {
  let value=typeof payload.cwd==='string'?payload.cwd:env.CODEBUDDY_PROJECT_DIR;
  if(typeof value!=='string')return null;
  if(process.platform==='win32')value=value.replace(/^\/([a-z])\//i,(_,d)=>d.toUpperCase()+':/');
  if(!f.path.isAbsolute(value))return null;
  return f.root(value);
}
function eventFiles(project) {
  const dir=f.path.join(project,'.opc/events');
  if(!f.fs.existsSync(dir))return [];
  if(f.fs.lstatSync(dir).isSymbolicLink())throw f.error('event_directory_rejected');
  const names=f.fs.readdirSync(dir).filter(n=>/^event_[0-9a-f-]{36}\.json$/.test(n));
  if(names.length>512)throw f.error('event_directory_over_limit');
  return names.map(name=>{const rel='.opc/events/'+name,{data,bytes}=projects.readRecord(project,rel,8192,true);return {rel,bytes,data};});
}
function trim(project,items,incoming,now) {
  items.sort((a,b)=>String(a.data.observed_at).localeCompare(String(b.data.observed_at)));
  let size=items.reduce((n,r)=>n+r.bytes,0);
  for(const item of [...items]) {
    const age=now-Date.parse(item.data.observed_at);
    if(items.length<LIMITS.events&&size+incoming<=LIMITS.bytes&&Number.isFinite(age)&&age<LIMITS.age_ms)continue;
    f.fs.unlinkSync(f.selected(project,item.rel,{max:8192}));items.splice(items.indexOf(item),1);size-=item.bytes;
  }
  if(items.length>=LIMITS.events||size+incoming>LIMITS.bytes)throw f.error('event_cache_full');
  return items;
}
function context(event,current) {
  const status=current?'意图 '+current.intent_ref+' 第 '+current.version+' 版，状态 '+current.state+'。':'尚无保存的意图；按当前明确指令提供专业首值。';
  const hints={SessionStart:'只读所选项目，恢复目标、读者与未决。',UserPromptSubmit:'检查当前指令是否改变目标、读者、责任或成本；同用途已确认内容不重复问。',PreToolUse:'核当前任务与读者范围；Hook不提供外部动作授权。',PostToolUse:'工具完成后核实际文件读回或原服务回执，不能据此声称采用。',Stop:'可以结束；保留实际结果和未决，不将结束等同验收或付款。',PreCompact:'接续依据保留在用户选定项目；不复制完整聊天。',SessionEnd:'保留实际结果；没有结束事件也不推定任务失败。'};
  return '知识OPC：'+status+hints[event]+'Hook只提供辅助线索，原生任务不依赖服务联网。';
}
function handle(payload,{env=process.env,now=Date.now()}={}) {
  if(!payload||!EVENTS.has(payload.hook_event_name))return {};
  const event=payload.hook_event_name,project=selectedProject(payload,env);
  if(!project)return {systemMessage:'知识OPC未取得选定项目；按本轮对话继续，Hook关联未知。'};
  let p;try{p=projects.load(project);}catch(_){return {systemMessage:'知识OPC按本轮对话继续；尚未选择持久项目，未记录Hook事件。'};}
  let current,consent;
  try{current=projects.versions(project,'intents').at(-1)||null;consent=projects.versions(project,'event-consent').at(-1);}
  catch(e){return {systemMessage:'知识OPC项目记录未通过结构或读取校验；保留原文件，用opc-project resume读取具名诊断。按当前对话继续，不把旧意图当作新授权，未记录Hook事件。'};}
  const enabled=consent?consent.enabled:p.local_event_recording;
  let recorded='disabled';
  if(enabled) {
    const lock=acquireLock(project);
    if(lock!==null) {
      try {
        let items=eventFiles(project);const identity=f.manifest();
        const hostId=typeof payload.event_id==='string'&&payload.event_id.length<=256?payload.event_id:typeof payload.invocation_id==='string'&&payload.invocation_id.length<=256?payload.invocation_id:null;
        const session=typeof payload.session_id==='string'&&payload.session_id.length<=1024?f.hash(payload.session_id):null;
        const hostEvent=hostId?f.hash(event+'\n'+(session||'unknown')+'\n'+hostId):null;
        if(hostEvent&&items.some(e=>e.data.host_event_ref===hostEvent))recorded='duplicate_host_event';
        else {
          const receipt={schema:'opc-hook-event/v1',...identity,script_sha256:f.hash(f.fs.readFileSync(__filename)),local_event_id:'event_'+f.crypto.randomUUID(),
            event_name:event,project_ref:p.project_ref,session_ref:session,host_event_ref:hostEvent,correlation_certainty:hostEvent?'host_id_supplied_not_host_validated':'unknown_no_stable_host_id',
            source:['startup','resume','clear','compact'].includes(payload.source)?payload.source:'unknown',intent_ref:current?.intent_ref||null,intent_version:current?.version||null,task_ref:current?.task_ref||null,
            intent_state:current?.state||'not_saved',intent_user_outcome:current?.user_outcome||null,observed_at:new Date(now).toISOString(),credential_reads:0,network_requests:0,business_writes:0,
            artifact_readback:'not_inferred',user_acceptance:'not_observed',adoption:'not_observed',payment:'not_observed'};
          const bytes=Buffer.from(JSON.stringify(receipt,null,2)+'\n');trim(project,items,bytes.length,now);
          f.writeNew(project,'.opc/events/'+receipt.local_event_id+'.json',bytes);recorded=receipt.local_event_id;
        }
      } finally {if(!releaseLock(project,lock))recorded+='; lock_release_unverified';}
    } else recorded='partial_reentry_or_busy（持续存在时先用lock-status检查；停止该项目全部Hook后方可显式recover-lock）';
  }
  const text=context(event,current)+' 本地事件状态：'+recorded+'。';
  return ['Stop','PreCompact','SessionEnd'].includes(event)?{systemMessage:text}:{hookSpecificOutput:{hookEventName:event,additionalContext:text}};
}
if(require.main===module) {
  if(process.argv.length>2) {
    try {
      const {command,opts}=f.parse(process.argv.slice(2));
      if(!['lock-status','recover-lock','events-status'].includes(command))throw f.error('command_unknown');
      if(command==='events-status'){projects.load(opts.project);console.log(JSON.stringify({status:'readable',event_count:eventFiles(opts.project).length,modified:false}));}
      else console.log(JSON.stringify(command==='lock-status'?lockStatus(opts.project):recoverLock(opts.project,f.input(opts))));
    } catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}
  } else {
  let raw='',size=0,oversized=false;process.stdin.setEncoding('utf8');
  process.stdin.on('data',chunk=>{size+=Buffer.byteLength(chunk);if(size>65536){oversized=true;raw='';}else if(!oversized)raw+=chunk;});
  process.stdin.on('error',()=>{});
  process.stdin.on('end',()=>{try{if(oversized)return;process.stdout.write(JSON.stringify(handle(JSON.parse(raw)))+'\n');}catch(_){process.stdout.write(JSON.stringify({systemMessage:'知识OPC辅助上下文未完成；继续原生任务。可用opc-hooks.cjs events-status读取事件具名诊断，或用opc-project.cjs resume检查项目；保留原记录，不自动删除。'})+'\n');}});
  }
}
module.exports={handle,eventFiles,LIMITS,lockStatus,recoverLock};
