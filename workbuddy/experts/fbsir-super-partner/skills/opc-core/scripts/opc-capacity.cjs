'use strict';
const f=require('./opc-files.cjs');
const {arithmetic}=require('./opc-decimal.cjs');
function calculate(spec){
 const validNumber=value=>typeof value==='number'&&Number.isFinite(value)&&value>=0&&value<=1e7;
 const validText=value=>typeof value==='string'&&value.trim()&&value.length<=200&&!/[\u0000-\u001f]/.test(value);
 const phases=new Set(['intake','preparation','analysis','drafting','review','revision','delivery','other']);
 if(!spec||!validNumber(spec.available_minutes)||!Array.isArray(spec.items)||!spec.items.length||spec.items.length>100)throw f.error('capacity_input_invalid');
 if(spec.scope_label!==undefined&&!validText(spec.scope_label))throw f.error('capacity_scope_invalid');
 const excluded=spec.excluded_phase_ids===undefined?[]:spec.excluded_phase_ids;
 if(!Array.isArray(excluded)||excluded.length>8||excluded.some(phase=>!phases.has(phase)))throw f.error('capacity_scope_invalid');
 let unknown=0;
 const included=[];
 for(const item of spec.items){
  if(!item||typeof item!=='object')throw f.error('capacity_item_invalid');
  if(item.phase_id!==undefined&&!phases.has(item.phase_id))throw f.error('capacity_phase_invalid');
  if(item.label!==undefined&&!validText(item.label))throw f.error('capacity_item_invalid');
  if(item.phase_id&&excluded.includes(item.phase_id))throw f.error('capacity_scope_conflict');
  if((item.min_minutes!==null&&!validNumber(item.min_minutes))||(item.max_minutes!==null&&!validNumber(item.max_minutes)))throw f.error('capacity_item_invalid');
  if(item.min_minutes!==null&&item.max_minutes!==null&&item.min_minutes>item.max_minutes)throw f.error('capacity_item_invalid');
  if(item.min_minutes===null||item.max_minutes===null)unknown++;
  included.push({phase_id:item.phase_id||null,label:item.label||null,min_minutes:item.min_minutes,max_minutes:item.max_minutes});
 }
 const decimal=arithmetic([spec.available_minutes,...included.flatMap(item=>[item.min_minutes,item.max_minutes]).filter(value=>value!==null)]);
 const minimum=included.reduce((total,item)=>total+(item.min_minutes===null?0n:decimal.units(item.min_minutes)),0n);
 const maximum=included.reduce((total,item)=>total+(item.max_minutes===null?0n:decimal.units(item.max_minutes)),0n);
 const available=spec.available_minutes;
 const capacity=decimal.units(available),minimumText=decimal.text(minimum),maximumText=decimal.text(maximum);
 const bestMargin=capacity-minimum,worstMargin=capacity-maximum;
 const positive=value=>value>0n?value:0n;
 const classification=unknown?'incomplete':minimum>capacity?'none_fit':maximum<=capacity?'all_estimates_fit':minimum===capacity?'boundary_only':'some_estimates_fit';
 let conclusion;
 if(unknown)conclusion='存在'+unknown+'个未知环节，完整总量与可容纳范围仍未知，不能把未知填零或据此承诺。';
 else if(classification==='none_fit')conclusion='估计最小'+minimumText+'分钟已超上限'+decimal.text(minimum-capacity)+'分钟，最大'+maximumText+'分钟超出'+decimal.text(maximum-capacity)+'分钟；该范围需要缩界或暂缓。';
 else if(classification==='boundary_only')conclusion='估计最小'+minimumText+'分钟恰好用满上限，没有余量；实际总量只要高于该下界就超出。原范围仅保留下界恰好容纳的可能，需量测后判断，不能承诺稳定完成。';
 else if(classification==='some_estimates_fit')conclusion='估计最小'+minimumText+'分钟，剩余'+decimal.text(bestMargin)+'分钟；最大'+maximumText+'分钟，超出'+decimal.text(maximum-capacity)+'分钟。部分估计落在上限内，部分超出，不能说只有最低值才容纳得下。按最大估计尚不能承诺在上限内完成，但原范围仍可能容纳。若需判断是否保留该范围，应先量测关键耗时，再按结果决定是否缩界或暂缓；不自动安排试做。';
 else conclusion='估计范围'+minimumText+'至'+maximumText+'分钟均未超上限，按最大估计剩余'+decimal.text(worstMargin)+'分钟。'+(maximum===capacity&&minimum<maximum?'零余量只指各环节同时取最大估计的边界；总量低于上限就有余量，不要求每一环都在下界。':'');
 if(!unknown)conclusion+='这是纸面估计与算术，不证明实测可交付、材料权利或用户承诺。';
 const tableText=value=>String(value).replace(/\|/g,'｜').replace(/`/g,'｀').replace(/\\/g,'＼').replace(/\*/g,'＊');
 const display=value=>value===null?'未知':String(value);
 const rows=included.map((item,index)=>'| '+tableText(item.label||'环节'+(index+1))+' | '+display(item.min_minutes)+' | '+display(item.max_minutes)+' |');
 const markdown=['范围：'+tableText(spec.scope_label||'本次所列环节')+'。时间上限：'+available+'分钟。以下均为待实测的估计。','','| 环节 | 最小分钟 | 最大分钟 |','|---|---|---|',...rows,'| 完整合计 | '+display(unknown?null:minimumText)+' | '+display(unknown?null:maximumText)+' |','','容量结论：'+conclusion];
 if(unknown)markdown.push('已知最小项小计'+minimumText+'分钟，已知最大项小计'+maximumText+'分钟；二者不代替未知的完整总量。');
 return {schema:'opc-capacity-arithmetic/v1',available_minutes:available,known_min_minutes:decimal.number(minimum),known_max_minutes:decimal.number(maximum),unknown_items:unknown,
  total_min_minutes:unknown?null:decimal.number(minimum),total_max_minutes:unknown?null:decimal.number(maximum),within_budget:unknown?null:maximum<=capacity,
  over_min_minutes:decimal.number(positive(minimum-capacity)),over_max_minutes:unknown?null:decimal.number(positive(maximum-capacity)),
  best_case_margin_minutes:unknown?null:decimal.number(bestMargin),worst_case_margin_minutes:unknown?null:decimal.number(worstMargin),range_classification:classification,canonical_conclusion:conclusion,markdown_section:markdown.join('\n'),
  arithmetic_basis:'exact_shortest_decimal_of_parsed_numbers',
  exact_decimal:{available_minutes:decimal.text(capacity),known_min_minutes:minimumText,known_max_minutes:maximumText,
   total_min_minutes:unknown?null:minimumText,total_max_minutes:unknown?null:maximumText,
   over_min_minutes:decimal.text(positive(minimum-capacity)),over_max_minutes:unknown?null:decimal.text(positive(maximum-capacity)),
   best_case_margin_minutes:unknown?null:decimal.text(bestMargin),worst_case_margin_minutes:unknown?null:decimal.text(worstMargin)},
  scope_label:spec.scope_label||null,included_items:included,excluded_phase_ids:excluded,scope_phase_check:included.every(item=>item.phase_id)?'explicit_phases_checked':'not_fully_labeled',
  feasibility_verified:false,user_commitment:'not_inferred',next:classification==='incomplete'?'resolve_unknown_before_commitment':classification==='none_fit'?'reduce_scope_or_defer':classification==='some_estimates_fit'?'measure_key_effort_before_reducing_scope':'measure_actual_effort_before_claiming_feasibility'};
}
if(require.main===module){try{const {opts}=f.parse(process.argv.slice(2),'check');console.log(JSON.stringify(calculate(f.input(opts))));}catch(e){console.log(JSON.stringify(f.outputFailure(e)));process.exitCode=2;}}
module.exports={calculate};
