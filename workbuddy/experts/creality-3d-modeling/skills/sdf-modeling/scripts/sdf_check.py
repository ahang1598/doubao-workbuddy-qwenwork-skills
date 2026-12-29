#!/usr/bin/env python3
"""SDF sampling diagnostics. Sampling does not certify mesh quality or wall thickness."""
import warnings
import numpy as np
from scipy import ndimage


def _values(field, x, y, z):
    values = np.broadcast_to(np.asarray(field(x, y, z), dtype=float), np.shape(x))
    if not np.isfinite(values).all():
        raise ValueError('SDF contains non-finite values')
    return values


def highest_solid_z(field, xs, ys, z_hi, coarse=0.5, refine=30, z_lo=-0.2):
    """Refine the highest sampled solid interval. Thin features may be missed.

    Return NaN for missing solids. Require an air layer at z_hi.
    Process one layer at a time to bound memory.
    """
    xs, ys = np.broadcast_arrays(np.asarray(xs, float), np.asarray(ys, float))
    if coarse <= 0 or z_hi <= z_lo or refine < 0:
        raise ValueError('Invalid scan bounds, step or refinement count')
    if (_values(field, xs, ys, np.full_like(xs, z_hi)) <= 0).any():
        raise ValueError('Scan upper bound intersects solid; increase z_hi')
    found = np.zeros(xs.shape, dtype=bool)
    lo = np.full(xs.shape, np.nan)
    hi = np.full(xs.shape, np.nan)
    previous = z_hi
    levels = list(np.arange(z_hi - coarse, z_lo, -coarse)) + [z_lo]
    for zz in levels:
        hit = (_values(field, xs, ys, np.full_like(xs, zz)) < 0) & ~found
        lo[hit], hi[hit] = zz, previous
        found |= hit
        if found.all():
            break
        previous = zz
    if found.any():
        lx, hx = lo[found], hi[found]
        for _ in range(refine):
            mid = (lx + hx) / 2
            inside = _values(field, xs[found], ys[found], mid) < 0
            lx = np.where(inside, mid, lx)
            hx = np.where(inside, hx, mid)
        lo[found] = lx
    return lo


def _slice(field, half_l, half_w, z, margin, step):
    if min(half_l, half_w, margin, step) <= 0:
        raise ValueError('Slice dimensions, margin and step must be positive')
    gx = np.arange(-half_l - margin, half_l + margin, step)
    gy = np.arange(-half_w - margin, half_w + margin, step)
    xx, yy = np.meshgrid(gx, gy, indexing='ij')
    mask = _values(field, xx, yy, np.full_like(xx, z)) < 0
    if mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any():
        raise ValueError('Slice touches sampling boundary; increase bounds')
    return gx, gy, mask


def outline_extent(field, half_l, half_w, z, margin=8.0, step=0.3):
    """Return sampled bounds at one Z level; reject empty or clipped slices."""
    gx, gy, mask = _slice(field, half_l, half_w, z, margin, step)
    if not mask.any():
        raise ValueError(f'No sampled solid at z={z:g}; outline is unverified')
    ix, iy = np.where(mask)
    return float(gx[ix.min()]), float(gx[ix.max()]), float(gy[iy.min()]), float(gy[iy.max()])


def cross_sections(field, half_l, half_w, z_levels, step=0.4):
    """Return component counts and areas; do not filter out small parts."""
    out = []
    for zl in z_levels:
        _, _, mask = _slice(field, half_l, half_w, zl, 3.0, step)
        labels, count = ndimage.label(mask)
        areas = np.bincount(labels.ravel())[1:] * step * step
        out.append((float(zl), count, float(areas.sum()), sorted(areas.tolist())))
    return out


def equivalent_section_diameters(field, half_l, half_w, z_levels, step=0.25):
    """Area-equivalent circle diameters, NOT minimum width or wall thickness."""
    out = []
    for z, count, _, areas in cross_sections(field, half_l, half_w, z_levels, step):
        if areas:
            out.append((z, float(2 * np.sqrt(min(areas) / np.pi)), count))
    return out


def min_feature_diameter(*args, **kwargs):
    """Compatibility alias. Never interpret this as wall thickness."""
    warnings.warn('Use equivalent_section_diameters; this is NOT wall thickness',
                  DeprecationWarning, stacklevel=2)
    return equivalent_section_diameters(*args, **kwargs)


def report(field, L, W, H, z_levels=None, leg_z_levels=None, verbose=True):
    """Return diagnostics. Minimum wall thickness remains explicitly unverified."""
    if min(L, W, H) <= 0:
        raise ValueError('Design dimensions must be positive')
    levels = z_levels if z_levels is not None else [H * f for f in (.01, .1, .3, .6, .8, .88, .97)]
    legs = leg_z_levels if leg_z_levels is not None else [H * f for f in (.01, .2, .4, .7)]
    res = {
        'outline': outline_extent(field, L / 2, W / 2, H - min(2.0, H * .05)),
        'sections': cross_sections(field, L / 2, W / 2, levels),
        'equivalent_section_diameters': equivalent_section_diameters(field, L / 2, W / 2, legs),
        'minimum_wall_thickness': {'status': 'unverified',
                                   'reason': '截面面积不能证明最小壁厚；需另做局部厚度测量。'},
    }
    if verbose:
        print('SDF sampled outline:', res['outline'])
        print('SDF sampled sections:', res['sections'])
        print('Equivalent diameters (NOT wall thickness):', res['equivalent_section_diameters'])
        print('Minimum wall thickness: UNVERIFIED')
    return res


def report_top_bulge(field, inside_fn, plate_top_fn, L, W, H,
                     n=2000, seed=7, verbose=True):
    """Compare sampled heights. Missing samples are errors, never zero deviation."""
    if min(L, W, H, n) <= 0:
        raise ValueError('Dimensions and sample count must be positive')
    rng = np.random.default_rng(seed)
    batches, count = [], 0
    for _ in range(30):
        xs = rng.uniform(-L / 2, L / 2, n * 3)
        ys = rng.uniform(-W / 2, W / 2, n * 3)
        mask = np.asarray(inside_fn(xs, ys), bool)
        take = np.c_[xs[mask], ys[mask]][:n - count]
        batches.append(take)
        count += len(take)
        if count == n:
            break
    if count < n:
        raise ValueError('Cannot sample enough interior points; check outline or sample count')
    pts = np.concatenate(batches)
    real = highest_solid_z(field, pts[:, 0], pts[:, 1], H + 20.0)
    theoretical = np.asarray(plate_top_fn(pts[:, 0], pts[:, 1]), float)
    if not np.isfinite(real).all() or not np.isfinite(theoretical).all():
        raise ValueError('Surface sample missing or non-finite; top-bulge check failed')
    deviation = float((real - theoretical).max())
    minimum = float(real.min())
    if verbose:
        print(f'Sampled top deviation: {deviation:+.3f} mm; lowest surface: {minimum:.3f} mm')
    return deviation, minimum
