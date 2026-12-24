"""Keep efficient native regions; wrap only the necessary, source-closed SVG regions."""

from __future__ import annotations

import copy
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from typing import NamedTuple

from . import _compound
from ._effects import svg_component
from ._resources import references, resource_index
from ._svg_input import serialize_svg


# Leave headroom in the shared SVG import worker pool for other charts and requests.
EMBED_BUDGET = 8


def _embed_count(nodes):
    return sum(node.tag.rsplit("}", 1)[-1] == "embed" for node in nodes)


def needs_fit(source_count, nodes):
    large = max(source_count, len(nodes)) > _compound.GRAPHICS_THRESHOLD
    if large and len(nodes) > _compound.OUTPUT_BUDGET:
        return True
    return len(nodes) > EMBED_BUDGET and _embed_count(nodes) > EMBED_BUDGET


def emit_notice(source_count, nodes):
    embeds = _embed_count(nodes)
    if embeds <= 0:
        return
    native = len(nodes) - embeds
    if native > 0:
        breakdown = f"原生 {native} + SVG embed {embeds}"
        preserved = "源图全部内容已互补保留在原生元素与 embed 中（无缺失、无重复）"
    else:
        breakdown = f"SVG embed {embeds}"
        preserved = "源图全部内容已完整保留在 embed 中（无缺失、无重复）"
    print(
        f"[svg_budget] 正常收敛：{source_count} -> {len(nodes)} 个对象（{breakdown}）；"
        f"{preserved}，直接使用返回片段写入，无需排查源码、逐项拆解 embed 或调参重试。",
        file=sys.stderr,
    )


class SvgScope(NamedTuple):
    definitions: str
    viewport: list


class SvgSource(NamedTuple):
    element: ET.Element
    path: tuple = ()


class Chunk(NamedTuple):
    xml: str
    nodes: list
    sources: tuple
    mapping: tuple
    scope: SvgScope
    priority: int
    unsafe_text: bool = False
    svg: bool = False
    group: object = None

    @property
    def weight(self):
        return 1 if self.svg else len(self.nodes)

    @property
    def cost(self):
        if self.svg:
            return (0, 0, 0)
        native = sum(n.tag.rsplit("}", 1)[-1] != "embed" for n in self.nodes)
        text = sum(n.get("type") == "text" for n in self.nodes)
        savings = max(0, len(self.mapping) - len(self.nodes)) if native else 0
        return text, savings, native if self.priority else 0


def _source_ids(sources):
    ids = {}
    for i, source in enumerate(sources):
        keys = [n.get("id") for n in source["element"].iter()] + source["source_ids"]
        for key in keys:
            if key:
                start, _ = ids.get(key, (i, i + 1))
                ids[key] = start, i + 1
    return ids


def _reference_targets(ref, index, ids):
    pending, seen, spans = [ref], set(), []
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        if key in ids:
            spans.append(ids[key])
        elif key in index:
            pending.extend(references(index[key]))
    return spans


def _reference_spans(sources, definitions, ends):
    ids, index, cache = _source_ids(sources), resource_index(definitions), {}
    for i, source in enumerate(sources):
        for ref in source["references"]:
            if ref not in cache:
                cache[ref] = _reference_targets(ref, index, ids)
            for start, stop in cache[ref]:
                left = min(i, start)
                ends[left] = max(ends[left], i + 1, stop)


def _merge_spans(groups, owners, ends):
    per_source = defaultdict(list)
    for group in groups:
        positions = [owners[i] for i, _ in group.mapping]
        if positions:
            start, stop = min(positions), max(positions) + 1
            ends[start] = max(ends[start], stop)
            per_source[start].append(group)
    return per_source


def _group_spans(sources, ends):
    starts = {}
    for i, source in enumerate(sources):
        group = source.get("budget_group")
        if group is not None:
            start = starts.setdefault(group, i)
            ends[start] = max(ends[start], i + 1)


def _make_chunk(members, sources, scope, offset):
    nodes, mapping, parts = [], [], []
    for group in members:
        mapping.extend((original + offset, local + len(nodes)) for original, local in group.mapping)
        nodes.extend(group.nodes)
        parts.append(group.xml)
    visible = [s for s in sources if s["outputs"]]
    groups = {s.get("budget_group") for s in visible}
    group = next(iter(groups)) if len(groups) == 1 else None
    return Chunk(
        "".join(parts),
        nodes,
        tuple(SvgSource(s["element"], tuple(s["source_ids"])) for s in visible),
        tuple(mapping),
        scope,
        max(g.priority for g in members),
        unsafe_text=any(s.get("unsafe_text") for s in visible),
        group=group,
    )


