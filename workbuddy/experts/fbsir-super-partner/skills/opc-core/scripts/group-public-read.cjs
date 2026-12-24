'use strict';
const local=require('./group-local.cjs');
const manufacturing=require('./group-manufacturing-intent.cjs');
const runtime=require('./group-runtime.cjs');

const DIRECTORY_PAUSED=true;
function directoryChoice(prompt) {
  if (DIRECTORY_PAUSED) return null;
  const words=manufacturing.userText(prompt);
  if (/(?:别|不许|不要|不必|不用|暂不|拒绝|不)(?:再|去)?(?:联网|上网|在线查)|只用本地|全程离线/.test(words)) return 'local';
  const clauses=words.split(/[，,。；;！？?\n]|而是/);
  const positive=clauses.map(part=>part.split(/(?:不要|不用|不想|暂不|先别|不必|不是|别再|不查|不找)/)[0]);
  const task=positive.some(part=>/(?:公开|现成|可选|自助|试单|备样|跟进|自己做|自行做|能做|可以做|可做).{0,15}任务|任务(?:清单|目录|选项)/.test(part));
  const listing=positive.some(part=>/(?:想|请|能|帮|列|查|看|挑|找|有没|有无|有哪|哪[些几]|几项|有哪些|有多少)/.test(part));
  const source=positive.some(part=>/公开|目录|清单里|可选|现有|这里有|现在有|现成/.test(part));
  if (!task || !listing || !source) return null;
  const group=positive.some(part=>/(?:找|加入|进|取|索|申请|查|看看|有哪些|有没有|想要|给我).{0,18}(?:同行|交流小组|交流群|社群|群码|群入口)|(?:找|进|入)群/.test(part));
  return group ? 'both' : 'tasks';
}

