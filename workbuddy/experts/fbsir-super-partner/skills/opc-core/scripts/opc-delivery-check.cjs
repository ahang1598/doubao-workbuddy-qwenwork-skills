'use strict';
const f=require('./opc-files.cjs'),docx=require('./opc-docx.cjs');
function check(project,spec) {
  if(!spec||!Array.isArray(spec.files)||!spec.files.length||spec.files.length>16||!Array.isArray(spec.private_markers)||spec.private_markers.length>32||spec.private_markers.some(m=>typeof m!=='string'||m.length<2||m.length>256))throw f.error('delivery_policy_invalid');
  const results=spec.files.map(name=>{
    const b=f.read(project,name,8*1024*1024),extension=f.path.extname(name).toLowerCase();let scan;
    if(extension==='.docx')scan=docx.inspect(b,spec.private_markers);
    else if(['.md','.txt','.json','.csv'].includes(extension)){const s=b.toString('utf8');if(!Buffer.from(s).equals(b))throw f.error('utf8_required');scan={private_marker_detected:spec.private_markers.some(m=>s.includes(m)),scope:'complete_selected_text'};}
    else throw f.error('format_requires_separate_reader');
    return {path:name,bytes:b.length,sha256:f.hash(b),...scan,private_marker_detected:scan.private_marker_detected||spec.private_markers.some(m=>name.includes(m))};
  });
  return {kind:'opc-delivery-check/v1',passed:results.every(r=>!r.private_marker_detected),files:results,human_reader_scope_review_required:true,semantic_review_required:true,visual_review_not_inferred:true,side_effects:{file_writes:0,network_requests:0,credential_reads:0}};
}
if(require.main===module){try{const {opts}=f.parse(process.argv.slice(2),'check'),r=check(opts.project,f.input(opts));console.log(JSON.stringify(r));if(!r.passed)process.exitCode=2;}catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}}
module.exports={check};
