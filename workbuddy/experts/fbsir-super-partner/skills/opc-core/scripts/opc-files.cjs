'use strict';
// Small, product-local file boundary shared by the independent OPC helpers.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const PRODUCT='fbsir-super-partner';
const error=code=>Object.assign(new Error(code),{code});
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const ref=value=>typeof value==='string'&&/^[A-Za-z0-9_.:-]{1,160}$/.test(value);
function root(project) {
  const resolved=path.resolve(project);
  let current=path.parse(resolved).root;
  for(const part of resolved.slice(current.length).split(path.sep).filter(Boolean)) {
    current=path.join(current,part);
    if(fs.lstatSync(current).isSymbolicLink())throw error('project_link_rejected');
  }
  if(!fs.statSync(resolved).isDirectory())throw error('project_directory_required');
  return resolved;
}
function selected(project,relative,{createParents=false,mustExist=true,max=1024*1024}={}) {
  const base=root(project),target=path.resolve(base,relative),rel=path.relative(base,target);
  if(!rel||rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel))throw error('path_outside_selected_project');
  const parts=rel.split(path.sep);let current=base;
  for(let i=0;i<parts.length;i++) {
    current=path.join(current,parts[i]);
    if(fs.existsSync(current)) {
      const info=fs.lstatSync(current);
      if(info.isSymbolicLink())throw error('project_link_rejected');
      if(i<parts.length-1&&!info.isDirectory())throw error('project_directory_required');
      if(i===parts.length-1&&(!info.isFile()||info.nlink!==1||info.size>max))throw error('selected_file_rejected');
    } else if(i<parts.length-1) {
      if(!createParents)throw error('selected_file_missing');
      fs.mkdirSync(current,{mode:0o700});
    } else if(mustExist)throw error('selected_file_missing');
  }
  return target;
}
function read(project,relative,max=1024*1024) {
  const name=selected(project,relative,{max}),before=fs.lstatSync(name);
  const fd=fs.openSync(name,fs.constants.O_RDONLY|(fs.constants.O_NOFOLLOW||0));
  try {
    const after=fs.fstatSync(fd);
    if(after.ino!==before.ino||after.dev!==before.dev||after.nlink!==1||!after.isFile()||after.size>max)throw error('selected_file_changed');
    const bytes=fs.readFileSync(fd);if(bytes.length>max)throw error('selected_file_too_large');return bytes;
  } finally {fs.closeSync(fd);}
}
function text(project,relative,max) {const b=read(project,relative,max),s=b.toString('utf8');if(!Buffer.from(s).equals(b))throw error('utf8_required');return s;}
const json=(p,r,max=65536)=>JSON.parse(text(p,r,max));
function writeNew(project,relative,value) {
  const name=selected(project,relative,{mustExist:false,createParents:true,max:8*1024*1024});
  const bytes=Buffer.isBuffer(value)?value:Buffer.from(typeof value==='string'?value:JSON.stringify(value,null,2)+'\n');
  if(bytes.length>8*1024*1024)throw error('selected_file_too_large');
  if(fs.existsSync(name))throw error('new_file_already_exists');
  const stageRelative=path.join(path.dirname(relative),'.'+path.basename(relative)+'.opc-write-'+crypto.randomUUID()+'.tmp');
  const stage=selected(project,stageRelative,{mustExist:false,max:8*1024*1024});
  let committed=false;
  try {
    // A partial write can only leave a named staging file, never a version JSON.
    fs.writeFileSync(stage,bytes,{flag:'wx',mode:0o600});
    const fd=fs.openSync(stage,fs.constants.O_RDWR|(fs.constants.O_NOFOLLOW||0));
    try {fs.fsyncSync(fd);}finally {fs.closeSync(fd);}
    if(!read(project,stageRelative,8*1024*1024).equals(bytes))throw error('write_readback_mismatch');
    selected(project,relative,{mustExist:false,max:8*1024*1024});
    // Same-directory hard-link publication is atomic and fails if the target exists.
    // Do not fall back to rename, which may overwrite a concurrent version.
    fs.linkSync(stage,name);committed=true;
    fs.unlinkSync(stage);
    const observed=read(project,relative,8*1024*1024);
    if(!observed.equals(bytes))throw error('write_readback_mismatch');
    return {path:relative,bytes:observed.length,sha256:hash(observed)};
  } catch(e) {
    e.file_recovery={target_path:relative,staging_path:stageRelative,publication:committed?'published_readback_incomplete':'not_published'};
    e.recovery='保留原件与具名暂存文件；先核target_path和staging_path的实际字节。未发布时原版本仍有效；不要直接覆盖已有目标。';
    throw e;
  }
}
function parse(argv,defaultCommand) {
  const command=defaultCommand||argv.shift()||'resume',opts={};
  for(let i=0;i<argv.length;i+=2) {
    if(!['--project','--input','--endpoint','--fixture-session'].includes(argv[i])||!argv[i+1]||opts[argv[i].slice(2)])throw error('arguments_invalid');
    opts[argv[i].slice(2)]=argv[i+1];
  }
  if(!opts.project)throw error('selected_project_required');opts.project=root(opts.project);
  return {command,opts};
}
function input(opts) {if(!opts.input)throw error('input_required');return json(opts.project,opts.input);}
function manifest() {
  const packageRoot=path.resolve(__dirname,'../../..'),bytes=fs.readFileSync(path.join(packageRoot,'.codebuddy-plugin/plugin.json'));
  const m=JSON.parse(bytes);
  if(!['name','plugin','agentName'].every(k=>m[k]===PRODUCT)||typeof m.version!=='string'||!/^[A-Za-z0-9_.:+-]{1,100}$/.test(m.version))throw error('package_identity_mismatch');
  return {product_id:PRODUCT,version:m.version,manifest_sha256:hash(bytes)};
}
function outputFailure(err) {return {error:err.code||'operation_not_completed',operation_id:err.operation_id||null,recovery:err.recovery||null,...(err.partial_result?{partial_result:err.partial_result}:{}),...(err.file_recovery?{file_recovery:err.file_recovery}:{}),...(err.project_diagnostic?{project_diagnostic:err.project_diagnostic}:{})};}
module.exports={fs,path,crypto,PRODUCT,error,hash,ref,root,selected,read,text,json,writeNew,parse,input,manifest,outputFailure};
