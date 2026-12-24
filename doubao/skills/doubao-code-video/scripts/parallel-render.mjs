import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {spawn} from 'node:child_process';
import {isMemoryFailure} from './runtime-resources.mjs';
export function partitionFrames(start,end,workers){
  const count=Math.min(workers,end-start);if(!Number.isInteger(count)||count<1)throw Error('Positive frame range/workers required');
  return Array.from({length:count},(_,i)=>({start:start+Math.floor((end-start)*i/count),end:start+Math.floor((end-start)*(i+1)/count)}));
}
export async function captureParallel({root,script,start,end,workers,chrome,gl,automatic,previewScale=1}){
  let count=Math.min(workers,end-start);
  for(;;){
    const folder=fs.mkdtempSync(path.join(os.tmpdir(),'cvs-parallel-')),ranges=partitionFrames(start,end,count),children=[],pending=[];
    const all=path.join(folder,'frames');fs.mkdirSync(all);
    try{
      const work=ranges.map(async(range,i)=>{
        const dest=path.join(folder,String(i));
        const args=[script,'--project',root,'--frames',dest,'--start',String(range.start),'--end',String(range.end),'--concurrency','1','--chrome',chrome,...(gl?['--gl',gl]:[]),...(previewScale!==1?['--draft','--scale',String(previewScale)]:[])];
        await new Promise((resolve,reject)=>{
          let diagnostic='';const child=spawn(process.execPath,args,{cwd:root,stdio:['ignore','pipe','pipe']});children.push(child);
          for(const [stream,target] of [[child.stdout,process.stdout],[child.stderr,process.stderr]])stream.on('data',b=>{target.write(b);diagnostic=(diagnostic+b).slice(-32768);});
          child.once('error',reject);child.once('close',code=>code===0?resolve():reject(Object.assign(Error('Parallel capture exited '+code),{diagnostic}))); child.completion=new Promise(done=>{child.once('error',done);child.once('close',done);});
        });
        for(let f=range.start;f<range.end;f++)fs.renameSync(path.join(dest,String(f).padStart(8,'0')+'.png'),path.join(all,String(f).padStart(8,'0')+'.png'));
      });
      pending.push(...work);await Promise.all(work);
      return {directory:all,workers:count,cleanup:()=>fs.rmSync(folder,{recursive:true,force:true})};
    }catch(error){
      for(const child of children)if(child.exitCode===null)child.kill('SIGTERM');
      await Promise.all(children.map(child=>child.completion));await Promise.allSettled(pending);fs.rmSync(folder,{recursive:true,force:true});
      if(!automatic||count<=1||!isMemoryFailure(error.diagnostic||''))throw error;
      count=Math.max(1,Math.floor(count/2));
    }
  }
}
