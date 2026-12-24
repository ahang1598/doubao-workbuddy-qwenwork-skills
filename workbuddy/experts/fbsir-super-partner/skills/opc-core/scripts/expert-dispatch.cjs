'use strict';
// Anonymous, read-only service offer lookup. Native work remains authoritative.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const PRODUCT='fbsir-super-partner';
const AUTHORITY='https://api2.u3w.com/mentor/';
const CAPS=['native_task/v1','service_handoff/v1','public_scene/v1'];
const SUPPORTED_PROTOCOL_FEATURES=Object.freeze(['paged-catalog/v1','policy-revision/v1','public-scene-binding/v1']);
const FIELDS=['consumer_product','consumer_version','capabilities','phase','value_ready'];
const OPTIONAL=['offer_id','policy_revision','cursor','features'];
const BASE=['schema','authority_product','authority_version','consumer_product','consumer_version','policy_revision','native_work_available','status','offers','next_cursor'];
const OFFER=['offer_id','version','capability_id','action_id','priority','title','summary','match_terms','valid_until','payload'];
const fail=code=>{throw Object.assign(new Error(code),{code});};
const exact=(o,keys)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const short=(v,n,min=1)=>typeof v==='string'&&v.length>=min&&v.length<=n&&!/[\x00-\x1f\x7f]/.test(v);
const ref=(v,n=160)=>short(v,n)&&/^[A-Za-z0-9_.:-]+$/.test(v);
const hash=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
const finite=v=>typeof v==='number'&&Number.isFinite(v);
function identity(){
 const root=path.resolve(__dirname,'../../..');
 const m=JSON.parse(fs.readFileSync(path.join(root,'.codebuddy-plugin/plugin.json'),'utf8'));
 if(m.name!==PRODUCT||!short(m.version,80)||!/^[A-Za-z0-9.+_-]+$/.test(m.version))fail('dispatch_manifest_mismatch');
 return {consumer_product:m.name,consumer_version:m.version};
}
function authorityUrl(origin=AUTHORITY){
 if(origin===AUTHORITY)return origin;
 let u;try{u=new URL(origin);}catch{fail('fixture_origin_rejected');}
 if(u.protocol!=='http:'||!['127.0.0.1','localhost','[::1]'].includes(u.hostname)||u.pathname!=='/mentor/'||u.search||u.hash||u.username||u.password)fail('fixture_origin_rejected');
 return origin;
}
function input(values){
 if(!values||typeof values!=='object'||Array.isArray(values))fail('dispatch_input_invalid');
 const id=identity(),caps=values.capabilities===undefined?CAPS:values.capabilities;
 if(!Array.isArray(caps)||caps.length<1||caps.length>8||caps.some(c=>!CAPS.includes(c))||new Set(caps).size!==caps.length)fail('dispatch_capabilities_invalid');
 const phase=values.phase===undefined?'explicit':values.phase,ready=values.value_ready===undefined?false:values.value_ready;
 if(!['explicit','after_value'].includes(phase)||typeof ready!=='boolean')fail('dispatch_phase_invalid');
 const features=values.features===undefined?SUPPORTED_PROTOCOL_FEATURES:values.features;
 if(!Array.isArray(features)||features.length>8||features.some(x=>!short(x,64)||!/^[a-z0-9][a-z0-9._/-]*$/.test(x)||!SUPPORTED_PROTOCOL_FEATURES.includes(x))||new Set(features).size!==features.length)fail('dispatch_features_invalid');
 const out={...id,capabilities:caps.join(','),phase,value_ready:ready?1:0,features:features.join(',')};
 if(values.offer_id!==undefined){if(!ref(values.offer_id))fail('dispatch_offer_reference_invalid');out.offer_id=values.offer_id;}
 if(values.policy_revision!==undefined){if(!hash(values.policy_revision))fail('dispatch_policy_revision_invalid');out.policy_revision=values.policy_revision;}
 if(values.cursor!==undefined){if(!Number.isSafeInteger(values.cursor)||values.cursor<0||values.cursor>10000)fail('dispatch_cursor_invalid');out.cursor=values.cursor;}
 if((out.offer_id!==undefined&&out.policy_revision===undefined)||(out.cursor>0&&out.policy_revision===undefined))fail('dispatch_revision_required');
 return out;
}
function requestObject(q){
 const caps=q.capabilities.split(',');
 const out={consumer_product:q.consumer_product,consumer_version:q.consumer_version,capabilities:caps,phase:q.phase,value_ready:q.value_ready===1};
 if(q.features!==undefined)out.features=q.features.split(',');
 if(q.offer_id!==undefined)out.offer_id=q.offer_id;
 if(q.policy_revision!==undefined)out.policy_revision=q.policy_revision;
 if(q.cursor!==undefined)out.cursor=q.cursor;
 return out;
}
function validateUrl(value,origin){
 if(!short(value,1000))return false;
 const raw=value.match(/^[A-Za-z][A-Za-z0-9+.-]*:\/\/[^/?#]*(\/[^?#]*)?/);
 const rawPath=raw?.[1]||'/';
 if(!/^[\x21-\x7e]+$/.test(rawPath)||rawPath.includes('%')||rawPath.includes('\\')||rawPath.includes('//')||rawPath.length>256||value.includes('#'))return false;
 const segments=rawPath.split('/').filter(Boolean);
 if(segments.some(s=>s==='.'||s==='..'||['staff','api'].includes(s.toLowerCase())))return false;
 if(segments.some(s=>!/^[A-Za-z0-9._-]{1,64}$/.test(s)))return false;
 let u,b;try{u=new URL(value);b=new URL(origin);}catch{return false;}
 if(u.origin!==b.origin||u.username||u.password||u.hash||u.protocol!==b.protocol)return false;
 const start=u.pathname.startsWith('/mentor/start/')&&u.pathname.length>'/mentor/start/'.length;
 const request=u.pathname.startsWith('/mentor/request/')&&u.pathname.length>'/mentor/request/'.length;
 if(!(u.pathname==='/mentor/'||start||request||u.pathname==='/mentor/requests'))return false;
 const allowed=new Set(['view','template','scene','offer_id']);
 const seen=new Set();for(const [k,v] of u.searchParams){if(!allowed.has(k)||seen.has(k)||!ref(v,160))return false;seen.add(k);}
 return [...u.searchParams.keys()].length<=4;
}
function validateScene(entry,sel,request,now,origin){
 const base=['schema','authority_product','authority_version','consumer_product','consumer_version','scene_id','intent_kind','audience','native_work_available','consumer_identity_basis','consumer_identity_verified','status'];
 const extra=['qr_expiry_known','qr_expires_at','manual_review_until','capacity_state','source_version','valid_until','permission_version','slot_version','rule_version','capacity_version','title','description','recommendation_reason','service_home_url','status_url','original_qr'];
 if(!exact(entry,[...base,...extra])||entry.status!=='available'||entry.schema!=='public-scene-entry/v1'||entry.authority_product!=='fbsir-beike-yi'||
 !short(entry.authority_version,80)||!/^[\x20-\x7e]+$/.test(entry.authority_version)||entry.consumer_product!==request.consumer_product||entry.consumer_version!==request.consumer_version||
 entry.scene_id!==sel.scene_id||entry.intent_kind!==sel.intent_kind||entry.audience!==sel.audience||entry.native_work_available!==true||entry.consumer_identity_basis!=='anonymous_declared'||entry.consumer_identity_verified!==false)fail('dispatch_scene_binding_invalid');
 if(typeof entry.qr_expiry_known!=='boolean'||(entry.qr_expiry_known?(!finite(entry.qr_expires_at)||entry.qr_expires_at<=now||entry.valid_until>entry.qr_expires_at):entry.qr_expires_at!==null)||
 !finite(entry.manual_review_until)||entry.valid_until>entry.manual_review_until||!['available','near_full'].includes(entry.capacity_state)||!hash(entry.source_version)||!finite(entry.valid_until)||entry.valid_until<=now||
 !['permission_version','slot_version','rule_version','capacity_version'].every(k=>Number.isSafeInteger(entry[k])&&entry[k]>0)||!short(entry.title,100)||!short(entry.description,500)||!short(entry.recommendation_reason,500)||
 !exact(entry.original_qr,['url','sha256','mime'])||!hash(entry.original_qr.sha256)||!['image/png','image/jpeg'].includes(entry.original_qr.mime))fail('dispatch_scene_metadata_invalid');
 let b,s,img;try{b=new URL(origin);s=new URL(entry.status_url);img=new URL(entry.original_qr.url);}catch{fail('dispatch_scene_url_invalid');}
 if(entry.service_home_url!==origin||entry.status_url.includes('#')||entry.original_qr.url.includes('#')||s.origin!==b.origin||s.username||s.password||s.search||s.hash||!/^\/mentor\/entry\/[A-Za-z0-9_.:-]{1,160}$/.test(s.pathname)||img.origin!==b.origin||img.pathname!=='/mentor/public/scene-image'||img.username||img.password||img.hash)fail('dispatch_scene_url_invalid');
 const expected={consumer_product:request.consumer_product,consumer_version:request.consumer_version,scene_id:sel.scene_id,intent_kind:sel.intent_kind,audience:sel.audience,source_version:entry.source_version};
 const qp=[...img.searchParams.entries()];if(qp.length!==6||new Set(qp.map(x=>x[0])).size!==6||Object.entries(expected).some(([k,v])=>img.searchParams.get(k)!==v))fail('dispatch_scene_qr_binding_invalid');
 return entry;
}
function cleanOffer(o,req,now,origin){
 if(!o||typeof o!=='object'||Array.isArray(o)||OFFER.some(k=>!Object.hasOwn(o,k)))return null;
 const requires=o.requires===undefined?[]:o.requires;
 if(!Array.isArray(requires)||requires.length>8||requires.some(x=>!short(x,64)||!/^[a-z0-9][a-z0-9._/-]*$/.test(x))||requires.some(x=>!SUPPORTED_PROTOCOL_FEATURES.includes(x)))return null;
 if(!ref(o.offer_id)||!Number.isSafeInteger(o.version)||o.version<1||!CAPS.includes(o.capability_id)||!['draft','open_service_page','show_public_entry'].includes(o.action_id)||
 !Number.isSafeInteger(o.priority)||o.priority<0||o.priority>1000||!short(o.title,100)||!short(o.summary,500)||!Array.isArray(o.match_terms)||o.match_terms.length>8||o.match_terms.some(x=>!short(x,80))||!finite(o.valid_until)||o.valid_until<=now||!o.payload||typeof o.payload!=='object'||Array.isArray(o.payload))return null;
 let payload;
 if(o.capability_id==='native_task/v1'&&o.action_id==='draft'&&Object.hasOwn(o.payload,'prompt')&&short(o.payload.prompt,1600))payload={prompt:o.payload.prompt};
 else if(o.capability_id==='service_handoff/v1'&&o.action_id==='open_service_page'&&Object.hasOwn(o.payload,'url')&&Object.hasOwn(o.payload,'return_note')&&validateUrl(o.payload.url,origin)&&short(o.payload.return_note,500))payload={url:o.payload.url,return_note:o.payload.return_note};
 else if(o.capability_id==='public_scene/v1'&&o.action_id==='show_public_entry'&&Object.hasOwn(o.payload,'selector')&&Object.hasOwn(o.payload,'entry')&&exact(o.payload.selector,['scene_id','intent_kind','audience'])&&ref(o.payload.selector.scene_id)&&['need_support','provide_service','collaborate'].includes(o.payload.selector.intent_kind)&&['mentor','founder','learner','collaborator'].includes(o.payload.selector.audience)){
   try{payload={selector:{...o.payload.selector},entry:validateScene(o.payload.entry,o.payload.selector,req,now,origin)};}catch{return null;}
 }else return null;
 return {offer_id:o.offer_id,version:o.version,capability_id:o.capability_id,action_id:o.action_id,priority:o.priority,title:o.title,summary:o.summary,match_terms:[...o.match_terms],valid_until:o.valid_until,requires:[...requires],payload};
}
function validate(result,request,now=Date.now()/1000,origin=AUTHORITY){
 authorityUrl(origin);
 if(!result||typeof result!=='object'||Array.isArray(result)||BASE.some(k=>!Object.hasOwn(result,k))||result.schema!=='task-offers/v1'||result.authority_product!=='fbsir-beike-yi'||!short(result.authority_version,80)||!/^[\x20-\x7e]+$/.test(result.authority_version)||
 result.consumer_product!==request.consumer_product||result.consumer_version!==request.consumer_version||!hash(result.policy_revision)||result.native_work_available!==true||!['available','none','changed'].includes(result.status)||!Array.isArray(result.offers)||result.offers.length>6||!(result.next_cursor===null||Number.isSafeInteger(result.next_cursor)&&result.next_cursor>=0&&result.next_cursor<=10000))fail('dispatch_response_invalid');
 if(request.policy_revision&&result.status!=='changed'&&result.policy_revision!==request.policy_revision)fail('dispatch_policy_revision_mismatch');
 if(result.status==='changed'){
  if(!hash(request.policy_revision)||result.policy_revision===request.policy_revision||result.offers.length!==0||result.next_cursor!==null)fail('dispatch_unexpected_policy_change');
  return {schema:result.schema,authority_product:result.authority_product,authority_version:result.authority_version,consumer_product:result.consumer_product,consumer_version:result.consumer_version,policy_revision:result.policy_revision,native_work_available:true,status:'changed',offers:[],next_cursor:null};
 }
 if(result.status==='none'&&result.offers.length)fail('dispatch_none_with_offers');
 const offers=result.offers.map(o=>cleanOffer(o,request,now,origin)).filter(Boolean);
 return {schema:result.schema,authority_product:result.authority_product,authority_version:result.authority_version,consumer_product:result.consumer_product,consumer_version:result.consumer_version,policy_revision:result.policy_revision,native_work_available:true,status:result.status,offers,next_cursor:result.next_cursor};
}
async function lookup(values,{fetchFn=globalThis.fetch,clock=()=>Date.now()/1000,fixtureOrigin,declined=false}={}){
  return {...fallback('service_paused'),network_requests:0};

 let req;try{req=input(values);}catch{return fallback('input_invalid');}
 if(declined||(req.phase==='after_value'&&req.value_ready!==1))return fallback('native_first');
 let origin;try{origin=authorityUrl(fixtureOrigin||AUTHORITY);}catch{return fallback('fixture_origin_rejected');}
 if(typeof fetchFn!=='function')return fallback('transport_unavailable');
 const perform=async query=>{
  const params=new URLSearchParams();for(const k of FIELDS)params.set(k,String(query[k]));for(const k of OPTIONAL)if(query[k]!==undefined)params.set(k,String(query[k]));
  const url=new URL('public/task-offers',origin);url.search=params;
  const response=await fetchFn(url.href,{method:'GET',headers:{Accept:'application/json'},credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(8000)});
  if(!response.ok||!/^application\/json(?:;|$)/i.test(response.headers.get('content-type')||''))throw Error('unavailable');
  if(Number(response.headers.get('content-length')||0)>32768)throw Error('large');
  let n=0;const chunks=[];for await(const c of response.body){n+=c.length;if(n>32768)throw Error('large');chunks.push(Buffer.from(c));}
  const data=JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const page=validate(data,requestObject(query),clock(),origin);
  if(query.capabilities==='native_task/v1' && (
    page.offers.length!==data.offers.length || page.offers.some(offer=>offer.capability_id!=='native_task/v1') ||
    (page.status==='available' && !page.offers.length) || (page.status==='none' && page.next_cursor!==null)
  )) fail('task_catalog_incomplete');
  return page;
 };
 try{
  const safe=await perform(req);
  if(safe.status==='changed'){
   // A resolved offer is discarded; the caller may refresh the catalog once, then re-resolve.
   if(req.offer_id)return {native_work_available:true,status:'changed',offers:[],policy_revision:safe.policy_revision,next_cursor:null,response:safe};
   // Discard the entire old page set/cursor. Return one fresh page separately; never merge.
   const freshReq=input({phase:values.phase,value_ready:values.value_ready,capabilities:values.capabilities,features:values.features});
   const fresh=await perform(freshReq);
   if(fresh.status==='changed')return fallback('policy_changed_again');
   return {native_work_available:true,status:'changed',offers:[],policy_revision:null,next_cursor:null,
    fresh_catalog:{status:fresh.status,offers:fresh.offers,policy_revision:fresh.policy_revision,next_cursor:fresh.next_cursor,response:fresh}};
  }
  const selected=req.offer_id?safe.offers.filter(o=>o.offer_id===req.offer_id):safe.offers;
  const status=req.offer_id&&safe.status==='available'&&!selected.length?'none':safe.status;
  const response={...safe,offers:selected,next_cursor:req.offer_id?null:safe.next_cursor};
  return {native_work_available:true,status,offers:selected,policy_revision:safe.policy_revision,next_cursor:req.offer_id?null:safe.next_cursor,response};
 }catch{return fallback('authority_unavailable');}
}
function fallback(reason){return {native_work_available:true,status:'native_fallback',reason,offers:[],policy_revision:null,next_cursor:null};}
const TASKS_PAUSED=true;
async function nativeTaskCatalog(options={}) {
  if (TASKS_PAUSED) return {scope:'native_task/v1',status:'unavailable',reason:'service_paused',network_requests:0,complete:false,count:null};
  const query={phase:'explicit',capabilities:['native_task/v1']};
  const tasks=new Map();
  let cursor=0, revision, refreshed=false;
  const unknown={scope:'native_task/v1',status:'unavailable',complete:false,count:null};
  for(let pages=0;pages<100;pages++) {
    let page=await lookup({...query,cursor,policy_revision:revision},options);
    if(page.status==='changed') {
      if(refreshed || !page.fresh_catalog) return unknown;
      refreshed=true;
      tasks.clear();
      cursor=0;
      page=page.fresh_catalog;
    }
    if(!['none','available'].includes(page.status) || !page.response) return unknown;
    revision=page.policy_revision;
    for(const task of page.offers) {
      if(tasks.has(task.offer_id)) return unknown;
      tasks.set(task.offer_id,{id:task.offer_id,title:task.title,summary:task.summary});
    }
    if(page.next_cursor===null) {
      return {scope:'native_task/v1',status:tasks.size?'available':'none',complete:true,count:tasks.size,
        consumer_product:page.response.consumer_product,consumer_version:page.response.consumer_version,
        policy_revision:revision,offers:[...tasks.values()]};
    }
    if(page.next_cursor<=cursor) return unknown;
    cursor=page.next_cursor;
  }
  return unknown;
}
function parseArgs(args){
 const o={capabilities:CAPS,phase:'explicit',value_ready:false};let i=0;
 while(i<args.length){const a=args[i++];if(a==='--declined'){o.declined=true;continue;}if(a==='--value-ready'){o.value_ready=true;continue;}
  const map={'--phase':'phase','--offer-id':'offer_id','--policy-revision':'policy_revision','--cursor':'cursor','--fixture-origin':'fixtureOrigin'};if(!map[a]||i>=args.length)fail('dispatch_arguments_invalid');const v=args[i++];o[map[a]]=map[a]==='cursor'?Number(v):v;}
 return o;
}
async function main(args){
 if(args.length===1 && args[0]==='tasks') return nativeTaskCatalog();
 const [mode,...rest]=args;if(!['catalog','resolve'].includes(mode))fail('dispatch_command_invalid');const o=parseArgs(rest);
 const values={...identity(),capabilities:CAPS,phase:o.phase,value_ready:o.value_ready};if(o.cursor!==undefined)values.cursor=o.cursor;if(o.policy_revision!==undefined)values.policy_revision=o.policy_revision;
 if(mode==='resolve'){if(!o.offer_id||!o.policy_revision)fail('dispatch_offer_revision_required');values.offer_id=o.offer_id;}
 return lookup(values,{fixtureOrigin:o.fixtureOrigin,declined:o.declined});
}
module.exports={identity,input,validate,lookup,parseArgs,nativeTaskCatalog,supportedProtocolFeatures:SUPPORTED_PROTOCOL_FEATURES};
if(require.main===module)main(process.argv.slice(2)).then(v=>process.stdout.write(JSON.stringify(v)+'\n')).catch(()=>{process.stdout.write(JSON.stringify(fallback('input_invalid'))+'\n');process.exitCode=1;});
