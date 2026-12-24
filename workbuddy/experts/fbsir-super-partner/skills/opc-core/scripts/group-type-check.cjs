'use strict';
const V=require('./group-v2.cjs');
function normalized(x){return JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.entries(v).sort(([a],[b])=>a.localeCompare(b))):v);}
function verify(proof,typed,result,image){
 const isV2=typed.schema==='fbs.group-entry-intent/v2';
 const keys=['schema','status','request_echo','group_type','policy_revision','source_version','image_sha256',...(isV2?['catalog_revision']:[])];
 const expected=isV2?V.echo(typed):Object.fromEntries(Object.entries(typed).filter(([k])=>k!=='expected_policy_revision'));
 return V.exactKeys(proof,keys)&&proof.schema==='fbs.upstream-type-status/v1'&&proof.status==='verified'&&proof.group_type==='official_upstream'&&
  V.exactKeys(proof.request_echo,Object.keys(expected))&&normalized(proof.request_echo)===normalized(expected)&&
  proof.policy_revision===result.policy_revision&&proof.source_version===result.source_version&&proof.image_sha256===image.sha256&&
  (!isV2||proof.catalog_revision===result.catalog_revision);
}
module.exports={verify};
