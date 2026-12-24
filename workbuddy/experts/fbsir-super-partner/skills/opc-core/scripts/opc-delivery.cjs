'use strict';
const f=require('./opc-files.cjs'),project=require('./opc-project.cjs'),docx=require('./opc-docx.cjs');
function policy(projectPath,spec) {
  project.load(projectPath);
  if(!f.ref(spec.artifact_ref)||!Number.isSafeInteger(spec.version)||spec.version<1||typeof spec.reader!=='string'||spec.reader.length>160||!spec.reader)throw f.error('artifact_contract_invalid');
  if(!Array.isArray(spec.formats)||!spec.formats.length||new Set(spec.formats).size!==spec.formats.length)throw f.error('formats_required');
  if(spec.formats.some(v=>!['md','docx'].includes(v)))throw f.error('requested_format_unsupported_no_silent_fallback');
  if(!spec.reader_review||spec.reader_review.confirmed!==true||!f.ref(spec.reader_review.basis_ref))throw f.error('reader_scope_review_required');
  if(!Array.isArray(spec.sources)||!spec.sources.length||spec.sources.length>16)throw f.error('approved_sources_required');
  const sources=spec.sources.map(s=>{
    if(!s||!Array.isArray(s.allowed_readers)||!s.allowed_readers.includes(spec.reader)||!/^[a-f0-9]{64}$/.test(s.sha256||''))throw f.error('source_reader_scope_rejected');
    const b=f.read(projectPath,s.path,2*1024*1024);if(f.hash(b)!==s.sha256)throw f.error('source_version_changed');
    return {path:s.path,sha256:s.sha256,allowed_readers:s.allowed_readers};
  });
  const markers=spec.private_markers||[];
  if(!Array.isArray(markers)||markers.length>32||markers.some(m=>typeof m!=='string'||m.length<2||m.length>256))throw f.error('private_markers_invalid');
  return {sources,markers};
}
function generate(projectPath,spec,providedContent=null,parentBefore=null) {
  const {sources,markers}=policy(projectPath,spec),content=providedContent===null?f.text(projectPath,spec.draft,262144):providedContent;
  const selectedDraft=providedContent===null?spec.draft:spec.parent?.path;
  if(!sources.some(s=>f.path.resolve(projectPath,s.path)===f.path.resolve(projectPath,selectedDraft||'')))throw f.error('draft_or_parent_reader_scope_required');
  if(!content.trim()||content.includes('\uFFFD'))throw f.error('draft_text_invalid');
  // Refuse an already unreadable/full receipt history before generating outputs.
  const initialHistory=project.versions(projectPath,'deliveries');project.requireAppend(initialHistory,'deliveries');
  const base='outputs/'+spec.artifact_ref+'-v'+String(spec.version).padStart(3,'0');
  if(markers.some(m=>content.includes(m)||base.includes(m)))throw f.error('private_marker_detected');
  const pieces=spec.formats.map(format=>({format,path:base+'.'+format,bytes:format==='md'?Buffer.from(content):docx.make(content)}));
  for(const p of pieces) {
    const target=f.selected(projectPath,p.path,{mustExist:false,createParents:true});if(f.fs.existsSync(target))throw f.error('output_already_exists_new_version_required');
    if(p.format==='docx'&&docx.inspect(p.bytes,markers).private_marker_detected)throw f.error('private_marker_detected');
  }
  const results=[];
  for(const p of pieces) {
    try {results.push({...f.writeNew(projectPath,p.path,p.bytes),requested_format:p.format,produced_format:p.format,editable:true,
      generation_state:'generated',structure_readback_state:p.format==='docx'?(docx.inspect(f.read(projectPath,p.path,8*1024*1024),markers),'passed'):'passed',
      visual_review_state:p.format==='docx'?'not_done':'not_applicable',completion_state:p.format==='docx'?'visual_review_not_done':'read_back_requires_content_review'});}
    catch(e){
      let observed={};try{const b=f.read(projectPath,p.path,8*1024*1024);observed={bytes:b.length,sha256:f.hash(b)};}catch(_){}
      results.push({path:p.path,...observed,requested_format:p.format,produced_format:null,generation_state:'failed_or_unverified',completion_state:'incomplete',error:e.code||'file_generation_failed',...(e.file_recovery?{file_recovery:e.file_recovery}:{})});
    }
  }
  let parentReadback=null;
  if(parentBefore!==null) {
    parentReadback={path:spec.parent.path,before:{bytes:parentBefore.length,sha256:f.hash(parentBefore)},after:null,unchanged:false};
    try {const observed=f.read(projectPath,spec.parent.path,262144);parentReadback.after={bytes:observed.length,sha256:f.hash(observed)};parentReadback.unchanged=observed.equals(parentBefore);}
    catch(e){parentReadback.error=e.code||'parent_readback_failed';}
  }
  const parentFailed=parentReadback!==null&&!parentReadback.unchanged,failures=[];
  const sourceReadback=sources.map(source=>{
    const result={path:source.path,expected_sha256:source.sha256,actual:null,unchanged:false};
    try{const b=f.read(projectPath,source.path,2*1024*1024);result.actual={bytes:b.length,sha256:f.hash(b)};result.unchanged=result.actual.sha256===source.sha256;if(!result.unchanged)result.error='source_version_changed';}
    catch(e){result.error=e.code||'source_readback_failed';}
    if(result.error)failures.push({stage:'source_readback',path:source.path,error:result.error});
    return result;
  });
  let history=initialHistory,historyError=null;
  try {history=project.versions(projectPath,'deliveries');project.requireAppend(history,'deliveries');}
  catch(e){historyError=e;failures.push({stage:'delivery_history_readback',error:e.code||'delivery_history_readback_failed',...(e.project_diagnostic?{project_diagnostic:e.project_diagnostic}:{})});}
  const receiptPath=historyError?'.opc/delivery-recovery/recovery_'+f.crypto.randomUUID()+'.json':'.opc/deliveries/v'+String(history.length+1).padStart(6,'0')+'.json';
  const receipt={schema:'opc-delivery/v1',product_id:f.PRODUCT,version:history.length+1,artifact_ref:spec.artifact_ref,artifact_version:spec.version,
    reader:spec.reader,reader_review:spec.reader_review,approved_sources:sources,parent:spec.parent||null,user_edit_anchors:spec.user_edit_anchors||[],files:results,
    ...(parentReadback?{parent_readback:parentReadback}:{}),
    source_readback:sourceReadback,readback_failures:failures,receipt_path:receiptPath,receipt_kind:historyError?'recovery_only':'delivery',
    source_files_unchanged:!parentFailed&&sourceReadback.every(s=>s.unchanged),semantic_review:'required',reader_scope_evidence:'explicit_caller_selection_not_semantic_deidentification_proof',
    completion_state:parentFailed?'parent_original_changed':failures.length||results.some(r=>r.completion_state==='incomplete')?'partial':'generated_readback_requires_content_and_visual_review',user_acceptance:'not_observed',adoption:'not_observed',created_at:new Date().toISOString()};
  let receiptReadback;
  try{receiptReadback=f.writeNew(projectPath,receiptPath,receipt);}
  catch(e){e.partial_result={...receipt,completion_state:parentFailed?'parent_original_changed':'partial',receipt_write:{status:'failed',error:e.code||'receipt_write_failed'}};e.recovery='产物状态见partial_result；回执保存失败，先核已有文件与暂存文件，明确新版本后补齐，不覆盖或自动重放。';throw e;}
  receipt.receipt_readback=receiptReadback;
  if(parentFailed){const e=f.error('parent_original_changed');e.partial_result=receipt;e.recovery='父稿变化或无法读回，停止成功声明；保留失败产物与已知基线，先核原因，不自动覆盖或恢复父稿。';throw e;}
  if(failures.length){const e=f.error(historyError?'delivery_history_readback_failed':'source_readback_failed');e.partial_result=receipt;e.recovery='已知产物和失败阶段见partial_result；先核原来源、历史记录与receipt_path，明确新版本后接续，不覆盖现存产物。';throw e;}
  return receipt;
}
function patch(projectPath,spec) {
  if(!spec.parent||typeof spec.parent.path!=='string'||!/^[a-f0-9]{64}$/.test(spec.parent.sha256||'')||!spec.parent.path.endsWith('.md'))throw f.error('selected_markdown_parent_required');
  if(!Array.isArray(spec.replacements)||!spec.replacements.length||spec.replacements.length>16||!Array.isArray(spec.user_edit_anchors))throw f.error('explicit_patch_scope_required');
  const original=f.text(projectPath,spec.parent.path,262144);if(f.hash(original)!==spec.parent.sha256)throw f.error('parent_changed');
  let revised=original;
  for(const r of spec.replacements) {
    if(!r||typeof r.before!=='string'||!r.before||typeof r.after!=='string'||revised.split(r.before).length!==2)throw f.error('patch_anchor_not_unique');
    revised=revised.replace(r.before,()=>r.after);
  }
  for(const anchor of spec.user_edit_anchors)if(typeof anchor!=='string'||!original.includes(anchor)||!revised.includes(anchor))throw f.error('protected_user_edit_changed');
  return generate(projectPath,spec,revised,Buffer.from(original));
}
if(require.main===module){try{const {command,opts}=f.parse(process.argv.slice(2));if(!['generate','patch'].includes(command))throw f.error('command_unknown');console.log(JSON.stringify(command==='patch'?patch(opts.project,f.input(opts)):generate(opts.project,f.input(opts))));}catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}}
module.exports={generate,patch};
