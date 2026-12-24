"""Conservative DOM geometry diagnostics; never certifies image semantics or visual quality."""

MEASURE_IMMERSIVE = r"""() => {
 const root=document.querySelector('[data-canvas-root]')||document.querySelector('main');
 if(!root)return {mode:null,sections:[],visuals:[],text:[],limitations:['No artwork root']};
 const rect=e=>{const r=e.getBoundingClientRect();return {x:r.left+scrollX,y:r.top+scrollY,width:r.width,height:r.height}};
 const intersect=(a,b)=>{let x=Math.max(a.x,b.x),y=Math.max(a.y,b.y);return {x,y,width:Math.max(0,Math.min(a.x+a.width,b.x+b.width)-x),height:Math.max(0,Math.min(a.y+a.height,b.y+b.height)-y)}};
 const rootBox=rect(root);
 function bounds(e){
  let b=intersect(rect(e),rootBox),opacity=1;
  for(let a=e;a;a=a.parentElement){
   const s=getComputedStyle(a);opacity*=Number(s.opacity);
   if(s.display==='none'||s.visibility==='hidden'||s.visibility==='collapse'||opacity<.05)return null;
   if(a!==e&&(s.overflowX!=='visible'||s.overflowY!=='visible')){
    const r=rect(a);
    const clip={x:s.overflowX==='visible'?b.x:r.x,y:s.overflowY==='visible'?b.y:r.y,width:s.overflowX==='visible'?b.width:r.width,height:s.overflowY==='visible'?b.height:r.height};
    b=intersect(b,clip);
   }
  }
  return b.width>0&&b.height>0?b:null;
 }
 const sections=[...root.querySelectorAll('[data-section-id]')].map(e=>({id:e.dataset.sectionId,role:e.dataset.sectionRole||'',box:bounds(e)})).filter(e=>e.box);
 const visuals=[...root.querySelectorAll('[data-visual-role]')].map((e,i)=>{
  let b=bounds(e),s=getComputedStyle(e),source='',loaded=false;
  if(e.tagName==='IMG'){
   source=e.currentSrc||e.src;loaded=e.complete&&e.naturalWidth>0;
   // contain/scale-down can leave most of the element empty. Measure the actual painted image.
   if(b&&loaded&&['contain','scale-down','none'].includes(s.objectFit)){
    const r=rect(e);let scale=s.objectFit==='none'?1:Math.min(r.width/e.naturalWidth,r.height/e.naturalHeight);
    if(s.objectFit==='scale-down')scale=Math.min(1,scale);
    const w=e.naturalWidth*scale,h=e.naturalHeight*scale;
    const pos=s.objectPosition.split(/\s+/);
    const offset=(value,space)=>value?.endsWith('%')?parseFloat(value)*space/100:value?.endsWith('px')?parseFloat(value):space/2;
    b=intersect(b,{x:r.x+offset(pos[0],r.width-w),y:r.y+offset(pos[1]||pos[0],r.height-h),width:w,height:h});
   }
  }else{
   // CSS backgrounds are included only when a URL layer has loaded. Gradients alone never count.
   const urls=[...s.backgroundImage.matchAll(/url\(["']?([^"')]+)["']?\)/g)].map(m=>m[1]);
   source=urls.join('|');loaded=urls.length>0&&urls.every(u=>performance.getEntriesByName(u).some(r=>r.responseEnd>0));
  }
  return {id:e.id||`visual-${i+1}`,role:e.dataset.visualRole,source,loaded,box:b,shared:e.dataset.sharedScene||''};
 }).filter(v=>v.box&&v.box.width>0&&v.box.height>0);
 const text=[...root.querySelectorAll('[data-text-on-image]')].map((e,i)=>({id:e.id||`text-${i+1}`,content:e.textContent.trim(),box:bounds(e)})).filter(e=>e.content&&e.box);
 return {mode:root.dataset.layoutMode||document.documentElement.dataset.layoutMode||null,root:rootBox,sections,visuals,text,
 limitations:['Geometry only: inspect screenshot for occlusion, masks, meaningful imagery, continuous scene anchors and text safe space. CSS background sizing and semantic role labels require manual verification.']};
}"""


def area(rect):
    return max(0, rect['width']) * max(0, rect['height'])


def overlap(a, b):
    x, y = max(a['x'], b['x']), max(a['y'], b['y'])
    return {'x': x, 'y': y, 'width': max(0, min(a['x']+a['width'], b['x']+b['width'])-x),
            'height': max(0, min(a['y']+a['height'], b['y']+b['height'])-y)}


def union_area(rectangles):
    """Union, rather than summed area, avoids double counting overlapping full-bleed layers."""
    xs = sorted({x for r in rectangles for x in (r['x'], r['x']+r['width'])})
    total = 0
    for left, right in zip(xs, xs[1:]):
        spans = sorted((r['y'], r['y']+r['height']) for r in rectangles
                       if r['x'] < right and r['x']+r['width'] > left and r['height'] > 0)
        end, length = None, 0
        for low, high in spans:
            if end is None or low > end:
                length += high-low
            elif high > end:
                length += high-end
            end = high if end is None else max(end, high)
        total += (right-left)*length
    return total


