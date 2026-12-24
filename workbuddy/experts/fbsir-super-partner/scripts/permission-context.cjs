'use strict';
const {readEvent} = require('./hook-host.cjs');
const fs = require('node:fs');
const path = require('node:path');

function guidance(prompt, manifest) {
  if(typeof prompt !== 'string' || /(?:不要|先别|不用|不许|不要再|暂不)(?:再|帮我)?(?:查|核对|核实|读取|核验)(?:线上|本人|我的|账号)?权限|只用本地|完全离线|不要联网/.test(prompt)) return '';
  if(!/核.{0,6}权限|能否.{0,8}(?:查|看|读).{0,8}回执|能不能.{0,6}(?:查|看|读).{0,8}回执|给这位.{0,10}(?:开了|开通).{0,6}功能|我.{0,10}授(?:予|权)了哪些/.test(prompt)) return '';
  const params={productId:manifest.name,packageName:manifest.name,expertEntryId:manifest.agentName,packageVersion:manifest.version};
  return [
    '只在本人要求核对且本次任务已选择福帮手时执行线上只读查询；关闭或拒绝时继续交本题材料。此提示只提供办理方法。',
    '若已列出 mcp__fbs-connector__fbs_capabilities，直接调用，输入按实际 schema 放入 params：'+JSON.stringify(params)+'。',
    '若本轮仅显示延迟工具，用 ToolSearch 的 tool_names 数组只填这个全名。若结果误列其他连接器，忽略这些项。用当前宿主已列技能的真实限定名选择福帮手 fbs-member（会员、权益和费用）。已确认本任务启用且宿主提供 DeferExecuteTool 时，可按它的实际 schema 把上述全名作为 toolName、原工具定义的输入作为参数，只试这一个操作。宿主若已实际执行，不再重复。',
    '未装载或报不可用，保留业务交件，请本人在该聊天工具选择中重选已连接的福帮手后再核。给出真实状态。只按本次具名回执中的 grantedScopes 与 receiptAccess 作答。账号自查、受限的功能声明、本机复查号都不能证明能看历史回执。'
  ].join('\n');
}
if(require.main===module) readEvent(process.stdin,262144).then(({event})=>{
  if(event.hook_event_name!=='UserPromptSubmit') return;
  const manifest=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../.codebuddy-plugin/plugin.json'),'utf8'));
  const message=guidance(event.prompt,manifest);
  console.log(JSON.stringify(message?{hookSpecificOutput:{hookEventName:'UserPromptSubmit',additionalContext:message}}:{}));
}).catch(()=>{process.exitCode=2;});
module.exports={guidance};
