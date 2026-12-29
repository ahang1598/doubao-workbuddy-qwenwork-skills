#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
台面 + 四腿增高台构件族 —— 通用参数化 SDF 建模 demo

适用：增高台 / 支架 / 喂食台 / 展示底座等"水平台面 + 四角支腿"类构件。
没有 CAD 内核（BREP）时，用 SDF 隐式场 + marching cubes 生成封闭流形网格，
再简化后导出 STL，可直接导入 Creality Print 切片。

设计要素：
  1. 台面：外圈平沿 + 近垂直侧壁下沉 + 平底凹槽（wall_t 越小越接近垂直）。
  2. 四角：上粗下细的锥形支腿，落地端外张提高抗倾覆，底部带小脚垫。
  3. 台面为等厚壳体，下表面跟随上表面起伏，形成微拱腹。
  4. 支撑需求依赖凹槽、朝向、跨度与切片设置，需在目标切片器中验证。

用法：
    python3 sdf_plate_legs.py                     # 默认参数 → ./out/
    python3 sdf_plate_legs.py --height 55         # 改总高
    python3 sdf_plate_legs.py --res 0.5           # 提高网格精度
    python3 sdf_plate_legs.py --recess_depth 14   # 凹槽更深
    python3 sdf_plate_legs.py --no-check          # 跳过 SDF 校验