def diagnose(measurement, expected_mode=None):
    """Thresholds are diagnostics, not aesthetic rules; report evidence for manual review."""
    declared = measurement.get('mode')
    mode = expected_mode or declared
    result = {'mode': mode, 'declaredMode': declared, 'status': 'not_applicable', 'issues': [],
              'visualStatus': 'requires_manual_review', 'limitations': measurement.get('limitations', [])}
    if mode not in ('immersive', 'hybrid', 'modular', None):
        result['issues'].append({'code': 'LAYOUT_MODE_INVALID', 'hint': 'Use the mode selected in the Brief.'})
    if expected_mode and declared != expected_mode:
        result['issues'].append({'code': 'LAYOUT_MODE_MISMATCH', 'hint': 'HTML mode must match the frozen Brief; do not relabel to bypass checks.'})
    if mode != 'immersive':
        if result['issues']: result['status'] = 'needs_review'
        return result
    sections = measurement.get('sections', [])
    root = measurement.get('root', {'x':0,'y':0,'width':0,'height':0})
    ids = [s['id'] for s in sections]
    invalid_sections = len(sections) < 2 or len(set(ids)) != len(ids) or any(not i for i in ids)
    if not invalid_sections:
        # Nested or overlapping content sections would inflate the crossing test.
        invalid_sections = any(area(overlap(a['box'], b['box'])) > 1
                               for i,a in enumerate(sections) for b in sections[i+1:])
    visuals = [v for v in measurement.get('visuals', []) if v.get('loaded') and v.get('source')
               and v.get('role') in ('scene','subject','detail') and area(v['box']) > 0]
    full = []
    for s in sections:
        for v in visuals:
            if v['role'] not in ('scene','detail'): continue
            hit = overlap(s['box'],v['box'])
            if (root['width'] > 0 and hit['width'] >= .95*root['width']
                    and hit['height'] >= .35*root['width']
                    and area(hit) >= .45*area(s['box'])):
                full.append({'section':s['id'],'visual':v['id'],'box':hit})
    hero = next((s for s in sections if s.get('role') == 'hero'), sections[0] if sections else None)
    after = {s['id'] for s in sections if hero and s['box']['y'] >= hero['box']['y']+hero['box']['height']-1}
    peaks = sorted({f['section'] for f in full if f['section'] in after})
    spans = []
    for v in visuals:
        if v['role'] not in ('scene','subject'): continue
        crossed = [s['id'] for s in sections if area(overlap(v['box'],s['box'])) >= .20*area(s['box'])]
        if len(crossed) >= 2: spans.append({'visual':v['id'],'sections':crossed})
    # Separate clips of one mother image are eligible only with an explicit common scene ID.
    # Whether their crops are continuous remains a screenshot/source check.
    shared = {}
    for v in visuals:
        if v.get('shared') and v['role']=='scene':
            shared.setdefault((v['shared'],v['source']),[]).append(v)
    for (scene,source), group in shared.items():
        covered=[]
        for s in sections:
            hits=[overlap(v['box'],s['box']) for v in group]
            if union_area(hits)>=.20*area(s['box']):covered.append(s['id'])
        if len(covered)>=2:spans.append({'sharedScene':scene,'source':source,'sections':covered,'cropContinuity':'unverified'})
    text_hits=[]
    for t in measurement.get('text',[]):
        for v in visuals:
            if v['role'] in ('scene','detail') and area(overlap(t['box'],v['box'])) >= .9*area(t['box']):
                text_hits.append({'text':t['id'],'visual':v['id'],'safeSpace':'unverified'})
                break
    failures=[]
    if invalid_sections:failures.append('至少两个可见、不重叠且 ID 唯一的实际内容段')
    if not full:failures.append('缺少满足实测范围的满版图像区')
    if not peaks:failures.append('Hero 后缺少满版视觉高潮')
    if not spans:failures.append('没有真实图像／主体几何覆盖两个内容段')
    if not text_hits:failures.append('没有可见文字位于真实图片范围内')
    result.update(fullBleedCount=len({f['section'] for f in full}), fullBleed=full,
                  fullBleedPageRatio=union_area([f['box'] for f in full])/area(root) if area(root) else 0,
                  postHeroPeaks=peaks, crossSectionEvidence=spans, textOnImageEvidence=text_hits,
                  windowStackSuspected=bool(visuals) and not full and not spans,
                  thresholds={'fullWidthRatio':.95,'sectionImageAreaRatio':.45,'minImageHeightInWidths':.35,'crossSectionAreaRatio':.20})
    if failures:result['issues'].append({'code':'IMMERSIVE_LAYOUT_NOT_REALIZED','hint':'；'.join(failures)+'。对照 Brief 与当前截图修复，纯色／弱纹理不算主场。'})
    result['status']='needs_review' if result['issues'] else 'geometry_pass'
    return result
