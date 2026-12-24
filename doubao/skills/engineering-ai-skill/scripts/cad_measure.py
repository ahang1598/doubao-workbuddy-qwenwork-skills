#!/usr/bin/env python3
"""Read model-space DXF geometry using explicit audited entity selections."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path


def xy(p):
    return float(p[0]), float(p[1])


def near(a, b, tol):
    return math.dist(a, b) <= tol


def same_ring(a, b, tol):
    if len(a) != len(b): return False
    for j,p in enumerate(b):
        if near(a[0], p, tol):
            for direction in (1,-1):
                if all(near(v,b[(j+i*direction)%len(b)],tol) for i,v in enumerate(a)): return True
    return False


def clean_polygon(points, tol):
    from ezdxf.math import Vec2, intersection_line_line_2d
    p = []
    for v in map(xy,points):
        if not p or not near(v,p[-1],tol): p.append(v)
    if len(p)>1 and near(p[0],p[-1],tol): p.pop()
    if not 3 <= len(p) <= 500 or not all(math.isfinite(c) for v in p for c in v): raise ValueError('Invalid polygon')
    seg = [(Vec2(a),Vec2(b)) for a,b in zip(p,p[1:]+p[:1])]
    for i,(a,b) in enumerate(seg):
        for j in range(i+2,len(seg)):
            if i == 0 and j == len(seg)-1: continue
            c,d=seg[j]
            if intersection_line_line_2d((a,b),(c,d),virtual=False,abs_tol=tol) is not None: raise ValueError('Self-intersecting polygon')
            if any(near(tuple(x),tuple(y),tol) for x in (a,b) for y in (c,d)): raise ValueError('Repeated nonadjacent vertex')
    return p


def signed_area(p):
    o=p[0]; q=[(x-o[0],y-o[1]) for x,y in p]
    return math.fsum(x*v-y*u for (x,y),(u,v) in zip(q,q[1:]+q[:1]))/2


def checked_entity(d,h,space,kind):
    e = d.entitydb.get(h.upper())
    if e is None or e.dxftype()!=kind or e.dxf.owner!=space.layout_key:
        raise ValueError(f'{h}: expected {kind} in selected layout/block')
    return e


def poly(e, tol, transform=lambda v:v):
    if not e.closed or e.has_arc: raise ValueError(f'{e.dxf.handle}: need a closed straight-edge polyline')
    pts=[transform(v) for v in e.vertices_in_wcs()]
    if not pts or max(p.z for p in pts)-min(p.z for p in pts)>tol: raise ValueError('Not a horizontal plan polygon')
    p=clean_polygon(pts,tol)
    if abs(signed_area(p)) <= tol**2: raise ValueError('Zero-area polygon')
    return p


def covers(boundary, p, tol):
    from ezdxf.math import Vec2, is_point_in_polygon_2d, intersection_line_line_2d
    outer = [Vec2(v) for v in boundary]
    if not all(is_point_in_polygon_2d(Vec2(v),outer,abs_tol=tol)>=0 for v in p): return False
    for aa,bb in zip(p,p[1:]+p[:1]):
        a,b=Vec2(aa),Vec2(bb); v=b-a
        ts=[0.0,1.0]
        for u,w in zip(outer,outer[1:]+outer[:1]):
            x=intersection_line_line_2d((a,b),(u,w),virtual=False,abs_tol=tol)
            if x is not None: ts.append(max(0,min(1,(x-a).dot(v)/v.dot(v))))
        ts.sort()
        if any(is_point_in_polygon_2d(a+v*((s+t)/2),outer,abs_tol=tol)<0 for s,t in zip(ts,ts[1:])): return False
    return True


def select(d, m, layer, kind):
    return [e for e in m if e.dxftype()==kind and e.dxf.layer==layer]


def resolve_scale(d,s,tol):
    anchors=s.get('unit_anchors',[])
    if not anchors:
        from ezdxf.units import conversion_factor
        if not d.units: return None,[]
        return conversion_factor(d.units,6),[]
    reports=[]; ids=set(); ratios=[]
    for a in anchors:
        h=a['handle'].upper()
        if h in ids or not a.get('locator'): raise ValueError('Unit anchors must name distinct entities and annotation locators')
        e=checked_entity(d,h,d.modelspace(),'LWPOLYLINE')
        pp=list(e.vertices_in_wcs()); i,j=a['vertices']; delta=pp[i]-pp[j]
        axis=a.get('axis')
        if axis not in (None,'x','y'): raise ValueError('Invalid unit anchor axis')
        measured=abs(getattr(delta,axis)) if axis else delta.magnitude
        ref=float(a['length_m'])
        if not math.isfinite(ref) or ref<=0 or measured<=tol: raise ValueError('Invalid unit anchor')
        ids.add(h);ratios.append(ref/measured);reports.append({'handle':h,'measured_units':measured,'marked_m':ref,'locator':a['locator']})
    if len(ratios)<2: raise ValueError('Two independent dimension anchors required to corroborate undimensioned model units')
    scale=min((.001,.01,.1,1,10,100,1000),key=lambda f:abs(math.log(ratios[0]/f)))
    if not all(math.isclose(x,scale,rel_tol=0.001) for x in ratios): raise ValueError('Dimension anchors do not independently support one scale')
    if d.units:
        from ezdxf.units import conversion_factor
        if not math.isclose(conversion_factor(d.units,6),scale): raise ValueError('Explicit model units conflict with annotations')
    return scale,reports


def measure(p,s):
    import ezdxf
    from ezdxf import bbox
    from ezdxf.math import Vec2,is_point_in_polygon_2d
    d=ezdxf.readfile(p);m=d.modelspace();tol=float(s['tolerance_units'])
    if not math.isfinite(tol) or not 0 < tol < 1: raise ValueError('Invalid geometry tolerance')
    sel=s['boundary'];h=sel['handle'].upper();site=poly(checked_entity(d,h,m,'LWPOLYLINE'),tol)
    rings=[]
    for e in select(d,m,sel['layer'],'LWPOLYLINE'):
        rid=e.dxf.handle
        try:
            r=poly(e,tol); state='selected' if rid==h else 'coincident' if same_ring(r,site,tol) else 'other_geometry'
            rings.append({'handle':rid,'state':state,'area_units2':abs(signed_area(r)),'first_vertex':r[0]})
        except ValueError as err:rings.append({'handle':rid,'state':'ineligible','reason':str(err)})
    if not any(r['state']=='selected' for r in rings) or not sel.get('basis'): raise ValueError('Explicit boundary selection and basis required')
    scale,anchors=resolve_scale(d,s,tol)
    result={'dxf_sha256':sha256(Path(p).read_bytes()).hexdigest(),'dxf_version':d.dxfversion,'declared_units':d.units,
            'tolerance_units':tol,'scale_m_per_unit':scale,'unit_anchors':anchors,'boundary':sel,'rings':rings,
            'site_area_units2':abs(signed_area(site)),'site_area_m2':abs(signed_area(site))*scale**2 if scale is not None else None}
    if 'slots' in s:
        spec=s['slots']; groups=[]; outside=[]
        inserts=select(d,m,spec['layer'],'INSERT')
        if not inserts: raise ValueError('No slot INSERT found on the selected layer; not a verified zero')
        for e in inserts:
            if e.dxf.name not in spec['block_edges']:raise ValueError(f'Unmapped slot block {e.dxf.name}')
            if e.mcount!=1: raise ValueError('Array inserts require explicit expansion')
            edge=checked_entity(d,spec['block_edges'][e.dxf.name],d.blocks[e.dxf.name],'LWPOLYLINE')
            ring=poly(edge,tol,e.matrix44().transform)
            if not covers(site,ring,tol):outside.append(e.dxf.handle);continue
            g=next((g for g in groups if same_ring(g['polygon'],ring,tol)),None)
            if g is None: groups.append({'polygon':ring,'source_handles':[e.dxf.handle],'tag_handles':[]})
            else:g['source_handles'].append(e.dxf.handle)
        unresolved=[]
        if spec.get('marker_layer'):
            for mark in select(d,m,spec['marker_layer'],'INSERT'):
                if mark.dxf.name not in spec['marker_blocks'] or mark.mcount!=1: raise ValueError('Unmapped marker block or array insert')
                b=bbox.extents([mark]); mid=Vec2(b.center) if b.has_data else None
                corners=[(x,y) for x in (b.extmin.x,b.extmax.x) for y in (b.extmin.y,b.extmax.y)] if b.has_data else []
                found=[g for g in groups if mid is not None and is_point_in_polygon_2d(mid,[Vec2(v) for v in g['polygon']],abs_tol=tol)>0
                       and all(is_point_in_polygon_2d(Vec2(c),[Vec2(v) for v in g['polygon']],abs_tol=tol)>=0 for c in corners)]
                if len(found)!=1: unresolved.append(mark.dxf.handle)
                else: found[0]['tag_handles'].append(mark.dxf.handle)
        result['slots']={'raw_insert_count':sum(len(x['source_handles']) for x in groups)+len(outside),'distinct_in_scope':len(groups),
                         'tagged_slot_count':sum(bool(x['tag_handles']) for x in groups),'unassigned_marker_handles':unresolved,
                         'outside_or_crossing_slot_handles':outside,'instances':groups}
    if s.get('regions'):
        regions=[]
        for item in s['regions']:
            if not item.get('basis'): raise ValueError('Region meaning must be evidenced')
            e=checked_entity(d,item['handle'],m,'LWPOLYLINE'); ring=poly(e,tol)
            if not covers(site,ring,tol): raise ValueError('Region is outside or crosses selected scope')
            a=abs(signed_area(ring))
            regions.append({**item,'layer':e.dxf.layer,'area_units2':a,'area_m2':a*scale**2 if scale is not None else None})
        result['regions']=regions  # distinct entries are not automatically disjoint or additive
    if s.get('stadium_rings'):
        out=[]
        for pair in s['stadium_rings']:
            parent=checked_entity(d,pair['insert'].upper(),m,'INSERT')
            if parent.mcount!=1 or not pair.get('basis'): raise ValueError('Explicit single ring block and basis required')
            block=d.blocks[parent.dxf.name]; transform=parent.matrix44(); parts=[]
            for side,h in (('outer',pair['outer']),('inner',pair['inner'])):
                e=checked_entity(d,h,block,'LWPOLYLINE'); marks=list(e.get_points('b'))
                q=[transform.transform(v) for v in e.vertices_in_wcs()]
                if len(q)!=4 or max(v.z for v in q)-min(v.z for v in q)>tol:
                    raise ValueError('Expected four planar stadium vertices')
                arc=[i for i,(bulge,) in enumerate(marks) if math.isclose(abs(bulge),1,abs_tol=1e-8)]
                if len(arc)!=2 or (arc[1]-arc[0])!=2 or any(marks[i][0]*signed_area(list(e.get_points('xy')))<=0 for i in arc) or any(abs(marks[i][0])>1e-8 for i in range(4) if i not in arc):
                    raise ValueError('Expected two semicircles and two straight sides')
                i,j=arc; a,b,c,f=(q[(i+k)%4] for k in range(4)); u=b-a; v=c-b; w=f-c; t=a-f
                sx=transform.transform_direction((1,0,0)); sy=transform.transform_direction((0,1,0))
                if u.magnitude<=tol or v.magnitude<=tol or not math.isclose(sx.magnitude,sy.magnitude,rel_tol=1e-8) or abs(sx.dot(sy))>1e-8*sx.magnitude*sy.magnitude or abs(u.dot(v))>tol*max(u.magnitude,v.magnitude) or (u+w).magnitude>tol or (v+t).magnitude>tol:
                    raise ValueError('Ring not preserved as an orthogonal stadium')
                if not e.closed:
                    line_h=pair.get(side+'_closing_line')
                    if not line_h or abs(marks[-1][0])>1e-8:
                        raise ValueError('Open stadium requires a matching straight CAD edge')
                    line=checked_entity(d,line_h,block,'LINE')
                    start,end=map(transform.transform,(line.dxf.start,line.dxf.end)); diff=end-start
                    if diff.magnitude<=tol: raise ValueError('Zero length closing edge')
                    for point in (q[0],q[-1]):
                        v0=point-start; t0=v0.dot(diff)/diff.dot(diff)
                        if not -tol/diff.magnitude<=t0<=1+tol/diff.magnitude or (v0-diff*t0).magnitude>tol:
                            raise ValueError('Closing edge does not cover both open-polyline endpoints')
                mid1=xy((a+b)/2);mid2=xy((c+f)/2); dia=u.magnitude; length=v.magnitude
                parts.append({'child_handle':h,'diameter':dia,'straight_length':length,'area_units2':dia*length+math.pi*(dia/2)**2,
                              'arc_centers':sorted([mid1,mid2]),'explicit_closed':bool(e.closed)})
            a,b=parts
            if a['diameter']<=b['diameter'] or not all(near(u,v,tol) for u,v in zip(a['arc_centers'],b['arc_centers'])):
                raise ValueError('Inner/outer stadium centers or ordering do not match')
            # Conservative envelope covers both semicircles and the strip; never
            # label a possibly crossing stadium as measured within the scope.
            (x1,y1),(x2,y2)=a['arc_centers']; rr=a['diameter']/2
            xl,xh=min(x1,x2)-rr,max(x1,x2)+rr; yl,yh=min(y1,y2)-rr,max(y1,y2)+rr
            if not covers(site,[(xl,yl),(xh,yl),(xh,yh),(xl,yh)],tol):
                raise ValueError('Stadium envelope crosses scope; inspect/clip manually')
            area=a['area_units2']-b['area_units2']
            out.append({**pair,'outer_geometry':a,'inner_geometry':b,'area_units2':area,'area_m2':area*scale**2 if scale is not None else None})
        result['stadium_rings']=out
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dxf',type=Path);p.add_argument('selection',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.dxf.resolve()==a.output.resolve() or a.selection.resolve()==a.output.resolve():p.error('Refusing to overwrite input')
    v=measure(a.dxf,json.loads(a.selection.read_text(encoding='utf-8')))
    with a.output.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)


if __name__=='__main__': main()