"""

import argparse
import json
import os
import sys
import tempfile

import numpy as np
import trimesh
from skimage import measure

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf_check  # noqa: E402
from mesh_validation import validate_mesh, require_valid, artifact_hashes

# ============================================================
# 一、设计参数（单位：mm）—— 改这里就能重新生成
# ============================================================
P = dict(
    # ---- 台面外形 ----
    length      = 250.0,   # 长（X）
    width       = 140.0,   # 宽（Y）
    height      = 65.0,    # 总高 = 外圈平沿的高度
    corner_r    = 18.0,    # 平面圆角半径

    # ---- 台面凹槽 ----
    recess_depth = 10.0,   # 凹槽深度（相对外圈平沿）
    rim_width    = 12.0,   # 外圈平沿宽度（垂直侧壁之前的一段）
    wall_t       = 1.4,    # 侧壁过渡带宽：越小越接近垂直
    shell        = 9.0,    # 台面壳厚

    # ---- 四角支腿 ----
    leg_r_top   = 9.0,     # 支腿顶部半径
    leg_r_bot   = 6.0,     # 支腿底部半径（不含脚垫）
    leg_inset_x = 96.0,    # 支腿顶面中心 X
    leg_inset_y = 46.0,    # 支腿顶面中心 Y
    leg_splay_x = 12.0,    # 落地端相对顶端外张（X）
    leg_splay_y = 9.0,     # 落地端相对顶端外张（Y）
    leg_top_z   = 48.0,    # 支腿顶面高度（需嵌入台面壳体 ~2mm）
    foot_flare  = 1.2,     # 底部小脚垫外扩量
    foot_h      = 4.0,     # 脚垫高度
    blend       = 5.0,     # 支腿与台面的融合圆角（0 = 硬相交）

    # ---- 网格 ----
    res         = 0.65,    # 体素边长
    pad         = 3.0,     # 包围盒外扩
    target_tris = 45000,   # 简化目标面数
)


# ============================================================
# 二、SDF 基元
# ============================================================
def sd_rounded_rect2d(px, py, hx, hy, r):
    """二维圆角矩形有向距离。负 = 内部。hx/hy 为半宽，r 为圆角半径。"""
    qx = np.abs(px) - (hx - r)
    qy = np.abs(py) - (hy - r)
    return (np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
            + np.minimum(np.maximum(qx, qy), 0.0) - r)


def smin(a, b, k):
    """二次平滑并集（产生融合圆角）。k<=0 退化为硬相交。"""
    if k <= 1e-6:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def plate_top(P, x, y):
    """台面上表面高度场：外圈平沿 -> 近垂直侧壁 -> 平底凹槽。"""
    d2 = sd_rounded_rect2d(x, y, P['length'] / 2.0, P['width'] / 2.0, P['corner_r'])
    t = np.clip((-d2 - P['rim_width']) / P['wall_t'], 0.0, 1.0)
    return P['height'] - P['recess_depth'] * t, d2


def inside_outline(P, x, y):
    """平面轮廓内 1mm 的布尔掩码（供顶包检查取点）。"""
    _, d2 = plate_top(P, x, y)
    return d2 < -1.0


def build_sdf(P, x, y, z):
    """整体场：<0 表示实体内部。"""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)

    z_top, d2 = plate_top(P, x, y)
    z_bot = z_top - P['shell']
    d = np.maximum(np.maximum(z - z_top, z_bot - z), d2)

    zt = P['leg_top_z']
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            xt, yt = sx * P['leg_inset_x'], sy * P['leg_inset_y']
            xb, yb = xt + sx * P['leg_splay_x'], yt + sy * P['leg_splay_y']

            t = np.clip(z / zt, 0.0, 1.0)
            cx = xb + (xt - xb) * t
            cy = yb + (yt - yb) * t

            # 幂次收缩：锥形 + 底部脚垫外扩
            base = np.clip(1.0 - z / zt, 0.0, 1.0)
            r = P['leg_r_top'] + (P['leg_r_bot'] - P['leg_r_top']) * (base ** 1.5)
            padw = np.clip(1.0 - z / P['foot_h'], 0.0, 1.0)
            r = r + P['foot_flare'] * (padw ** 2)
            rr = np.minimum(r * 0.45, 5.0)      # 截面自身的小圆角

            d_sec = sd_rounded_rect2d(x - cx, y - cy, r, r, rr)
            d_cap = np.maximum(-z, z - zt)
            # 历史融合权重。它不是采样精度修复；与 smin 组合会影响融合形状。
            d_leg = np.maximum(d_sec, d_cap) * 0.75

            d = smin(d, d_leg, P['blend'])
    return d


# ============================================================
# 三、主流程
# ============================================================
def main():
    ap = argparse.ArgumentParser()
    for k, v in P.items():
        ap.add_argument('--' + k, type=type(v), default=None if k == 'leg_top_z' else v)
    ap.add_argument('--outdir', default='out')
    ap.add_argument('--name', default='plate_legs_riser')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--tolerance', type=float, default=0.75, help='外尺寸允许偏差 mm，按任务要求设置')
    ap.add_argument('--max-voxels', type=int, default=60000000)
    args = ap.parse_args()
    for k in P:
        P[k] = getattr(args, k)
    if P['leg_top_z'] is None:
        P['leg_top_z'] = P['height'] - P['recess_depth'] - P['shell'] + 2.0
    if not all(np.isfinite(v) for v in P.values()):
        ap.error('所有参数必须是有限数值')
    positive = ('length', 'width', 'height', 'corner_r', 'rim_width', 'wall_t',
                'shell', 'leg_r_top', 'leg_r_bot', 'leg_top_z', 'foot_h', 'res', 'pad')
    if any(P[k] <= 0 for k in positive) or any(P[k] < 0 for k in P if k not in positive):
        ap.error('尺寸/步长必须为正，其余参数不得为负')
    if not np.isfinite(args.tolerance) or args.tolerance <= 0 or args.max_voxels <= 0:
        ap.error('tolerance 和 max-voxels 必须为正')
    if P['corner_r'] > min(P['length'], P['width']) / 2:
        ap.error('圆角半径超出台面尺寸')
    if P['height'] - P['recess_depth'] - P['shell'] <= 0 or P['leg_top_z'] >= P['height']:
        ap.error('凹槽、壳厚与支腿高度不相容')
    if not args.name or os.path.basename(args.name) != args.name:
        ap.error('name 必须是不含目录的文件名')
    os.makedirs(args.outdir, exist_ok=True)

    # ---- SDF 校验（在网格生成前跑，便宜且可靠）----
    diagnostics = {'status': 'unverified', 'reason': 'SDF sampling skipped by --no-check'}
    top_deviation = None
    if not args.no_check:
        field = lambda x, y, z: build_sdf(P, x, y, z)
        print('----- SDF 采样校验 -----')
        diagnostics = sdf_check.report(field, P['length'], P['width'], P['height'])
        top_deviation, _ = sdf_check.report_top_bulge(
            field,
            lambda x, y: inside_outline(P, x, y),
            lambda x, y: plate_top(P, x, y)[0],
            P['length'], P['width'], P['height'])

    # ---- 体素化 + marching cubes ----
    pad, res = P['pad'], P['res']
    half_x = max(P['length'] / 2, P['leg_inset_x'] + P['leg_splay_x'] + max(P['leg_r_top'], P['leg_r_bot'] + P['foot_flare']))
    half_y = max(P['width'] / 2, P['leg_inset_y'] + P['leg_splay_y'] + max(P['leg_r_top'], P['leg_r_bot'] + P['foot_flare']))
    x0, x1 = -half_x - pad, half_x + pad
    y0, y1 = -half_y - pad, half_y + pad
    z0, z1 = -pad, P['height'] + pad
    nx = int(np.ceil((x1 - x0) / res)) + 1
    ny = int(np.ceil((y1 - y0) / res)) + 1
    nz = int(np.ceil((z1 - z0) / res)) + 1
    if nx * ny * nz > args.max_voxels:
        ap.error('体素数超出预算，请增大 --res 或显式调整 --max-voxels')
    print(f'\n体素网格 {nx}x{ny}x{nz} = {nx*ny*nz/1e6:.2f} M voxels')

    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    zs = np.linspace(z0, z1, nz)
    print('计算 SDF ...')
    F = np.empty((nx, ny, nz), dtype=np.float32)
    for j in range(0, nz, 4):
        F[:, :, j:j+4] = build_sdf(P, xs[:, None, None], ys[None, :, None], zs[None, None, j:j+4])
    if not np.isfinite(F).all():
        raise ValueError('SDF contains non-finite values')
    if any(np.any(face <= 0) for face in (F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1])):
        raise ValueError('Solid touches voxel boundary; increase --pad')

    print('Marching cubes ...')
    verts, faces, _, _ = measure.marching_cubes(
        F, level=0.0, spacing=(xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]), allow_degenerate=False)
    verts = verts + np.array([x0, y0, z0])
    del F

    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    print(f'原始网格 {len(mesh.faces)} 面')
    if mesh.volume < 0:
        mesh.invert()

    if P['target_tris'] and P['target_tris'] < len(mesh.faces):
        try:
            import fast_simplification
            v2, f2 = fast_simplification.simplify(
                np.asarray(mesh.vertices, dtype=np.float32),
                np.asarray(mesh.faces, dtype=np.int64),
                target_count=int(P['target_tris']))
            # 简化输出含重复顶点；必须量化到 float32（与 STL 落盘值一致）并合并，
            # 否则内存中水密、STL 重载即出现微裂缝。
            v32 = np.asarray(v2, dtype=np.float32).astype(np.float64)
            m2 = trimesh.Trimesh(vertices=v32, faces=f2, process=True)
            m2.update_faces(m2.nondegenerate_faces())
            m2.update_faces(m2.unique_faces())
            m2.merge_vertices()
            if m2.volume < 0:
                m2.invert()
            candidate = validate_mesh(m2, [P['length'], P['width'], P['height']], args.tolerance)
            accepted = False
            if candidate['delivery_allowed']:
                # 落盘重载复核：内存通过不算数，STL float32 量化路径必须一致。
                probe = os.path.join(tempfile.gettempdir(), 'simplify_probe.stl')
                m2.export(probe)
                reloaded = trimesh.load(probe)
                os.unlink(probe)
                if (reloaded.is_watertight and len(reloaded.faces) == len(m2.faces)
                        and np.allclose(reloaded.bounds, m2.bounds, atol=1e-3)):
                    mesh = m2
                    accepted = True
                    print(f'简化后 {len(mesh.faces)} 面（STL 重载复核通过）')
            if not accepted:
                print('简化网格未通过几何检查或落盘复核，保留原始网格')
        except Exception as e:
            print('简化失败:', e)

    # ---- 网格检查 ----
    print('\n===== 网格检查 =====')
    bb = mesh.bounds
    dims = bb[1] - bb[0]
    print(f'包围盒 X {bb[0][0]:.2f}~{bb[1][0]:.2f}  '
          f'Y {bb[0][1]:.2f}~{bb[1][1]:.2f}  Z {bb[0][2]:.2f}~{bb[1][2]:.2f}')
    print(f'整体尺寸: {dims[0]:.2f} x {dims[1]:.2f} x {dims[2]:.2f} mm')
    print(f'水密: {mesh.is_watertight}  连通体: {len(mesh.split(only_watertight=False))}')
    print(f'封闭体积: {abs(mesh.volume)/1000:.1f} cm³')

    validation = validate_mesh(mesh, [P['length'], P['width'], P['height']], args.tolerance)
    if top_deviation is not None:
        validation['checks'].append(dict(name='sampled_top_bulge',
            status='pass' if abs(top_deviation) <= args.tolerance else 'fail',
            value=top_deviation, tolerance_mm=args.tolerance))
    if any(c['status'] == 'fail' for c in validation['checks']):
        validation.update(status='fail', geometry_status='fail', delivery_allowed=False)
    validation['sdf_diagnostics'] = diagnostics
    validation_p = os.path.join(args.outdir, args.name + '.validation.json')
    with open(validation_p, 'w', encoding='utf-8') as f:
        json.dump(validation, f, ensure_ascii=False, indent=2, allow_nan=False)
    require_valid(validation)

    stl_p = os.path.join(args.outdir, args.name + '.stl')
    obj_p = os.path.join(args.outdir, args.name + '.obj')
    mesh.export(stl_p)
    mesh.export(obj_p)
    validation['artifacts'] = artifact_hashes([stl_p, obj_p])
    with open(validation_p, 'w', encoding='utf-8') as f:
        json.dump(validation, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f'\n导出 {stl_p}  {os.path.getsize(stl_p)/1e6:.2f} MB')
    print(f'导出 {obj_p}')

    info = dict(
        overall=[float(P['length']), float(P['width']), float(P['height'])],
        actual_overall_mm=dims.tolist(),
        parameters=dict(P),
        validation_report=os.path.basename(validation_p),
        engineering_status='unverified',
        recess_depth=P['recess_depth'], rim_width=P['rim_width'],
        shell=P['shell'],
        leg_dia_top=P['leg_r_top'] * 2,
        leg_dia_bot=(P['leg_r_bot'] + P['foot_flare']) * 2,
        base_footprint=[(P['leg_inset_x'] + P['leg_splay_x'] + P['leg_r_bot'] + P['foot_flare']) * 2,
                        (P['leg_inset_y'] + P['leg_splay_y'] + P['leg_r_bot'] + P['foot_flare']) * 2],
        enclosed_cm3=round(abs(mesh.volume) / 1000, 1),
        tris=len(mesh.faces), watertight=bool(mesh.is_watertight),
    )
    with open(os.path.join(args.outdir, args.name + '.spec.json'), 'w') as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print('导出 spec.json（可喂给 make_preview.py 的 --spec）')
    return stl_p


if __name__ == '__main__':
    main()
