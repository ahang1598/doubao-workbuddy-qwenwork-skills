import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {assertSourceIdentity,hash} from './contract.mjs';
export async function buildReference(root){
  const identity=assertSourceIdentity(root),p=identity.plan;
  const ink=p.reference==='mojing-v2';
  const entry=`import {${ink?'createInkExperience':'createHomeExperience'} as factory} from './renderer/${ink?'ink':'home'}.js';import {installCapture} from './scripts/capture-controller.js';const plan=${JSON.stringify(p)};installCapture(factory,plan).catch(error=>{window.__approvedError=error.message;console.error(error)});`;
  const result=await build({absWorkingDir:root,stdin:{contents:entry,resolveDir:root,sourcefile:'reference-entry.js'},bundle:true,write:false,format:'iife',platform:'browser',target:['es2020'],minify:true,legalComments:'eof'});
  const script=result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script');
  const notice=ink?'':fs.readFileSync(path.join(root,'THIRD_PARTY_LICENSE.txt'),'utf8');
  const html=`<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden}#scene{position:relative;width:${p.video.width}px;height:${p.video.height}px;overflow:hidden}*{animation:none!important;transition:none!important}</style><!-- ${notice} --><div id="scene"></div><script>${script}</script></html>`;
  assertSourceIdentity(root);
  return {...identity,html,bundleHash:hash(html)};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
  try{const result=await buildReference(root);console.log(JSON.stringify({status:'compiled',reference:result.plan.reference,sourceIdentityVerified:true,bundleSha256:result.bundleHash,rendered:false,deliveryReady:false}));}
  catch(error){console.error(error.message);process.exitCode=1;}
}
