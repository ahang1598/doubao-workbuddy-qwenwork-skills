(function(){
  'use strict';
  const cards=Array.from(document.querySelectorAll('.question'));
  const groups=Array.from(document.querySelectorAll('.qgroup'));
  const filters=Array.from(document.querySelectorAll('[data-filter]'));
  const search=document.getElementById('question-search');
  const count=document.getElementById('question-count');
  let priority='all';
  function update(){
    const key=search.value.trim().toLocaleLowerCase();let shown=0;
    cards.forEach(function(card){const ok=(priority==='all'||card.dataset.priority===priority)&&card.textContent.toLocaleLowerCase().includes(key);card.hidden=!ok;if(ok)shown++;});
    groups.forEach(function(group){group.hidden=!Array.from(group.querySelectorAll('.question')).some(card=>!card.hidden);});
    count.textContent=shown?'显示 '+shown+' / '+cards.length+' 题':'无匹配问题，请调整关键词或优先级';
  }
  filters.forEach(button=>button.addEventListener('click',function(){priority=button.dataset.filter;filters.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));update();}));
  search.addEventListener('input',update);update();
  document.getElementById('print-report').addEventListener('click',()=>window.print());
  let closed=[];
  window.addEventListener('beforeprint',function(){closed=Array.from(document.querySelectorAll('details:not([open])'));closed.forEach(el=>el.open=true);});
  window.addEventListener('afterprint',function(){closed.forEach(el=>el.open=false);closed=[];});
  document.querySelectorAll('[data-copy-table]').forEach(function(button){button.addEventListener('click',async function(){
    const table=document.getElementById(button.dataset.copyTable).querySelector('table');
    const value=Array.from(table.rows).map(row=>Array.from(row.cells).map(cell=>cell.textContent.replace(/\s+/g,' ').trim()).join('\t')).join('\n');
    const status=button.nextElementSibling;
    try{if(!navigator.clipboard)throw new Error('unavailable');await navigator.clipboard.writeText(value);status.textContent='已复制表格数据';}
    catch(e){status.textContent='浏览器未允许复制，请选中下方表格复制';}
  });});
})();