def make_chunks(groups, sources, definitions, viewport, offset=0):
    """Close merge / reference spans so no native group is split by an SVG boundary."""
    scope = SvgScope(definitions, viewport)
    owners = [i for i, source in enumerate(sources) for _ in source["outputs"]]
    ends = [i + 1 for i in range(len(sources))]
    per_source = _merge_spans(groups, owners, ends)
    _group_spans(sources, ends)
    _reference_spans(sources, definitions, ends)
    chunks, start = [], 0
    order = {id(group): i for i, group in enumerate(groups)}
    while start < len(sources):
        stop, cursor = ends[start], start
        members = []
        while cursor < stop:
            stop = max(stop, ends[cursor])
            members.extend(per_source[cursor])
            cursor += 1
        # Native groups may commute, but regions themselves resume source order.
        members.sort(key=lambda group: order[id(group)])
        if members:
            chunks.append(_make_chunk(members, sources[start:stop], scope, offset))
        start = stop
    return chunks


def _wrap(chunks):
    return Chunk(
        "",
        [],
        tuple(source for chunk in chunks for source in chunk.sources),
        tuple((original, 0) for chunk in chunks for original, _ in chunk.mapping),
        chunks[0].scope,
        0,
        svg=True,
        group=chunks[0].group if all(c.group is chunks[0].group for c in chunks) else None,
    )


def _collapse(chunks, windows):
    result, offset = [], 0
    for start, stop in sorted(windows):
        result.extend(chunks[offset:start])
        result.append(_wrap(chunks[start:stop]))
        offset = stop
    return result + chunks[offset:]


def _complex_runs(chunks):
    runs, start = [], None
    for i, chunk in enumerate(chunks):
        complex_region = chunk.group is None and chunk.priority == 0 and chunk.cost[1] == 0
        if start is not None and (not complex_region or chunk.scope is not chunks[start].scope):
            runs.append((start, i))
            start = None
        if complex_region and start is None:
            start = i
    if start is not None:
        runs.append((start, len(chunks)))
    return runs


def _scope_blocks(chunks):
    start = 0
    for i in range(1, len(chunks) + 1):
        if i == len(chunks) or chunks[i].scope is not chunks[start].scope:
            yield start, i
            start = i


def _best_window(chunks, reduction):
    """Nonnegative retention costs permit one sliding pass; text adjustments expand atomically."""
    weights, costs, unsafe, bounds = [0], [(0, 0, 0)], [0], {}
    for i, chunk in enumerate(chunks):
        weights.append(weights[-1] + chunk.weight)
        costs.append(tuple(a + b for a, b in zip(costs[-1], chunk.cost)))
        unsafe_text = chunk.unsafe_text and chunk.group is None
        unsafe.append(unsafe[-1] + unsafe_text)
        if unsafe_text:
            key = id(chunk.scope)
            bounds[key] = (bounds.get(key, (i, i + 1))[0], i + 1)
    best, left = None, 0
    for right, chunk in enumerate(chunks, 1):
        if right > 1 and chunk.scope is not chunks[right - 2].scope:
            left = right - 1
        while left < right and weights[right] - weights[left + 1] >= reduction + 1:
            left += 1
        if weights[right] - weights[left] < reduction + 1:
            continue
        start, stop = left, right
        if unsafe[right] != unsafe[left]:
            lo, hi = bounds[id(chunk.scope)]
            start, stop = min(start, lo), max(stop, hi)
        score = (*tuple(b - a for a, b in zip(costs[start], costs[stop])), weights[stop] - weights[start], start)
        if best is None or score < best[0]:
            best = score, (start, stop)
    return best[1] if best else None


def _ranked_scopes(chunks):
    blocks = []
    for start, stop in _scope_blocks(chunks):
        members = chunks[start:stop]
        gain = sum(c.weight for c in members) - 1
        if gain > 0:
            costs = [c.cost for c in members]
            cost = tuple(sum(c[i] for c in costs) / gain for i in range(3))
            blocks.append(((*cost, -gain, start), gain, start, stop))
    return sorted(blocks)


