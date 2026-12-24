// Read-only process/package facts. Never inspect credentials, spawn or use the network.
const fs=require('node:fs');
const path=require('node:path');

// Interpret startup flags without exposing NODE_OPTIONS or starting a process.
// Node applies its environment default, then NODE_OPTIONS, then CLI options.
function optionWords(value) {
  const words=[];let word='',quoted=false,started=false;
  for(let i=0;i<value.length;i++) {
    const c=value[i];
    if(c==='\\'&&quoted) {if(++i===value.length)return [];word+=value[i];started=true;}
    else if(c==='"')quoted=!quoted;
    else if(c===' '&&!quoted) {if(started)words.push(word);word='';started=false;}
    else {word+=c;started=true;}
  }
  if(quoted)return [];
  if(started)words.push(word);
  return words;
}

function startupFlagEnabled(flag,environmentName,args=process.execArgv,environment=process.env) {
  let enabled=environment[environmentName]==='1';
  const valueOptions=new Set(['--title','--require','--import','--eval','--print','-r','-e','-p']);
  for(const list of [optionWords(environment.NODE_OPTIONS||''),args]) {
    for(let i=0;i<list.length;i++) {
      const option=list[i].replace(/_/g,'-');
      if(valueOptions.has(option)){i++;continue;}
      if(option==='--'+flag)enabled=true;
      else if(option==='--no-'+flag)enabled=false;
    }
  }
  return enabled;
}

function assess({platform,arch,version,fetchAvailable,timeoutAvailable,proxyFlagAvailable,expectedExecution='unknown'}) {
  const parts=/^v?(\d+)\.(\d+)\.(\d+)/.exec(version||'');
  const major=parts?Number(parts[1]):0,minor=parts?Number(parts[2]):0;
  const supportedLine=(major===22&&minor>=21)||(major===24&&minor>=5)||major>=25;
  return {platform,arch,node_version:version,node_line_eligible:supportedLine,
    service_runtime_eligible:false,service_paused:true,
    APIs:{fetch:Boolean(fetchAvailable),abort_timeout:Boolean(timeoutAvailable),env_proxy_flag:Boolean(proxyFlagAvailable)},
    expected_execution:['desktop','cloud','unknown'].includes(expectedExecution)?expectedExecution:'unknown',
    actual_execution_location:'not_verified',
    credential_provider:expectedExecution==='cloud'?'cloud_secure_channel_not_verified':platform==='win32'?'windows_dpapi':platform==='darwin'?'macos_keychain':'secure_store_not_configured',
    credential_provider_runtime_verified:false,native_workbuddy_account_verified:false};
}

function hookProject(input,environment,platform=process.platform) {
  let value,source;
  if(typeof input.cwd==='string'&&input.cwd.trim()) {value=input.cwd;source='hook_input';}
  else if(typeof environment.CODEBUDDY_PROJECT_DIR==='string'&&environment.CODEBUDDY_PROJECT_DIR.trim()) {value=environment.CODEBUDDY_PROJECT_DIR;source='host_project_environment';}
  else return {directory:null,source:'not_supplied'};
  if(platform==='win32')value=value.replace(/^\/([A-Za-z])\//,(_,drive)=>drive.toUpperCase()+':/');
  const paths=platform==='win32'?path.win32:path.posix;
  if(!paths.isAbsolute(value))return {directory:null,source:'non_absolute_rejected'};
  // A Windows root-relative path depends on the inherited drive, not the project.
  if(platform==='win32'&&paths.parse(paths.normalize(value)).root==='\\')return {directory:null,source:'drive_relative_rejected'};
  return {directory:paths.normalize(value),source};
}

function collect({expectedExecution='unknown'}={}) {
  const root=path.resolve(__dirname,'../../..');
  let product={identity_valid:false};
  try {
    const manifest=JSON.parse(fs.readFileSync(path.join(root,'.codebuddy-plugin/plugin.json'),'utf8'));
    product={product_id:manifest.name,version:manifest.version,
      identity_valid:['name','plugin','agentName'].every(k=>manifest[k]==='fbsir-super-partner'),
      runtime_package_layout:path.basename(root)==='fbsir-super-partner'?'package_root':path.basename(path.dirname(root))==='fbsir-super-partner'&&path.basename(root)===manifest.version?'versioned_host_cache':'host_managed_other_layout'};
  } catch (_) {product={identity_valid:false};}
  return {kind:'opc_runtime_capabilities_v1',product,
    ...assess({platform:process.platform,arch:process.arch,version:process.version,
      fetchAvailable:typeof fetch==='function',timeoutAvailable:typeof AbortSignal?.timeout==='function',
      proxyFlagAvailable:process.allowedNodeEnvironmentFlags?.has('--use-env-proxy'),expectedExecution}),
    session_reference_present:Boolean(process.env.CODEBUDDY_SESSION_ID),
    project_directory_environment_present:Boolean(process.env.CODEBUDDY_PROJECT_DIR),
    proxy_environment_present:['https_proxy','HTTPS_PROXY','http_proxy','HTTP_PROXY','all_proxy','ALL_PROXY'].some(k=>Boolean(process.env[k])),
    proxy_startup_enabled:startupFlagEnabled('use-env-proxy','NODE_USE_ENV_PROXY'),
    only_all_proxy_configured:Boolean(process.env.all_proxy||process.env.ALL_PROXY)&&!['https_proxy','HTTPS_PROXY','http_proxy','HTTP_PROXY'].some(k=>Boolean(process.env[k])),
    tls_verification_disabled:process.env.NODE_TLS_REJECT_UNAUTHORIZED==='0',
    side_effects:{file_writes:0,network_requests:0,subprocesses:0,credential_reads:0,identity_or_business_writes:0},
    observation_scope:'this_process_only_not_native_host_acceptance'};
}

if(require.main===module) {
  const values=process.argv.slice(2);
  if(values.length&&!(values.length===2&&values[0]==='--expected-execution'&&['desktop','cloud','unknown'].includes(values[1]))) {
    process.stdout.write(JSON.stringify({error:'arguments_invalid'})+'\n');process.exitCode=2;
  } else process.stdout.write(JSON.stringify(collect({expectedExecution:values[1]||'unknown'}))+'\n');
}
module.exports={assess,collect,hookProject,startupFlagEnabled};
