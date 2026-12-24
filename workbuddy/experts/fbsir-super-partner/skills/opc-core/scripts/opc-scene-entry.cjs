'use strict';
// Public scene metadata only. No project, business client, credentials or session.
const fs=require('node:fs');
const path=require('node:path');
const AUTHORITY='https://api2.u3w.com/mentor/';
const FIELDS=['scene_id','intent_kind','audience','consumer_product','consumer_version'];
const BASE=['schema','authority_product','authority_version','consumer_product','consumer_version',
  'scene_id','intent_kind','audience','native_work_available','consumer_identity_basis','consumer_identity_verified','status'];
const AVAILABLE=['qr_expiry_known','qr_expires_at','manual_review_until','capacity_state','source_version','valid_until','permission_version','slot_version','rule_version',
  'capacity_version','title','description','recommendation_reason','service_home_url','status_url','original_qr'];
const fail=()=>{throw Error('public_scene_response_invalid');};
const exact=(o,keys)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const finite=x=>typeof x==='number'&&Number.isFinite(x)&&x>0;
const integer=x=>Number.isSafeInteger(x)&&x>0;
const short=(x,n)=>typeof x==='string'&&x.length>0&&x.length<=n&&!/[\x00-\x1f\x7f]/.test(x);
// Deployment identity uses a bounded product-version grammar; schema gates the protocol.
function authorityVersion(value){
  if(!short(value,80)||/[^\x20-\x7e]/.test(value))return false;
  const match=/^([1-9]\d{3})\.(0[1-9]|1[0-2])\.(0[1-9]|[12]\d|3[01])\+novice\.([1-9]\d{0,5})(?:\.scene\.([1-9]\d{0,5}))?$/.exec(value);
  if(!match)return false;
  const year=Number(match[1]),month=Number(match[2]),day=Number(match[3]);
  const date=new Date(Date.UTC(year,month-1,day));
  return date.getUTCFullYear()===year&&date.getUTCMonth()===month-1&&date.getUTCDate()===day;
}
function identity(){
  const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'../../../.codebuddy-plugin/plugin.json'),'utf8'));
  if(manifest.name!=='fbsir-super-partner'||manifest.version!=='2026.12.1709')throw Error('scene_consumer_manifest_invalid');
  return {consumer_product:manifest.name,consumer_version:manifest.version};
}
function input(values){
  if(!exact(values,FIELDS)||values.consumer_product!=='fbsir-super-partner'||values.consumer_version!=='2026.12.1709'||
      values.scene_id!=='knowledge-sample-review'||!['need_support','provide_service','collaborate'].includes(values.intent_kind)||
      !['founder','mentor','learner','collaborator'].includes(values.audience))throw Error('public_scene_input_invalid');
  return {...values};
}
function authorityUrl(origin){
  if(origin!==AUTHORITY){const u=new URL(origin);if(u.protocol!=='http:'||!['127.0.0.1','localhost','[::1]'].includes(u.hostname)||u.pathname!=='/mentor/'||u.search||u.hash||u.username||u.password)throw Error('fixture_origin_rejected');}
  return origin;
}
function validate(result,request,now=Date.now()/1000,origin=AUTHORITY){
  authorityUrl(origin);
  const available=result?.status==='available';
  if(!exact(result,available?[...BASE,...AVAILABLE]:BASE)||!['available','unavailable'].includes(result.status)||
      result.schema!=='public-scene-entry/v1'||result.authority_product!=='fbsir-beike-yi'||
      !authorityVersion(result.authority_version)||result.native_work_available!==true||
      result.consumer_identity_basis!=='anonymous_declared'||result.consumer_identity_verified!==false||
      FIELDS.some(k=>result[k]!==request[k]))fail();
  if(!available)return result;
  if(typeof result.qr_expiry_known!=='boolean'||
      (result.qr_expiry_known?(!finite(result.qr_expires_at)||result.qr_expires_at<=now||result.valid_until>result.qr_expires_at):result.qr_expires_at!==null)||
      !finite(result.manual_review_until)||result.valid_until>result.manual_review_until||
      !['available','near_full'].includes(result.capacity_state)||
      !/^[a-f0-9]{64}$/.test(result.source_version)||!finite(result.valid_until)||result.valid_until<=now||
      !['permission_version','slot_version','rule_version','capacity_version'].every(k=>integer(result[k]))||
      !short(result.title,100)||!short(result.description,500)||!short(result.recommendation_reason,500)||
      !exact(result.original_qr,['url','sha256','mime'])||!['image/png','image/jpeg'].includes(result.original_qr.mime)||
      !/^[a-f0-9]{64}$/.test(result.original_qr.sha256))fail();
  const base=new URL(origin),status=new URL(result.status_url),image=new URL(result.original_qr.url);
  if(result.service_home_url!==origin||status.origin!==base.origin||status.username||status.password||status.search||status.hash||
      !/^\/mentor\/entry\/[A-Za-z0-9_.:-]{1,160}$/.test(status.pathname)||
      image.origin!==base.origin||image.pathname!=='/mentor/public/scene-image'||image.hash||image.username||image.password)fail();
  if([...image.searchParams.keys()].length!==6||!exact(Object.fromEntries(image.searchParams),[...FIELDS,'source_version'])||
      FIELDS.some(k=>image.searchParams.get(k)!==request[k])||image.searchParams.get('source_version')!==result.source_version)fail();
  return result;
}
async function lookup(values,{fetchFn=globalThis.fetch,clock=()=>Date.now()/1000,fixtureOrigin}={}){
  return {native_work_available:true,recommend:false,status:'unavailable',reason:'service_paused',network_requests:0};

  const request=input(values),origin=authorityUrl(fixtureOrigin||AUTHORITY);
  const url=new URL('public/scene-entry',origin);
  for(const key of FIELDS)url.searchParams.set(key,request[key]);
  try{
    const response=await fetchFn(url.href,{method:'GET',headers:{Accept:'application/json'},
      credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(8000)});
    if(!response.ok||!/^application\/json(?:;|$)/i.test(response.headers.get('content-type')||''))throw Error('authority_unavailable');
    if(Number(response.headers.get('content-length')||0)>16384)throw Error('authority_response_too_large');
    let total=0;const chunks=[];
    for await(const chunk of response.body){total+=chunk.length;if(total>16384)throw Error('authority_response_too_large');chunks.push(Buffer.from(chunk));}
    const result=validate(JSON.parse(Buffer.concat(chunks).toString('utf8')),request,clock(),origin);
    return {native_work_available:true,recommend:result.status==='available',scene:result};
  }catch{
    return {native_work_available:true,recommend:false,status:'authority_unavailable'};
  }
}
async function main(args){
  const allowed=new Set(['--scene-id','--intent-kind','--audience']);const values={};
  if(args.length!==6)throw Error('scene_arguments_invalid');
  for(let i=0;i<args.length;i+=2){if(!allowed.has(args[i])||Object.hasOwn(values,args[i])||!args[i+1])throw Error('scene_arguments_invalid');values[args[i]]=args[i+1];}
  return lookup({...identity(),scene_id:values['--scene-id'],intent_kind:values['--intent-kind'],audience:values['--audience']});
}
module.exports={input,validate,lookup,identity};
if(require.main===module)main(process.argv.slice(2)).then(r=>process.stdout.write(JSON.stringify(r)+'\n')).catch(()=>{
  process.stdout.write(JSON.stringify({native_work_available:true,recommend:false,status:'scene_input_rejected'})+'\n');process.exitCode=1;
});
