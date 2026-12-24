'use strict';
const L=require('./group-local.cjs'),P=require('./group-presentation.cjs'),V=require('./group-v2.cjs');
const AUTH=P.AUTHORITY;
const CATALOG_TIMEOUT_MS=8000, SELECTED_IMAGE_TIMEOUT_MS=24000;
async function body(res,max){if(!res.ok||res.redirected||res.url&&new URL(res.url).origin!==AUTH)V.fail('v2_http_invalid');const length=res.headers.get('content-length');if(length!==null&&(!/^\d+$/.test(length)||Number(length)>max))V.fail('v2_body_oversize');const reader=res.body?.getReader();if(!reader)V.fail('v2_body_missing');let n=0,parts=[];try{for(;;){const part=await reader.read();if(part.done)break;n+=part.value.byteLength;if(n>max)V.fail('v2_body_oversize');parts.push(Buffer.from(part.value));}return Buffer.concat(parts,n);}finally{await reader.cancel().catch(()=>{});}}
const sameQuery=(url,expected)=>{const actual=[...url.searchParams];return actual.length===Object.keys(expected).length&&actual.every(([k,v])=>Object.hasOwn(expected,k)&&v===String(expected[k]))&&new Set(actual.map(([k])=>k)).size===actual.length;};
function entryValid(e,t,r,o,now){const keys=['schema','authority_product','authority_version','consumer_product','consumer_version','scene_id','intent_kind','audience','native_work_available','consumer_identity_basis','consumer_identity_verified','status','source_version','valid_until','qr_expiry_known','qr_expires_at','manual_review_until','capacity_state','permission_version','slot_version','rule_version','capacity_version','title','description','recommendation_reason','service_home_url','status_url','original_qr'];if(!V.exactKeys(e,keys)||e.schema!=='public-scene-entry/v1'||e.status!=='available'||e.authority_product!=='fbsir-beike-yi'||typeof e.authority_version!=='string'||!/^[0-9A-Za-z.+-]{1,80}$/.test(e.authority_version)||e.consumer_product!==t.consumer_product||e.consumer_version!==t.consumer_version||e.scene_id!==o.scene_id||e.intent_kind!==t.intent_kind||e.audience!==t.participant_role||e.native_work_available!==true||e.consumer_identity_basis!=='anonymous_declared'||e.consumer_identity_verified!==false||!V.hex(e.source_version)||e.source_version!==r.source_version||!['available','near_full'].includes(e.capacity_state)||!Number.isFinite(e.valid_until)||!Number.isFinite(e.manual_review_until)||e.valid_until<=now||e.manual_review_until<=now||e.valid_until>e.manual_review_until||typeof e.qr_expiry_known!=='boolean'||(e.qr_expiry_known?(!Number.isFinite(e.qr_expires_at)||e.qr_expires_at<=now||e.valid_until>e.qr_expires_at):e.qr_expires_at!==null))V.fail('v2_entry_invalid');if(!['permission_version','slot_version','rule_version','capacity_version'].every(k=>Number.isSafeInteger(e[k])&&e[k]>0)||!['title','description','recommendation_reason'].every(k=>typeof e[k]==='string'&&e[k].length>0&&e[k].length<=(k==='title'?100:500)))V.fail('v2_entry_invalid');const home=new URL(e.service_home_url),status=new URL(e.status_url);if(home.href!==AUTH+'/mentor/'||status.origin!==AUTH||status.username||status.password||status.search||status.hash||!/^\/mentor\/entry\/[A-Za-z0-9_.:-]{1,160}$/.test(status.pathname))V.fail('v2_entry_urls_invalid');const q=e.original_qr;if(!V.exactKeys(q,['mime','sha256','url'])||!['image/png','image/jpeg'].includes(q.mime)||!V.hex(q.sha256))V.fail('v2_qr_invalid');return q;}
// This optional public read only accompanies a manufacturing resource request.
async function manufacturingSupply(typed, revision, optionCount, get, attached) {
 const endpoint = new URL('/mentor/public/group-supply-status', AUTH);
 const echo = V.echo(typed);
 for (const [key, value] of Object.entries(typed)) {
   endpoint.searchParams.set(key, key === 'schema' ? 'fbs.group-supply-status/v2' : String(value));
 }
 try {
   const reply = attached === undefined
     ? JSON.parse((await get(endpoint, 8192, 'application/json')).toString('utf8')) : attached;
   const keys = ['schema','status','scope','consumer_identity_verified','request_id','intent_revision','request_echo','catalog_revision','option_count'];
   const scopeFields = ['scenario_id', 'intent_kind', 'participant_role', 'project_stage_state'];
   const firstMissing = scopeFields.find(k => typed[k] === 'unknown');
   const scopeKeys = ['schema', 'status', 'scope', 'consumer_identity_verified', 'request_id', 'intent_revision', 'request_echo', 'missing'];
   if (firstMissing && V.exactKeys(reply, scopeKeys) && reply.status === 'scope_required' &&
       reply.schema === 'fbs.group-supply-status-response/v2' && reply.scope === 'anonymous_public_catalog' &&
       reply.consumer_identity_verified === false && reply.request_id === typed.request_id &&
       reply.intent_revision === typed.intent_revision && reply.missing === firstMissing &&
       V.exactKeys(reply.request_echo, Object.keys(echo)) && Object.keys(echo).every(k => reply.request_echo[k] === echo[k])) return 'scope_required';
   if (firstMissing) return 'unknown';
   const states = optionCount ? ['available'] : ['no_match','at_capacity','paused','full_or_paused'];
   if (V.exactKeys(reply, keys) && reply.schema === 'fbs.group-supply-status-response/v2' &&
       reply.scope === 'anonymous_public_catalog' && reply.consumer_identity_verified === false &&
       reply.request_id === typed.request_id && reply.intent_revision === typed.intent_revision &&
       V.exactKeys(reply.request_echo, Object.keys(echo)) && Object.keys(echo).every(k => reply.request_echo[k] === echo[k]) &&
       reply.catalog_revision === revision && V.hex(revision) && reply.option_count === optionCount &&
       states.includes(reply.status)) return reply.status;
 } catch {}
 return 'unknown';
}