function taskGuidance() {
  if (DIRECTORY_PAUSED) return '任务目录暂停，先交本地成果。';
  const paths=[process.execPath,local.path.join(__dirname,'expert-dispatch.cjs')];
  if(paths.some(part=>/["$\x60;&|<>\r\n]/.test(part))) return '使用本专家服务任务卡说明中的匿名自助任务入口。';
  const command=paths.map(part=>'"'+part+'"').join(' ')+' tasks';
  return '本人要看自己可做的公开任务。现在用 Bash 执行这条只读命令一次：'+command+
    ' 。只按该次任务目录回执交付。complete 为 true 时可说此范围的实际项数，执行失败或 count 为 null 时说明暂时查不清。保留旧稿，用户自己选择。';
}

function command() {
  if (DIRECTORY_PAUSED) return null;
  const helper=local.path.join(__dirname,'group-entry.cjs');
  if ([process.execPath,helper].some(s=>/["$\x60;&|<>\r\n]/.test(s))) local.fail('closed_argv_required');
  return '"'+process.execPath+'" "'+helper+'" catalog';
}
function declined(text){
  return /(?:只要|只给|只发|只想要).{0,6}(?:网址|网页|链接)|(?:不写|别写|不落盘|禁止写).{0,3}文件|(?:教我|只问|该不该|要不要).{0,10}(?:怎么|如何)?查|(?:等|待).{0,14}(?:再查|再看)|(?:先别|不要|不用|暂不|不必).{0,4}(?:查目录|查公开|查名额)/.test(text) || /只(?:写|改|给我写|想自己整理|用本地)|(?:先不查|不用再查|暂缓查询|不联网|别联网|离线办理)/.test(text);
}
function catalogScene(scene) {
  return scene === 'manufacturing-trial' || scene === 'knowledge-delivery';
}
function requestCode(prompt, scope) {
  if (!scope || scope.scenario !== 'knowledge-delivery' || scope.intent !== 'need_support' ||
      scope.role !== 'founder' || scope.stage !== 'delivery' || scope.withdrawn || scope.browseOnly) return false;
  const text = manufacturing.userText(prompt);
  if (declined(text) || /只浏览|只看|(?:不要|不用|别|暂不|不必|先不)(?:再|给我|发我|取|下载|发|给|提供|拿){0,3}(?:码|群码|二维码|入群入口)/.test(text)) return false;
  return /(?:请给我|给我|发我|想要|我要|想拿|想取|能发我|想获取).{0,16}(?:群码|二维码|入群入口|进群入口)|(?:想进|想加入).{0,10}群.{0,12}(?:能给|求|要)(?:个|个可用的)?入口/.test(text);
}
function requested(prompt,scope) {
  if (!catalogScene(scope?.scenario)||scope.withdrawn) return false;
  const text=manufacturing.userText(prompt);
  if (declined(text)) return false;
  if (scope.scenario === 'knowledge-delivery' && /(?:浏览|只看|想看|请查|想查|查看|查查|看看|有没有|有无|有哪些|想找)/.test(text) && /(?:公开目录|名额|交流群|群目录|群入口|同行|社群)/.test(text)) return true;
  const clauses=text.split(/[。；，、,;！？?\n]+/).filter(Boolean);
  const hasResource=/同行|同业|师傅|小组|交流|外单|公开目录|名额|找人(?:帮|替)/.test(text);
  return clauses.some(clause=>{
    if (/(?:不要|不用|别|勿|不必|暂不|先不|拒绝).{0,6}(?:查|看|找)|(?:怎么|如何)(?:查|找)|[“”「」]/.test(clause)) return false;
    const resource=/同行|同业|小组|交流入口|公开(?:的)?(?:目录|群|入口|资源|交流)|(?:资源群|同行群|交流群|社群)(?:的)?目录|名额|哪家(?:在|能)找人|地方能(?:先)?问/.test(clause);
    const lookup=/(?:有没有|有无|有哪些|哪[里儿]有|(?:先|想|请|帮|替|麻烦|再).{0,5}(?:查|看|核实)|查(?:查|看|一下)|看看)/.test(clause);
    const admission=/(?:哪[里儿]能|还能|能不能|可否|能否)(?:申请|加入|进群)|(?:能申请|还收人)吗/.test(clause);
    const referred=/(?:看看|查查)(?:有没)?有这样(?:的|一个)(?:地方|小组|同行)|(?:能|可不可以|可以)(?:帮我)?查(?:一眼|一下|查)吗|有没有(?:哪家|地方)[^。！？]{0,8}(?:在找人|能先问)/.test(clause);
    const publicPlace=/(?:能|可以)申请(?:交流|入组|参加)?的(?:地方|小组|群|入口)/.test(clause);
    const asksWhere=/有没有|有无|哪[里儿家个]|有.{0,30}(?:吗|么)$/.test(clause);
    return (lookup && resource) || (hasResource && (admission || referred || (publicPlace && asksWhere)));
  });
}
function localRetry(prompt, previous, generation) {
  if (!previous?.active || previous.generation !== generation - 1 ||
      !catalogScene(previous.manufacturing_scope?.scenario) || previous.manufacturing_scope.withdrawn) return false;
  const locallyDenied = previous.local_catalog_denied && previous.public_catalog?.mode === 'read' &&
    previous.public_catalog.generation === previous.generation;
  const closed = previous.last_catalog_receipt;
  if (!locallyDenied && !(closed?.generation === previous.generation && closed.request_id)) return false;
  return retryWords(prompt);
}
function retryWords(prompt) {
  const words = manufacturing.userText(prompt);
  if (!words || declined(words)) return false;
  const clauses = words.split(/[。；，、,;！？?\n]+/).map(s => s.trim()).filter(Boolean);
  const sameScope = /^(?:(?:还|仍)是?|就)?(?:按|照|沿用)(?:刚才|原来|原先|原|上次)(?:的)?(?:条件|范围|要求|说法)$/;
  const noContact = /^(?:还是|仍然|仍|只)?(?:只看(?:看)?|(?:不要|别|不用)(?:替我|帮我)?(?:联系|报名|申请)|(?:人|联系(?:的事)?)我自己(?:来|约|联系)|我自己(?:来联系|联系|约人))$/;
  const action = /^(?:那就|那|就|请|麻烦|帮我|请帮我)?(?:(?:按|照|沿用)(?:刚才|原来|原先|原|上次)(?:的)?(?:条件|范围|要求))?(?:(?:再|重新)(?:帮我)?(?:查|试|查查|看看)(?:一[次遍下]|一查|一眼)?|重试(?:一次|一下)?)(?:吧|行吗|可以吗|就好)?$/;
  return clauses.some(clause => action.test(clause)) &&
    clauses.every(clause => action.test(clause) || sameScope.test(clause) || noContact.test(clause));
}
// A resumed WorkBuddy chat gets a new tool generation. Only a completed, locally
// verified request can carry the user's earlier public catalogue criteria across it.
function resumePointer(state) {
  if (!state) return null;
  const ref=state.last_catalog_receipt;
  if (ref?.generation===state.generation && ref.request_id &&
      catalogScene(state.manufacturing_scope?.scenario) && !state.manufacturing_scope.withdrawn)
    return {...ref,browseOnly:state.manufacturing_scope.browseOnly===true};
  return state.resume_catalog || null;
}
function resumedScope(binding,ref) {
  if (!ref || !/^[a-f0-9-]{36}$/.test(ref.request_id) || !Number.isSafeInteger(ref.generation)) return null;
  try {
    const meta=local.record(binding.cwd,'request-'+ref.request_id);
    if (meta?.session!==binding.session || meta.generation!==ref.generation || meta.request_id!==ref.request_id) return null;
    const receipt=local.closedReceipt(binding.cwd,meta);
    const request=receipt.request, product=local.manifest();
    if (!(receipt.network_requests>0) || request.schema!=='fbs.group-entry-intent/v2' || request.operation!=='catalog' ||
        request.consumer_product!==product.name || request.consumer_version!==product.version ||
        !catalogScene(request.scenario_id)) return null;
    return {scenario:request.scenario_id,intent:request.intent_kind,role:request.participant_role,
      stage:request.project_stage_state==='known'?request.project_stage_value:null,
      withdrawn:false,browseOnly:ref.browseOnly===true,resetScope:false};
  } catch { return null; }
}
function retainReceipt(ref, known, scope, plan) {
  if (!ref || !known || !scope || scope.withdrawn || scope.resetScope || plan?.mode!=='read') return null;
  if (['scenario','intent','role','stage'].some(field=>known[field]!==scope[field])) return null;
  return {...ref,browseOnly:known.browseOnly || scope.browseOnly===true};
}
function stopNotice(binding,state) {
  const notice=local.record(binding.cwd,'catalog-stop-'+binding.session);
  return notice?.generation===state.generation ? notice : null;
}
function stopFeedback(binding,state,reason,requestAction=false) {
  if (state.public_catalog?.generation===state.generation) {
    const prior=stopNotice(binding,state);
    local.write(binding.cwd,'catalog-stop-'+binding.session,{generation:state.generation,
      reasonHash:local.hash(reason),actionShown:requestAction || prior?.actionShown===true});
  }
  return {decision:'block',reason};
}
function isCurrentStopNotice(prompt,binding,state) {
  if (typeof prompt!=='string' || !state?.active || state.public_catalog?.generation!==state.generation) return false;
  const header='Stop hook feedback:\n[node "'+__dirname+local.path.sep+'group-intent-hook.cjs"]: ';
  const text=prompt.trim().replaceAll('\r\n','\n');
  return text.startsWith(header) && local.hash(text.slice(header.length))===stopNotice(binding,state)?.reasonHash;
}
function plan(prompt,scope,generation,previous,retry=localRetry(prompt,previous,generation)) {
  if (DIRECTORY_PAUSED) return null;
  const words=manufacturing.userText(prompt);
  if(!scope||scope.withdrawn||!words||declined(words))return null;
  if (requestCode(prompt, scope)) return {mode:'code',generation};
  const answering=previous?.active && previous?.public_catalog?.mode==='ask' &&
    previous.public_catalog.generation===generation-1 && previous.manufacturing_scope?.scenario===scope.scenario &&
    !scope.resetScope && scope.intent!=='unknown';
  const revising=scope.purposeUndecided && previous?.active && previous.public_catalog?.generation===generation-1 &&
    previous.manufacturing_scope?.scenario===scope.scenario && !scope.resetScope;
  const allDirections=scope.scenario==='manufacturing-trial' && words.split(/[，,。；;！？?\n]/).some(clause=>
    !/(?:不要|不用|先别|不想|暂不|先不)(?:再|去)?(?:查|看|列)/.test(clause) &&
    /(?:看|查|列)(?:一看|一查|一下|看)?(?:全部|整个|完整)(?:制造试制|试制)?(?:公开)?目录|(?:全部|所有|各(?:个|种)|三(?:种|个))方向(?:都)?(?:查|看)|(?:查|看)(?:全部|所有|各(?:个|种)|三(?:种|个))方向|先按(?:用途|方向)未定查/.test(clause));
  if(!answering && !revising && !allDirections && !requested(prompt,scope) && !retry)return null;
  return {mode:scope.scenario==='manufacturing-trial'&&scope.intent==='unknown'&&!allDirections?'ask':'read',generation};
}
function marker() {
  if (DIRECTORY_PAUSED) return {status:'unavailable',reason_code:'service_paused',network_requests:0};
  const info=runtime.inspect();
  if(info.status!=='ready')local.fail('runtime_unavailable');
  const identity=local.manifest();
  return {schema:'fbs.public-catalog-ready/v1',product:identity.name,version:identity.version,
    interpreter:info.interpreter,status:'ready',network_requests:0};
}

function chatQuestion(event) {
  if (DIRECTORY_PAUSED) return null;
  if(event.hook_event_name!=='PreToolUse')return null;
  const name=event.tool_name==='DeferExecuteTool' ? event.tool_input?.toolName : event.tool_name;
  if(name!=='AskUserQuestion')return null;
  let state;
  try {
    const binding=local.binding(event);
    state=local.record(binding.cwd,'session-'+binding.session);
  } catch { return null; }
  if(!state?.active || state.manufacturing_scope?.scenario!=='manufacturing-trial' || state.manufacturing_scope?.withdrawn ||
     state.public_catalog?.mode!=='ask' || state.public_catalog.generation!==state.generation)return null;
  return {hookSpecificOutput:{hookEventName:'PreToolUse',permissionDecision:'deny',
    permissionDecisionReason:'把下面一句直接作为本轮聊天答复，然后等待厂主下一条消息。'+manufacturing.QUESTION}};
}
function validMarker(response) {
  if(typeof response?.stdout!=='string') {
    // Some desktop releases expose only captured byte counts alongside their authenticated Bash result.
    return response?.stdout_bytes===Buffer.byteLength(JSON.stringify(marker())) && response?.stderr_bytes===0;
  }
  if(response.stdout.length>4096)return false;
  try {
    const seen=JSON.parse(response.stdout),expected=marker();
    return Object.keys(expected).length===Object.keys(seen).length && Object.entries(expected).every(([k,v])=>seen[k]===v);
  }catch{return false;}
}
function normalize(p,b,state) {
  if(p.tool_name!=='Bash'||p.tool_input?.command!==command()) return null;
  if(p.tool_input.run_in_background===true||!state?.active||state.public_catalog?.mode!=='read'||
     state.public_catalog.generation!==state.generation||state.manufacturing_scope?.withdrawn) local.fail('prepare_binding_invalid');
  const flow=state.catalog_call;
  if(!flow||flow.generation!==state.generation||Date.now()<flow.issued) local.fail('prepare_binding_invalid');
  if(Date.now()>flow.expires) local.fail('prepare_binding_expired');
  const helper=local.path.join(__dirname,'group-entry.cjs');
  if(local.helperBinding(helper).closure_sha256!==flow.closure) local.fail('prepare_binding_invalid');
  const input=local.selected(b.cwd,flow.input),name='catalog-'+b.session+'-'+state.generation+'-';
  if(local.path.dirname(input)!==local.stateDir(b.cwd)||!local.path.basename(input).startsWith(name)) local.fail('prepare_binding_invalid');
  if(p.hook_event_name==='PreToolUse') {
    runtime.assertSupported();
    const fields=manufacturing.apply({schema:'fbs.group-entry-intent/v2',operation:'catalog',intent_revision:1,explicit_user_request:true},state.manufacturing_scope);
    const bytes=Buffer.from(JSON.stringify(fields));
    try{local.fs.writeFileSync(input,bytes,{flag:'wx',mode:0o600});}
    catch(e){if(e.code!=='EEXIST'||!local.read(input).equals(bytes))local.fail('prepare_binding_invalid');}
  }
  const internal='"'+process.execPath+'" "'+helper+'" prepare --input "'+input+'"';
  return {...p,tool_input:{...p.tool_input,command:internal}};
}
module.exports={catalogScene,requestCode,directoryChoice,taskGuidance,command,requested,plan,marker,validMarker,normalize,chatQuestion,localRetry,retryWords,resumePointer,resumedScope,retainReceipt,isCurrentStopNotice,stopNotice,stopFeedback};