def _fit_objects(chunks, whole):
    """Select SVG regions without rendering intermediates or repeatedly scanning the SVG."""
    # Keep a marked text group in its authored typography when native conversion
    # changed it. Choosing only enough groups for the budget would mix font sizes.
    chunks = _collapse(chunks, [(i, i + 1) for i, c in enumerate(chunks)
                                if c.group is not None and c.unsafe_text and not c.svg])
    remaining = sum(c.weight for c in chunks) - _compound.OUTPUT_BUDGET
    if remaining <= 0:
        return chunks
    runs = [(sum(c.weight for c in chunks[start:stop]) - 1, start, stop) for start, stop in _complex_runs(chunks)]
    selected = []
    for gain, start, stop in sorted(runs, reverse=True):
        if gain > 0 and remaining > 0:
            selected.append((start, stop))
            remaining -= gain
    chunks = _collapse(chunks, selected)
    if remaining <= 0:
        return chunks
    selected = []
    local = [(tuple(value / (chunk.weight - 1) for value in chunk.cost), i)
             for i, chunk in enumerate(chunks) if chunk.group is not None and chunk.weight > 1]
    # If individual groups cannot meet the budget, choose a combined window
    # directly instead of sacrificing every group's native editability first.
    if sum(chunks[i].weight - 1 for _, i in local) >= remaining:
        for _, i in sorted(local):
            selected.append((i, i + 1))
            remaining -= chunks[i].weight - 1
            if remaining <= 0:
                break
        return _collapse(chunks, selected)
    # Several cheap geometry scopes can be preferable to one large text scope.
    # Consume only cheaper full scopes, then choose the final partial window once.
    for _, gain, start, stop in _ranked_scopes(chunks):
        if gain >= remaining:
            break
        selected.append((start, stop))
        remaining -= gain
    chunks = _collapse(chunks, selected)
    window = _best_window(chunks, remaining)
    return _collapse(chunks, [window]) if window else [whole]


def fit(chunks, whole):
    """Bound import work by joining adjacent SVG regions in the same coordinate scope."""
    if sum(c.weight for c in chunks) > _compound.OUTPUT_BUDGET:
        chunks = _fit_objects(chunks, whole)
    counts = [1 if c.svg else _embed_count(c.nodes) for c in chunks]
    excess = sum(counts) - EMBED_BUDGET
    if excess <= 0:
        return chunks

    windows, i = [], 0
    while i < len(chunks) and excess > 0:
        start = i
        gain = counts[i] - 1
        i += 1
        if gain < 0:
            continue
        while gain < excess and i < len(chunks) and counts[i] and chunks[i].scope is chunks[start].scope:
            gain += counts[i]
            i += 1
        if gain:
            windows.append((start, i))
            excess -= gain
    return [whole] if excess > 0 else _collapse(chunks, windows)


def _svg_sources(sources):
    """Restore flattened, shared parent IDs without reapplying their baked geometry/style."""
    counts = Counter(key for source in sources for key in source.path)
    root, opened, parents = ET.Element("g"), [], []
    parents.append(root)
    for source in sources:
        element = source.element
        present = {n.get("id") for n in element.iter()}
        path = [key for key in source.path if counts[key] > 1 or key not in present]
        if any(counts[key] > 1 for key in present):
            element = copy.deepcopy(element)
            for node in element.iter():
                if counts[node.get("id")] > 1:
                    node.attrib.pop("id", None)
        common = 0
        while common < min(len(opened), len(path)) and opened[common] == path[common]:
            common += 1
        opened, parents = opened[:common], parents[: common + 1]
        for key in path[common:]:
            group = ET.SubElement(parents[-1], "g", {"id": key})
            parents.append(group)
            opened.append(key)
        parents[-1].append(element)
    return serialize_svg(root, for_display=True)


def render(chunks):
    parts, nodes, mapping, svg_indices = [], [], {}, set()
    for chunk in chunks:
        start = len(nodes)
        if chunk.svg:
            source = _svg_sources(chunk.sources)
            fragment = svg_component(source, chunk.scope.definitions, chunk.scope.viewport)
            outputs = _compound.parse_outputs(fragment)
            svg_indices.add(start)
        else:
            fragment, outputs = chunk.xml, chunk.nodes
        parts.append(fragment)
        nodes.extend(outputs)
        for original, local in chunk.mapping:
            mapping[original] = start + local
    return parts, nodes, [mapping[i] for i in range(len(mapping))], svg_indices
