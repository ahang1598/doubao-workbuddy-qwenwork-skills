import fs from 'node:fs';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {availableParallelism,platform,totalmem} from 'node:os';
const run=promisify(execFile), GiB=1024**3;

export function memoryBytes(text,os,total) {
  if(os==='linux') {const m=/^MemAvailable:\s*(\d+)\s+kB/m.exec(text);return m?Number(m[1])*1024:null;}
  if(os==='darwin') {const m=/System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%/.exec(text);return m&&Number(m[1])<=100?total*Number(m[1])/100:null;}
  if(os==='win32') {const m=/^\s*(\d+)\s*$/.exec(text);return m?Number(m[1]):null;}
  return null;
}
// Static resource estimate, not a benchmark or a guarantee of linear speedup.
export function workerMemory({engine='remotion',width=1920,height=1080}={}) {
  const pixels=Math.max(1,width*height);
  return engine==='three'?GiB+pixels*512:512*1024**2+pixels*(engine==='remotion'?256:192);
}
export function chooseConcurrency({cpus,availableBytes,totalBytes,engine,width,height}) {
  const cap=Math.max(1,Math.floor(cpus)||1);
  if(!Number.isFinite(availableBytes)||availableBytes<0)return Math.min(2,cap);
  const reserve=Math.max(GiB,Math.min(2*GiB,(totalBytes||availableBytes)*.05));
  return Math.max(1,Math.min(cap,Math.floor((availableBytes-reserve)/workerMemory({engine,width,height}))));
}
export async function runtimeResources(options={}) {
  const os=platform(),totalBytes=totalmem(),cpus=availableParallelism();
  let text='',source='fallback';
  try {
    if(os==='darwin'){text=(await run('/usr/bin/memory_pressure',['-Q'],{timeout:1500})).stdout;source='memory_pressure';}
    else if(os==='linux'){text=fs.readFileSync('/proc/meminfo','utf8');source='MemAvailable';}
    else if(os==='win32'){text=(await run('powershell.exe',['-NoProfile','-NonInteractive','-Command','(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory * 1KB'],{timeout:1500})).stdout;source='FreePhysicalMemory';}
  }catch {source='fallback';}
  const availableBytes=memoryBytes(text,os,totalBytes);
  return {cpus,totalBytes,availableBytes,source:availableBytes===null?'fallback':source,
    estimatedWorkerBytes:workerMemory(options),concurrency:chooseConcurrency({cpus,totalBytes,availableBytes,...options})};
}

// Only explicit memory exhaustion is eligible for an automatic smaller retry.
export function isMemoryFailure(text) {
  return /(?:javaScript heap out of memory|allocation failed.{0,100}(?:heap|memory)|std::bad_alloc|cannot allocate memory|out of memory|ENOMEM|OOMKilled)/i.test(text);
}
