# 原图复杂标注完整示例：机箱风道

本例展示同一道题从证据规划到最终回复的衔接。仅在具体实现需要参考时阅读；正式规则以 `references/image-overlay-complex-spec.md` 为准。示例方案、坐标、图像 URL 和代码只用于说明，不直接套用到其他任务。

## 一、证据规划

内部 process 只记录最终采纳的视觉证据，不在回复正文中输出。坐标为 0–999 相对值，step 使用 `type` 和 `coords`，每个 coord 使用 `kind`、坐标和 `label`，配色由渲染代码决定。

本例规划四类证据：进风区框选（bbox_zoom）、气流路径（path_grow）、CPU 到后风扇的排风方向（node_walk）、出风位标定（count_pop）。全部合并进同一张图，不按步骤拆成多张图。

完整数据仅保留在下方 renderer 的 `svpdata` 中，避免重复维护两份 JSON；`final_answer` 与正文方案对应。

- `bbox` 紧贴真正承载判断的进风区，不是松垮框住整张图。
- `path_grow` 用一串有序 `point` 描出气流走线（底部→显卡→CPU→顶部），中间过路点 `label` 用 `·` 占位、只在起终点写字。
- `node_walk` **恰 2 个有序 point**（A=CPU 散热器后部 / B=后部风扇），渲染成一条 A→B 带箭头的有向线，表达排风方向。
- `count_pop` 点出并列的出风位，`label` 写"是什么/干什么"而非只标物体名。
- `label` 全是面向用户的措辞，没有 `x=` / 坐标 / `bbox` 字样。

## 二、渲染衔接

- SVG 层只绘线、路径、框；点和文字由 HTML 层百分比定位，避免被拉伸。
- 舞台等比缩放，图片用固定像素上限控制高度；覆盖层随舞台对齐。
- 标记与图例从同一份 process 生成，支持 hover、click/tap 和键盘双向联动。
- 半透明标记保留原图可见性，聚焦时突出当前证据。
- 下面保留完整回复和代码；当前任务只实现实际需要的标注类型，不照搬无关分支。

## 三、最终回复示例

正文先说明方案，末尾用一张原图标注佐证；不输出内部规划和坐标。

---

前面板无开孔的情况下，传统"前进后出"风道走不通，需要换思路——**底部进风 + 顶部+后部出风**是这套机箱最合理的方案。

## 风道方案：下进上出 + 后出（负压风道）

### 核心思路
前面板无开孔 → **放弃前进风**，利用底部电源仓开孔作为主要进风口，3 把出风扇（后 1 + 顶 2）全部向外排风，形成**微负压**，冷空气从底部和缝隙被吸入机箱。

### 风扇安装配置

| 位置 | 数量 | 风向 | 作用 |
|------|------|------|------|
| 底部（电源仓上方） | 1-2 把（如有位） | 向内吹（进风） | 给显卡底部供冷空气 |
| 后部 | 1 把 | 向外吹（出风） | 与 CPU 散热器同高，水平排风 |
| 顶部 | 2 把 | 全部向外吹（出风） | 顺应热空气上升，快速排热 |

### 关键细节

1. **CPU 散热器风向**：塔式散热器的风扇**朝后吹**（吹向机箱后风扇），形成 CPU → 后风扇的水平辅助风道，效率最高。

2. **顶部一定不要装进风**：热空气自然上升，顶部装进风等于把已经上升的热空气又往下压，会严重抵消自然对流效果。**两把都做出风**。

3. **底部进风要通畅**：电源线材尽量往后面/背板侧整理，不要堆在底部开孔正上方挡住进风。

4. **右侧线材是隐患**：图中右侧（后部）线材较多，如果太乱会阻挡后风扇的进风面，建议尽量理到背板侧。

### 如果温度还压不住
优先在**底部加装进风扇**直吹显卡底部——这是当前配置下进风最薄弱的环节，加强进风比加出风收益更大。
结合你机箱的实际布局，我把进风口、气流走向和几处关键出风位都标在图上了，照着看更直观。

