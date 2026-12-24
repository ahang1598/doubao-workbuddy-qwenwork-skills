"""发布会营销PPT · 转场与动画辅助函数（python-pptx + lxml）

用法：
    from pptx_fx import add_anim, set_morph, finalize
    add_anim(slide, shape, start_ms=600, kind='fade', dur_ms=800)
    add_anim(slide, num, 400, 'zoom', 600, **{'from': 3})
    add_anim(slide, line, 1000, 'motion', 2000, path='M 0 0 L 0.998 0 E')
    set_fade(slide)                    # 默认转场
    set_morph(slide, dur_ms=1500)      # 只给成对设计的页面
    finalize(prs)   # 保存前调用一次：写入所有转场和动画
kind: fade / wipe / zoom / motion / pulse
"""
from lxml import etree
from pptx.oxml.ns import qn

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}


def add_anim(s, shp, start, kind='fade', dur=800, **kw):
    if not hasattr(s, '_anims'): s._anims = []
    s._anims.append((start, kind, shp.shape_id, dur, kw))


def set_morph(s, dur_ms=1500, adv_ms=None):
    """平滑切换：只给专门成对设计的页面用（同名对象 !!名字）"""
    s._trans = dict(kind='morph', dur=dur_ms, adv=adv_ms)


def set_fade(s, dur_ms=700, adv_ms=None):
    """淡入淡出：默认转场，非成对页面都用它"""
    s._trans = dict(kind='fade', dur=dur_ms, adv=adv_ms)


def behaviors(kind, spid, dur, kw, ids):
    tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
    vis = (f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
           f'{tgt}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>')
    fade = f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}"/>{tgt}</p:cBhvr></p:animEffect>'
    if kind == 'fade':
        return 'entr', 10, 0, vis + fade
    if kind == 'wipe':
        return 'entr', 22, 8, vis + f'<p:animEffect transition="in" filter="wipe(left)"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}"/>{tgt}</p:cBhvr></p:animEffect>'
    if kind == 'zoom':
        k = kw.get('from', 3)
        def a(attr, fr, to):
            return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>{tgt}'
                    f'<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
                    f'<p:tav tm="0"><p:val><p:strVal val="{fr}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{to}"/></p:val></p:tav></p:tavLst></p:anim>')
        return 'entr', 53, 16, vis + a('ppt_w', f'#ppt_w*{k}', '#ppt_w') + a('ppt_h', f'#ppt_h*{k}', '#ppt_h') + fade
    if kind == 'motion':
        return 'entr', 22, 8, vis + (f'<p:animMotion origin="layout" path="{kw["path"]}" pathEditMode="relative" ptsTypes="AA"><p:cBhvr>'
                              f'<p:cTn id="{next(ids)}" dur="{dur}" fill="hold"/>{tgt}<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
                              f'<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion>')
    if kind == 'pulse':
        return 'emph', 26, 0, (f'<p:animScale><p:cBhvr><p:cTn id="{next(ids)}" dur="250" autoRev="1" repeatCount="2000" fill="hold"/>{tgt}</p:cBhvr>'
                               f'<p:by x="108000" y="108000"/></p:animScale>')
    raise ValueError(kind)


def build_timing(s):
    if not getattr(s, '_anims', None): return
    import itertools
    ids = itertools.count(5)
    items = sorted(s._anims, key=lambda a: a[0])
    pars = ''
    for i, (start, kind, spid, dur, kw) in enumerate(items):
        cid = next(ids)
        cls, pid, sub, beh = behaviors(kind, spid, dur, kw, ids)
        nt = 'afterEffect' if i == 0 else 'withEffect'
        extra = ' pathEditMode="relative"' if kind == 'motion' else ''
        pars += (f'<p:par><p:cTn id="{cid}" presetID="{pid}" presetClass="{cls}" presetSubtype="{sub}" fill="hold" nodeType="{nt}">'
                 f'<p:stCondLst><p:cond delay="{start}"/></p:stCondLst><p:childTnLst>{beh}</p:childTnLst></p:cTn></p:par>')
    xml = (f'<p:timing xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
           f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
           f'<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
           f'<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{pars}</p:childTnLst></p:cTn></p:par>'
           f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
           f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
           f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
           f'</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
    s._element.append(etree.fromstring(xml))


def build_transition(s):
    t = getattr(s, "_trans", None) or dict(kind='fade', dur=700, adv=None)
    adv = f' advTm="{t["adv"]}"' if t.get('adv') else ''
    if t.get('kind') == 'fade':
        xml = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
               '<mc:Choice xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p14">'
               f'<p:transition xmlns:p="{NS["p"]}" spd="med" p14:dur="{t["dur"]}"{adv}><p:fade/></p:transition></mc:Choice>'
               f'<mc:Fallback><p:transition xmlns:p="{NS["p"]}" spd="med"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
        el = etree.fromstring(xml)
        csld = s._element.find(qn('p:cSld'))
        clr = s._element.find(qn('p:clrMapOvr'))
        (clr if clr is not None else csld).addnext(el)
        return
    xml = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
           '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" '
           'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p159">'
           f'<p:transition xmlns:p="{NS["p"]}" spd="slow" p14:dur="{t["dur"]}"{adv}><p159:morph option="byObject"/></p:transition></mc:Choice>'
           f'<mc:Fallback><p:transition xmlns:p="{NS["p"]}" spd="slow"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    el = etree.fromstring(xml)
    csld = s._element.find(qn('p:cSld'))
    clr = s._element.find(qn('p:clrMapOvr'))
    (clr if clr is not None else csld).addnext(el)




def finalize(prs):
    for s in prs.slides:
        build_transition(s)
        build_timing(s)
