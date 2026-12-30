"""发布会营销PPT · 转场与动画辅助函数（python-pptx + lxml）

用法：
    from pptx_fx import add_anim, set_morph, add_video_autoplay, add_jump_button, finalize
    add_anim(slide, shape, start_ms=600, kind='fade', dur_ms=800)
    add_anim(slide, num, 400, 'zoom', 600, **{'from': 3})
    add_anim(slide, line, 1000, 'motion', 2000, path='M 0 0 L 0.998 0 E')
    set_fade(slide)                    # 默认转场
    set_morph(slide, dur_ms=1500)      # 只给成对设计的页面
    add_video_autoplay(slide, video_path, poster_path, left, top, width, height,
                       title_shapes=(title,), video_ms=8000)  # 嵌入静音视频，播完标题淡入
    add_jump_button(slide, button, target_slide, current=True,
                    accent_rgb=(156, 195, 224))  # 形状跳页，当前档实心加粗
    finalize(prs)   # 保存前调用一次：写入所有转场、动画和视频播放
kind: fade / wipe / zoom / motion / pulse
"""
from lxml import etree
from pptx.oxml.ns import qn
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE_TYPE

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}


def add_anim(s, shp, start, kind='fade', dur=800, **kw):
    if not hasattr(s, '_anims'): s._anims = []
    s._anims.append((start, kind, shp.shape_id, dur, kw))


def add_video_autoplay(slide, video_path, poster_path, left, top, width, height,
                       title_shapes=(), video_ms=None):
    """嵌入视频：进页静音播放，不循环，播完停在最后一帧，再淡入标题。

    poster_path 用最后一帧或不剧透的一帧；video_ms 写完整视频时长（毫秒），
    不传时用 ffprobe 读取；读不到就报错，不猜时长。返回可编辑的视频形状。
    """
    import json
    import math
    import subprocess
    from pathlib import Path

    video_path, poster_path = Path(video_path), Path(poster_path)
    if not video_path.is_file(): raise FileNotFoundError(video_path)
    if not poster_path.is_file(): raise FileNotFoundError(poster_path)
    mime = {'.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime',
            '.avi': 'video/x-msvideo', '.wmv': 'video/x-ms-wmv',
            '.mpeg': 'video/mpeg', '.mpg': 'video/mpeg', '.webm': 'video/webm',
            '.mkv': 'video/x-matroska', '.ogv': 'video/ogg'}.get(video_path.suffix.lower())
    if mime is None: raise ValueError('不支持的视频扩展名：' + video_path.suffix)
    if video_ms is None:
        try:
            probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                    '-show_entries', 'stream=duration:format=duration',
                                    '-of', 'json', str(video_path.resolve())],
                                   check=True, capture_output=True, text=True, timeout=30)
            data = json.loads(probe.stdout)
            durations = [float(item['duration']) for item in data.get('streams', [])
                         if item.get('duration') not in (None, 'N/A')]
            duration = data.get('format', {}).get('duration')
            if duration not in (None, 'N/A'): durations.append(float(duration))
            video_ms = max(durations) * 1000
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
            raise ValueError('读不到视频时长，请传入完整的 video_ms（毫秒）') from exc
    video_ms = float(video_ms)
    if not math.isfinite(video_ms) or video_ms <= 0:
        raise ValueError('video_ms 必须是完整视频时长的正数（毫秒）')
    video_ms = math.ceil(video_ms)
    title_shapes = tuple(title_shapes)
    shape_ids = {shape.shape_id for shape in slide.shapes}
    if any(shape.shape_id not in shape_ids or shape.part is not slide.part
           for shape in title_shapes):
        raise ValueError('title_shapes 必须是本页的形状')
    movie = slide.shapes.add_movie(str(video_path), left, top, width, height,
                                   poster_frame_image=str(poster_path), mime_type=mime)
    if not hasattr(slide, '_media'): slide._media = []
    slide._media.append((movie.shape_id, video_ms))
    for title in title_shapes:
        add_anim(slide, title, video_ms, 'fade', 800)
    return movie


def add_jump_button(slide, shape, target_slide, current=False, accent_rgb=None):
    """把跳页链接放在本页自选形状上，不放在文字上；当前档实心加粗，其余只描边。

    每页放同一组按钮，只把当前档设 current=True；accent_rgb 用 (r, g, b)，
    不传时用主题强调色 1。返回按钮形状。
    """
    if shape.shape_type != MSO_SHAPE_TYPE.AUTO_SHAPE or shape.part is not slide.part:
        raise ValueError('按钮必须是本页的自选形状')
    accent = RGBColor(*accent_rgb) if accent_rgb is not None else None
    shape.click_action.target_slide = target_slide
    if current:
        shape.fill.solid()
        if accent is None: shape.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1
        else: shape.fill.fore_color.rgb = accent
    else:
        shape.fill.background()
    if accent is None: shape.line.color.theme_color = MSO_THEME_COLOR.ACCENT_1
    else: shape.line.color.rgb = accent
    for paragraph in shape.text_frame.paragraphs:
        paragraph.font.bold = bool(current)
        for run in paragraph.runs: run.font.bold = bool(current)
    return shape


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
    items = list(getattr(s, '_anims', []))
    items += [(0, 'video', spid, dur, {}) for spid, dur in getattr(s, '_media', [])]
    if not items: return
    import itertools
    ids = itertools.count(5)
    items = sorted(items, key=lambda a: a[0])
    pars = ''
    for i, (start, kind, spid, dur, kw) in enumerate(items):
        cid = next(ids)
        if kind == 'video':
            tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
            pars += (f'<p:par><p:cTn id="{cid}" presetID="1" presetClass="mediacall" presetSubtype="0" dur="{dur}" fill="hold" nodeType="withEffect">'
                     f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                     f'<p:video><p:cMediaNode vol="0" mute="1" showWhenStopped="1">'
                     f'<p:cTn id="{next(ids)}" dur="{dur}" fill="hold" display="0">'
                     f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt}</p:cMediaNode></p:video>'
                     f'<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr>'
                     f'<p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                     f'{tgt}</p:cBhvr></p:cmd></p:childTnLst></p:cTn></p:par>')
            continue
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
    # add_movie 自带一个等待点击的 timing；统一替换，视频与文字共用同一 mainSeq。
    for timing in list(s._element.findall(qn('p:timing'))): s._element.remove(timing)
    timing = etree.fromstring(xml)
    ext = s._element.find(qn('p:extLst'))
    if ext is None: s._element.append(timing)
    else: ext.addprevious(timing)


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