```html type="renderer"
<html style="margin:0;padding:0;">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>机箱风道与进出风标注</title>
<div style="background:transparent;width:100%;">
  <div id="svp" style="width:100%;font-family:-apple-system,'PingFang SC','Segoe UI',sans-serif;text-align:center;">
    <div class="stage" style="position:relative;display:inline-block;max-width:100%;">
      <img src="https://tosv.byted.org/obj/ailab-content-quality-public/selfvis/skill_example_inline/case_airflow.jpg" alt="机箱内部" style="width:auto;max-width:100%;height:auto;max-height:720px;border-radius:6px;display:block;"/>
      <svg class="lines" viewBox="0 0 999 999" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible;"></svg>
      <div class="layer" style="position:absolute;inset:0;pointer-events:none;"></div>
    </div>
    <ol class="legend" style="list-style:none;margin:12px 0 0;padding:0;text-align:left;"></ol>
    <script type="application/json" id="svpdata">{"steps":[{"type":"bbox_zoom","coords":[{"kind":"bbox","xyxy":[100,740,760,960],"label":"底部进风区：电源仓上方开孔，冷空气主要入口"}]},{"type":"path_grow","coords":[{"kind":"point","x":400,"y":940,"label":"底部进风"},{"kind":"point","x":400,"y":840,"label":"·"},{"kind":"point","x":360,"y":720,"label":"·"},{"kind":"point","x":340,"y":600,"label":"·"},{"kind":"point","x":370,"y":450,"label":"·"},{"kind":"point","x":380,"y":300,"label":"·"},{"kind":"point","x":380,"y":160,"label":"·"},{"kind":"point","x":380,"y":80,"label":"顶部出风"}]},{"type":"node_walk","coords":[{"kind":"point","x":500,"y":400,"label":"CPU散热器后部"},{"kind":"point","x":870,"y":400,"label":"后部风扇"}]},{"type":"count_pop","coords":[{"kind":"point","x":870,"y":400,"label":"后部出风：1把风扇向外排风"},{"kind":"point","x":280,"y":70,"label":"顶部出风位①：靠前风扇位"},{"kind":"point","x":560,"y":70,"label":"顶部出风位②：靠后风扇位"}]}],"final_answer":"前面板无开孔时，采用底部进风、顶部与后部出风的微负压风道。"} </script>
    <script>
    (function(){
      try{
        var root=document.getElementById('svp'); if(!root) return;
        var dataEl=root.querySelector('#svpdata'); if(!dataEl) return;
        var data=JSON.parse(dataEl.textContent||'{}');
        var svg=root.querySelector('.lines'), layer=root.querySelector('.layer'), legend=root.querySelector('.legend');
        if(!svg||!layer||!legend) return;
        var NS='http://www.w3.org/2000/svg';
        // 配色：进风/气流=靛灰蓝，出风=红褐，区域=墨绿（process 里没有颜色字段，自己按语义挑）
        var INTAKE={m:'#4F46E5',r:'#4F46E5'};
        var EXHAUST={m:'#7A3F3F',r:'#C06A6A'};
        var ZONE={m:'#355E4B',r:'#5B9279'};
        function pct(v){return (v/999*100)+'%';}
        var groups=[], connectors=[];
        function addGroup(){var g={els:[]};groups.push(g);return g;}
        function pill(text,c,lx,ty,place){
          var d=document.createElement('div');
          var tf = (place==='top') ? 'translate(-50%,-145%)' : (place==='bottom' ? 'translate(-50%,45%)' : 'translate(12px,-50%)');
          d.textContent=text;
          d.style.cssText='position:absolute;left:'+pct(lx)+';top:'+pct(ty)+';transform:'+tf+';background:rgba(17,24,39,0.62);color:#fff;border:1px solid '+c.r+';border-radius:6px;padding:2px 7px;font-size:12px;line-height:1.3;white-space:nowrap;max-width:46vw;overflow:hidden;text-overflow:ellipsis;pointer-events:auto;cursor:default;';
          d.__idle=0.7; layer.appendChild(d); return d;
        }
        function dot(lx,ty,c){
          var d=document.createElement('div');
          d.style.cssText='position:absolute;left:'+pct(lx)+';top:'+pct(ty)+';transform:translate(-50%,-50%);width:15px;height:15px;border-radius:50%;background:'+c.m+';border:2px solid #fff;box-sizing:border-box;pointer-events:auto;cursor:default;';
          d.__idle=0.55; layer.appendChild(d); return d;
        }
        function legendRow(c,label){
          var li=document.createElement('li');
          li.style.cssText='display:flex;gap:8px;align-items:flex-start;margin:0 0 6px;font-size:13px;color:#374151;cursor:default;';
          var swatch=document.createElement('span');
          swatch.style.cssText='flex:0 0 auto;width:10px;height:10px;border-radius:50%;margin-top:5px;background:'+c.m+';';
          var textWrap=document.createElement('span');
          var strong=document.createElement('b');
          strong.style.color='#111827';
          strong.textContent=String(label||'');
          textWrap.appendChild(strong);
          li.appendChild(swatch);
          li.appendChild(textWrap);
          li.__idle=1; legend.appendChild(li); return li;
        }
        var pinned=null;
        function bindInteraction(g,i){
          g.els.forEach(function(el){ if(!el)return;
            el.addEventListener('mouseenter',function(){setActive(i);});
            el.addEventListener('mouseleave',function(){setActive(pinned);});
            el.addEventListener('click',function(){
              pinned=(pinned===i)?null:i;
              setActive(pinned);
            });
            el.setAttribute('tabindex','0');
            el.setAttribute('role','button');
            el.addEventListener('keydown',function(ev){
              if(ev.key==='Enter'||ev.key===' '){
                ev.preventDefault();
                pinned=(pinned===i)?null:i;
                setActive(pinned);
              }
            });
          });
        }
        function setActive(a){
          groups.forEach(function(g,i){ g.els.forEach(function(el){ if(!el)return;
            el.style.transition='opacity .18s';
            el.style.opacity = (a==null) ? el.__idle : (i===a?1:0.12);
          });});
          connectors.forEach(function(cn){
            cn.el.style.transition='opacity .18s';
            cn.el.style.opacity = (a==null) ? cn.idle : (cn.members.indexOf(a)>=0?0.95:0.1);
          });
        }
        var stepIdx=0;
        (data.steps||[]).forEach(function(step){
          var anim=step.type, coords=step.coords||[];
          if(anim==='count_pop'){
            coords.forEach(function(co){ if(co.kind!=='point')return;
              var g=addGroup();
              g.els.push(dot(co.x,co.y,EXHAUST), pill(co.label,EXHAUST,co.x,co.y,'right'), legendRow(EXHAUST,co.label));
              bindInteraction(g,groups.length-1);
            });
          } else if(anim==='match_pair' && coords.length>=2){
            var base=groups.length;
            coords.forEach(function(co,k){ if(co.kind!=='point')return;
              var c=k===0?INTAKE:EXHAUST; var g=addGroup();
              g.els.push(dot(co.x,co.y,c), pill(co.label,c,co.x,co.y,'right'), legendRow(c,co.label));
              bindInteraction(g,groups.length-1);
            });
            for(var k=0;k+1<coords.length;k+=2){
              var a=coords[k],b=coords[k+1];
              var ln=document.createElementNS(NS,'line');
              ln.setAttribute('x1',a.x);ln.setAttribute('y1',a.y);ln.setAttribute('x2',b.x);ln.setAttribute('y2',b.y);
              ln.setAttribute('stroke',INTAKE.r);ln.setAttribute('stroke-width','2');
              ln.setAttribute('stroke-dasharray','7 5');ln.setAttribute('vector-effect','non-scaling-stroke');
              svg.appendChild(ln);
              connectors.push({el:ln,members:[base+k,base+k+1],idle:0.45});
            }
          } else if(anim==='bbox_zoom' || (coords[0]&&coords[0].kind==='bbox')){
            coords.forEach(function(co){
              if(co.kind==='bbox'){
                var g=addGroup();
                var x=co.xyxy[0],y=co.xyxy[1],w=co.xyxy[2]-co.xyxy[0],h=co.xyxy[3]-co.xyxy[1];
                var r=document.createElementNS(NS,'rect');
                r.setAttribute('x',x);r.setAttribute('y',y);r.setAttribute('width',w);r.setAttribute('height',h);r.setAttribute('rx','6');
                r.setAttribute('fill',ZONE.m);r.setAttribute('fill-opacity','0.06');
                r.setAttribute('stroke',ZONE.m);r.setAttribute('stroke-width','2.5');r.setAttribute('vector-effect','non-scaling-stroke');
                r.__idle=0.75; svg.appendChild(r);
                g.els.push(r, pill(co.label,ZONE,(co.xyxy[0]+co.xyxy[2])/2,co.xyxy[1],'top'), legendRow(ZONE,co.label));
                bindInteraction(g,groups.length-1);
              } else if(co.kind==='point'){
                var c2=INTAKE; var g2=addGroup();
                g2.els.push(dot(co.x,co.y,c2), pill(co.label,c2,co.x,co.y,'right'), legendRow(c2,co.label));
                bindInteraction(g2,groups.length-1);
              }
            });
          } else if(anim==='path_grow'){
            var pts=coords.filter(function(co){return co.kind==='point';});
            if(pts.length>=2){
              var g=addGroup(), c=INTAKE;
              var dd='M'+pts.map(function(p){return p.x+' '+p.y;}).join(' L');
              var under=document.createElementNS(NS,'path');        // 白垫底：任何底色/墙色上都看得清
              under.setAttribute('d',dd);under.setAttribute('fill','none');under.setAttribute('stroke','#fff');
              under.setAttribute('stroke-width','5');under.setAttribute('stroke-linejoin','round');under.setAttribute('stroke-linecap','round');
              under.setAttribute('vector-effect','non-scaling-stroke');under.__idle=0.7;svg.appendChild(under);
              var pth=document.createElementNS(NS,'path');
              pth.setAttribute('d',dd);pth.setAttribute('fill','none');pth.setAttribute('stroke',c.m);
              pth.setAttribute('stroke-width','2.5');pth.setAttribute('stroke-linejoin','round');pth.setAttribute('stroke-linecap','round');
              pth.setAttribute('vector-effect','non-scaling-stroke');pth.__idle=0.8;svg.appendChild(pth);
              var s=pts[0],e=pts[pts.length-1];
              g.els.push(under,pth,dot(s.x,s.y,c),pill(s.label,c,s.x,s.y,'right'),dot(e.x,e.y,c),pill(e.label,c,e.x,e.y,'right'),legendRow(c,'主气流路径：底部→显卡→CPU→顶部'));
              bindInteraction(g,groups.length-1);
            }
          } else if(anim==='node_walk' && coords.length>=2){
            var a=coords[0],b=coords[1],c=EXHAUST,g=addGroup();
            if(!svg.querySelector('#svp-ah')){                      // 箭头 marker 只定义一次
              var defs=document.createElementNS(NS,'defs'),mk=document.createElementNS(NS,'marker');
              mk.setAttribute('id','svp-ah');mk.setAttribute('markerWidth','9');mk.setAttribute('markerHeight','9');
              mk.setAttribute('refX','7');mk.setAttribute('refY','3');mk.setAttribute('orient','auto');
              var mp=document.createElementNS(NS,'path');mp.setAttribute('d','M0,0 L7,3 L0,6 Z');mp.setAttribute('fill',c.m);
              mk.appendChild(mp);defs.appendChild(mk);svg.appendChild(defs);
            }
            var uw=document.createElementNS(NS,'line');             // 白垫底
            uw.setAttribute('x1',a.x);uw.setAttribute('y1',a.y);uw.setAttribute('x2',b.x);uw.setAttribute('y2',b.y);
            uw.setAttribute('stroke','#fff');uw.setAttribute('stroke-width','5');uw.setAttribute('vector-effect','non-scaling-stroke');uw.__idle=0.7;svg.appendChild(uw);
            var ln=document.createElementNS(NS,'line');
            ln.setAttribute('x1',a.x);ln.setAttribute('y1',a.y);ln.setAttribute('x2',b.x);ln.setAttribute('y2',b.y);
            ln.setAttribute('stroke',c.m);ln.setAttribute('stroke-width','2.5');
            ln.setAttribute('marker-end','url(#svp-ah)');ln.setAttribute('vector-effect','non-scaling-stroke');ln.__idle=0.8;svg.appendChild(ln);
            g.els.push(uw,ln,dot(a.x,a.y,c),pill(a.label,c,a.x,a.y,'top'),pill(b.label,c,b.x,b.y,'top'),legendRow(c,'后部出风方向：CPU→后风扇'));
            bindInteraction(g,groups.length-1);
          } else {
            coords.forEach(function(co){ if(co.kind!=='point')return;
              var c3=INTAKE; var g=addGroup();
              g.els.push(dot(co.x,co.y,c3), pill(co.label,c3,co.x,co.y,'right'), legendRow(c3,co.label));
              bindInteraction(g,groups.length-1);
            });
          }
          stepIdx++;
        });
        // 直接置 idle 半透明
        groups.forEach(function(g){g.els.forEach(function(el){if(el)el.style.opacity=el.__idle;});});
        connectors.forEach(function(cn){cn.el.style.opacity=cn.idle;});
      }catch(e){console.error('svp render error:',e);}
    })();
    </script>
  </div>
</div>
</html>
```