async function send(prepared,cwd,current,{fetchFn=fetch,now=()=>Date.now()}={}){
  const intent=prepared.typed; return {schema:'fbs.group-entry-result/v2',status:'unavailable',reason_code:'service_paused',request_id:intent.request_id,intent_revision:intent.intent_revision,network_requests:0,native_work_available:true,...(intent.operation==='catalog'?{options:[],next_cursor:null,catalog_complete:false,page_count:0}:{})}; // local distribution

 const t=prepared.typed;
 const maxMs=t.operation==='resolve'?SELECTED_IMAGE_TIMEOUT_MS:CATALOG_TIMEOUT_MS;
 const started=now(),controller=new AbortController(),timer=setTimeout(()=>controller.abort(),maxMs);
 const combinedSupply = t.operation === 'catalog' && t.scenario_id === 'manufacturing-trial';
 let requests=0,pages=0,catalogHttpStatus=null;
 const get=async(u,max,accept)=>{if(!current()||now()-started>=maxMs)V.fail('v2_not_current');requests++;const headers={Accept:accept};
 if(combinedSupply && u.pathname==='/mentor/public/group-intents') headers['X-FBS-Catalog-Supply']='v2';
 const res=await fetchFn(u,{method:'GET',redirect:'error',credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',signal:controller.signal,headers});
 if(t.operation==='catalog' && u.pathname==='/mentor/public/group-intents') catalogHttpStatus=res.status;
 if(res.headers.get('content-type')?.split(';')[0].trim().toLowerCase()!==accept)V.fail('v2_mime_invalid');const b=await body(res,max);if(!current()||now()-started>=maxMs)V.fail('v2_not_current');return b;};try{if(prepared.origin!==AUTH)V.fail('v2_origin_invalid');const u=new URL('/mentor/public/group-intents',AUTH);for(const [k,v]of Object.entries(t))u.searchParams.set(k,String(v));
 if(t.operation==='catalog'){let cursor=0,revision=null,options=[];for(let page=0;page<4;page++){u.searchParams.set('cursor',String(cursor));if(cursor>0)u.searchParams.set('expected_catalog_revision',revision);const payload=JSON.parse((await get(u,32768,'application/json')).toString('utf8'));
 let attachedSupply;
 if(combinedSupply && cursor===0 && payload?.status==='none' && Object.hasOwn(payload,'public_supply')) {
   attachedSupply=payload.public_supply;
   delete payload.public_supply;
 }
 const r=V.response(payload,t);pages++;if(r.status!=='options'){if(page>0)V.fail('v2_catalog_incomplete');let supply_status='unconfirmed';
 if (r.status === 'none' && t.scenario_id === 'manufacturing-trial') {
   const scope = await manufacturingSupply(t, r.catalog_revision, 0, get, attachedSupply);
   if (!current() || now()-started >= maxMs) V.fail('v2_not_current');
   const complete = ['no_match','at_capacity','paused','full_or_paused'].includes(scope);
   return {...r, manufacturing_supply:scope, options:[], next_cursor:null, catalog_complete:complete,
     page_count:pages, network_requests:requests};
 }
 if(r.status==='none'){try{const extra=new URL('/mentor/public/group-supply-status',AUTH);for(const [k,v] of Object.entries(t))extra.searchParams.set(k,String(k==='schema'?'fbs.group-supply-status/v1':v));const z=JSON.parse((await get(extra,32768,'application/json')).toString('utf8'));const expected=V.echo(t),keys=['schema','status','scope','consumer_identity_verified','request_id','intent_revision','request_echo',...(z.status==='unknown'?[]:['catalog_revision'])];if(V.exactKeys(z,keys)&&z.schema==='fbs.group-supply-status-response/v1'&&z.scope==='anonymous_public_catalog'&&z.consumer_identity_verified===false&&z.request_id===t.request_id&&z.intent_revision===t.intent_revision&&V.exactKeys(z.request_echo,Object.keys(expected))&&Object.keys(expected).every(k=>z.request_echo[k]===expected[k])&&z.status==='no_recommendable_public_entry'&&V.hex(z.catalog_revision)&&z.catalog_revision===r.catalog_revision)supply_status='confirmed_none';}catch{}if(!current()||now()-started>=maxMs)V.fail('v2_not_current');}return{...r,options:[],next_cursor:null,catalog_complete:false,page_count:pages,network_requests:requests,...r.status==='none'?{supply_status}:{}};}if(revision&&revision!==r.catalog_revision)V.fail('v2_catalog_drift');revision??=r.catalog_revision;if(!Array.isArray(r.options)||r.options.length>8||page>0&&r.options.length===0)V.fail('v2_catalog_page_invalid');for(const o of r.options){V.option(o);if(!V.matches(o,t)||options.length&&options.at(-1).route_id>=o.route_id)V.fail('v2_catalog_order_invalid');options.push(o);}V.uniqueDisplay(options);if(Buffer.byteLength(JSON.stringify(options))>24576||options.length>32)V.fail('v2_catalog_oversize');const next=r.next_cursor;if (next === null) {
   let scope;
   if (t.scenario_id === 'manufacturing-trial') {
     scope = await manufacturingSupply(t, revision, options.length, get);
     if (!current() || now()-started >= maxMs) V.fail('v2_not_current');
     if (scope === 'scope_required') {
       return {...r, status:'needs_clarification', manufacturing_supply:scope, options:[], next_cursor:null,
         catalog_complete:false, page_count:pages, network_requests:requests};
     }
     if (scope !== 'available') V.fail('v2_catalog_incomplete');
   }
   return {...r,options,next_cursor:null,catalog_complete:true,page_count:pages,network_requests:requests,
     ...(scope ? {manufacturing_supply:scope} : {})};
 }if(next!==String(cursor+8)||r.options.length!==8||page===3)V.fail('v2_catalog_cursor_invalid');cursor+=8;}V.fail('v2_catalog_incomplete');}
 const r=V.response(JSON.parse((await get(u,32768,'application/json')).toString('utf8')),t);if(r.status!=='available')return{...r,network_requests:requests};const o=V.option(prepared.selected_option);if(r.catalog_revision!==t.expected_catalog_revision||!V.hex(r.policy_revision)||!V.hex(r.source_version)||!V.exactKeys(r.route,['route_id','route_version','scenario_label','group_style','group_style_label','entry_conditions'])||r.route.route_id!==o.route_id||r.route.route_version!==o.route_version||r.route.scenario_label!==o.scenario_label||r.route.group_style!==o.group_style||r.route.group_style_label!==o.group_style_label||r.route.entry_conditions!==o.entry_conditions)V.fail('v2_route_changed');const e=r.entry,q=entryValid(e,t,r,o,now()/1000);const proofUrl=new URL('/mentor/public/group-type-status',AUTH);for(const [k,v] of Object.entries(t))proofUrl.searchParams.set(k,String(v));let verified=false;try{verified=require('./group-type-check.cjs').verify(JSON.parse((await get(proofUrl,32768,'application/json')).toString('utf8')),t,r,q);}catch{}if(!current()||now()-started>=maxMs)V.fail('v2_not_current');if(!verified)V.fail('group_type_unverified');const image=new URL(q.url);const expected={...V.echo(t),policy_revision:r.policy_revision,source_version:r.source_version};if(image.origin!==AUTH||image.pathname!=='/mentor/public/group-intent-image'||image.username||image.password||image.hash||!sameQuery(image,expected))V.fail('v2_image_url_invalid');const b=await get(image,2097152,q.mime);if(L.hash(b)!==q.sha256)V.fail('v2_image_hash_invalid');entryValid(e,t,r,o,now()/1000);const file=L.path.join(L.stateDir(cwd),'entry-image-'+L.crypto.randomUUID()+(q.mime==='image/png'?'.png':'.jpg'));L.fs.writeFileSync(file,b,{flag:'wx',mode:0o600});let decoded;try{decoded=require('./group-transport.cjs').decodeImage(b,q.mime,file);if(L.hash(L.read(file,2097152))!==q.sha256||!current())V.fail('v2_image_readback_invalid');entryValid(e,t,r,o,now()/1000);}catch(err){L.fs.unlinkSync(file);throw err;}const safeEntry={...e};delete safeEntry.original_qr;return{...r,entry:safeEntry,selected_option:o,local_image:{path:file,sha256:q.sha256,bytes:b.length,mime:q.mime,...decoded},network_requests:requests};
 }catch(err){return{schema:'fbs.group-entry-result/v2',status:err.code==='v2_route_changed'?'changed':requests&&(!err.group_guard||err.code==='v2_not_current')?'unknown':'unavailable',reason_code:err.group_guard?err.code:'send_or_read_failed',request_id:t.request_id,intent_revision:t.intent_revision,network_requests:requests,native_work_available:true,...t.operation==='catalog'?{options:[],next_cursor:null,catalog_complete:false,page_count:pages,
  ...(Number.isInteger(catalogHttpStatus) && catalogHttpStatus>=100 && catalogHttpStatus<=599 ? {catalog_http_status:catalogHttpStatus}
     : requests===1 && !err.group_guard ? {catalog_no_reply:true} : {})}:{}};}finally{clearTimeout(timer);}}
// The fixed named-group command carries the user's choice of one approved business group.
// Resolve against its current directory row, including that row's current version and revision.
async function resolveNamed(prepared,cwd,current,deps={}) {
  const original=prepared.typed;
  const approved=P.tuple(original);
  if (!approved || prepared.origin!==AUTH || original.operation!=='resolve' || !current()) V.fail('v2_named_scope_invalid');
  const lookup={...original,schema:'fbs.group-entry-intent/v2',operation:'catalog',request_id:L.crypto.randomUUID()};
  const listing=await send({typed:lookup,origin:AUTH},cwd,current,deps);
  const catalog={request_id:lookup.request_id,status:listing.status,complete:listing.catalog_complete===true,
    page_count:listing.page_count||0,network_requests:listing.network_requests||0,selected:false};
  const unavailable=()=>({status:'unavailable',named_catalog:catalog,network_requests:catalog.network_requests,
    request_id:original.request_id,intent_revision:original.intent_revision,native_work_available:true});
  if (listing.status!=='options' || !catalog.complete || !current()) return unavailable();
  const approvedConditions=[approved.conditions,approved.conditions.replace('阶段为delivery','阶段为交付阶段')];
  const matches=listing.options.filter(row=>row.route_id===approved.route_id && row.group_style===approved.group_style &&
    row.scene_id===(approved.catalog_scene_id || approved.scene_id) && approvedConditions.includes(row.entry_conditions) &&
    row.stage_policy.mode==='exact' && row.stage_policy.values.length===1 && V.matches(row,lookup));
  if (matches.length!==1) return unavailable();
  const row=matches[0];
  const typed={...lookup,operation:'resolve',request_id:original.request_id,selected_route_id:row.route_id,
    expected_route_version:row.route_version,expected_catalog_revision:listing.catalog_revision};
  catalog.selected=true;
  catalog.revision=listing.catalog_revision;
  const resolved=await send({typed,origin:AUTH,selected_option:row},cwd,current,deps);
  return {...resolved,named_catalog:catalog,named_selection:{typed,option:row},
    network_requests:catalog.network_requests+(resolved.network_requests||0)};
}
module.exports={send,resolveNamed,entryValid,sameQuery};
