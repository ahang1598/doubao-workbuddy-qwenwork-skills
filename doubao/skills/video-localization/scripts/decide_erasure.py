#!/usr/bin/env python3
"""Run watermark detection and OCR classification with Router."""
import argparse
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
import fcntl
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
from threading import Event
import time

from erase_plan import box, frame_times, number, preview
from moving_watermarks import load_tracks, propose_tracks, validate_tracks
from prepare_input import prepare_task, read_result
from prepare_media import save_json
from run_mediakit import error_code, tls_handshake_not_sent
from state_io import StateError


REFERENCES = Path(__file__).resolve().parents[1] / "references"
ROUTER = "video-understand-router"
ROUTER_CONCURRENCY = 3
ROUTER_POLL_INTERVAL = 5
ROUTER_RATE_LIMIT = "RequestLimitExceeded"
ROUTER_RETRY_DELAYS = (5, 10)
WATERMARK = "watermark-decision"
TEXT = "erasure-decision"
RECHECK = "erasure-recheck-box"
MOVING = "moving-watermark"


def last_preview_sample(video, duration):
    rate = Fraction(video.get("avg_frame_rate", "0/1").replace("0/0", "0/1"))
    return duration - (float(1 / rate) if rate > 0 else 1 / 30)


def preview_times(media, candidates):
    video = media["video"]
    duration = number(video.get("duration", media["duration"]))
    if duration <= 0:
        raise ValueError("无效的视频时长")
    # The existing renderer includes the first and last decoded frames.
    last_sample = last_preview_sample(video, duration)
    times = [0.1, 0.5, *(duration * i / 12 for i in range(1, 12))]
    times.extend(candidate_time(candidate, duration) for candidate in candidates)
    return sorted({time for time in times if 0 < time < last_sample})


def candidate_time(candidate, duration):
    _, _, start, end, _ = candidate
    start, end = number(start), number(end)
    if not 0 <= start <= end or start >= duration:
        raise ValueError("OCR 候选的起止时段无效或不在视频范围内")
    return (start + min(end, duration)) / 2


def candidate_pages(media, candidates, mapping):
    duration = number(media["video"].get("duration", media["duration"]))
    last_sample = last_preview_sample(media["video"], duration)
    pages = {}
    for index, rows in enumerate(mapping):
        for row in rows:
            for time in row:
                pages.setdefault(time, index)  # Each preview includes the first and last frames.
    grouped = [[] for _ in mapping]
    for candidate in candidates:
        time = candidate_time(candidate, duration)
        # The renderer replaces sample times in the final frame with last_frame.
        key = "last_frame" if time >= last_sample else time
        if key not in pages:
            raise ValueError(f"OCR 候选 {candidate[0]} 缺少对应预览图格")
        grouped[pages[key]].append(candidate)
    return grouped


def render_pages(media, candidates, directory):
    times = preview_times(media, candidates)
    images, mapping = [], []
    # The renderer adds the first and last frames to each page.
    samples_per_page = 10
    for offset in range(0, len(times) or 1, samples_per_page):
        page = directory / f"{len(images) + 1:03}"
        page.mkdir(parents=True, exist_ok=True)
        preview(media, [], times[offset:offset + samples_per_page], page)
        samples = json.loads((page / "preview-times.json").read_text())
        mapping.append([samples[i:i + 3] for i in range(0, len(samples), 3)])
        images.append(str(page / "preview.png"))
    return images, mapping


def read_decisions(results, expected):
    decisions = {}
    for name, ids in expected.items():
        path = Path(results[name]["result_file"])
        pending = set(ids)
        try:
            for content in read_result(path)["contents"]:
                content = content.strip()
                if content.startswith("```") and content.endswith("```"):
                    content = "\n".join(content.splitlines()[1:-1])
                rows = json.loads(content)
                if not isinstance(rows, list):
                    raise ValueError("decision array expected")
                for row in rows:
                    identity = row["id"]
                    if identity not in pending or row["decision"] not in ("erase", "keep", "uncertain"):
                        raise ValueError("unexpected candidate or decision")
                    if not isinstance(row["reason"], str) or not row["reason"].strip():
                        raise ValueError("reason expected")
                    pending.remove(identity)
                    decisions[identity] = {key: row[key] for key in ("id", "decision", "reason")}
            if pending:
                raise ValueError("missing candidates")
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{name} 的擦留结果不完整或格式无效，请查看 {path}") from error
    return decisions


def render_recheck(media, candidates, directory):
    video = media["video"]
    duration = number(video.get("duration", media["duration"]))
    source = media["source"].get("path")
    options = []
    if not source or not Path(source).is_file():
        source = media["source"].get("url")
        if not source:
            raise ValueError("原片文件不可读，素材清单中也没有备用 URL")
        options = ["-rw_timeout", "10000000"]
    times = frame_times(source, options)
    directory.mkdir(parents=True, exist_ok=True)
    images = []
    for index, candidate in enumerate(candidates, 1):
        sample = candidate_time(candidate, duration)
        position = bisect_left(times, sample)
        time = min(times[max(0, position - 1):position + 1], key=lambda t: abs(t - sample))
        identity, _, _, _, coordinates = candidate
        left, top, right, bottom = box(coordinates)
        x, y = max(0, math.floor(left)), max(0, math.floor(top))
        right, bottom = min(video["width"], math.ceil(right)), min(video["height"], math.ceil(bottom))
        if x >= right or y >= bottom:
            raise ValueError(f"{identity} 的 OCR 框与画面无交集，无法生成补查图")
        image = directory / f"{index:03}.png"
        image.unlink(missing_ok=True)
        result = subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            *options, "-ss", f"{max(0, time - 1e-6):.6f}", "-i", source, "-map", "0:v:0",
            "-vf", f"drawbox=x={x}:y={y}:w={right - x}:h={bottom - y}:color=red:t=2",
            "-frames:v", "1", "-update", "1", str(image),
        ], capture_output=True)
        if result.returncode or not image.is_file() or not image.stat().st_size:
            raise ValueError(f"无法为 {identity} 生成带框补查帧：{time} 秒")
        images.append({"image": str(image), "time": time, "id": identity})
    return images


def router_rejected_by_rate_limit(data):
    return data.get("success") is False and not data.get("task_id") and error_code(data) == ROUTER_RATE_LIMIT


def router_attempt(work, page):
    retry_at = 0
    for index in range(len(ROUTER_RETRY_DELAYS) + 1):
        attempt = f"{page}-retry-{index:02d}" if index else page
        submit = work / f"{attempt}-submit.json"
        calls = work / f"{attempt}-submit-calls"
        recorded = any((work / f"{attempt}-{step}.json").exists() for step in ("task", "query", "result"))
        try:
            data = read_result(submit)
            if not recorded and router_rejected_by_rate_limit(data) and all(
                router_rejected_by_rate_limit(raw) or tls_handshake_not_sent(raw)
                for raw in (read_result(call / "stdout.json") for call in calls.glob("call-*"))
            ):
                if index == len(ROUTER_RETRY_DELAYS):
                    failure = {"status": "error", "code": "router_rate_limit_exhausted",
                               "upstream_code": ROUTER_RATE_LIMIT, "attempts": index + 1,
                               "result_file": str(submit)}
                    return attempt, 0, True, failure
                retry_at = submit.stat().st_mtime + ROUTER_RETRY_DELAYS[index]
                continue
            if not recorded and tls_handshake_not_sent(data):
                return attempt, retry_at, False, None
        except (StateError, FileNotFoundError):
            pass  # Let prepare_task recover the original request from its ledger and raw calls.
        return attempt, retry_at, recorded or submit.exists() or calls.exists(), None


def router_command(request):
    image, prompt = request
    return ["video", ROUTER, "--video-urls", image,
            "--prefer-models", "doubao-seed-2-1-pro-260915", "--prompt", prompt]


def rate_limit_backoff(retry_at):
    return {"status": "waiting", "code": "router_rate_limit_backoff", "retry_at": retry_at}


def run_adaptive_requests(work, requests, attempts, stop_at, *, wait_for_results):
    pending = {page: retry_at for page, (_, retry_at, recorded, _) in attempts.items() if not recorded}
    saved = [page for page in requests if page not in pending]
    results = {page: rate_limit_backoff(retry_at) for page, retry_at in pending.items() if retry_at}
    active = set()

    def step(page):
        attempt, _, _, failure = router_attempt(work, page)
        if failure:
            return failure
        receipt = prepare_task(work, attempt, ROUTER, router_command(requests[page]), 0, stop_at)
        if receipt["status"] == "error" and not receipt.get("task_id"):
            next_attempt, retry_at, _, failure = router_attempt(work, page)
            if failure:
                return failure
            if next_attempt != attempt:
                return rate_limit_backoff(retry_at)
        return receipt

    with ThreadPoolExecutor() as executor:
        def update(pages, *, admitting=False):
            limited = Event()

            def run(page):
                if admitting and limited.is_set():
                    return None
                receipt = step(page)
                if receipt.get("code") in ("router_rate_limit_backoff", "router_rate_limit_exhausted"):
                    limited.set()
                return receipt

            for page, receipt in zip(pages, executor.map(run, pages), strict=True):
                if receipt is None:
                    continue
                results[page] = receipt
                pending.pop(page, None)
                active.discard(page)
                if receipt["status"] == "waiting" and receipt.get("task_id"):
                    active.add(page)
                if receipt.get("code") == "router_rate_limit_backoff":
                    pending[page] = receipt["retry_at"]
            return limited.is_set()

        saved_limited = update(saved)
        capacity = len(active) if saved_limited or any(state[1] for state in attempts.values()) else None
        batch_size = ROUTER_CONCURRENCY
        next_poll = time.monotonic() + ROUTER_POLL_INTERVAL
        while time.monotonic() < stop_at and (pending or active):
            available = batch_size if capacity is None else (capacity or 1) - len(active)
            # Let rejected pages back off before admitting other new pages.
            retries = [page for page, retry_at in pending.items() if retry_at]
            candidates = retries or pending
            ready = [page for page in candidates if pending[page] <= time.time()]
            if available > 0 and ready:
                if update(ready[:available], admitting=True):
                    capacity = len(active)
                elif capacity == 0:
                    capacity = None  # A probe succeeded after throttling with no local tasks.
                    batch_size = ROUTER_CONCURRENCY
                elif capacity is None:
                    batch_size *= 2
                continue
            if not wait_for_results:
                break
            if active and time.monotonic() >= next_poll:
                update(sorted(active))
                next_poll = time.monotonic() + ROUTER_POLL_INTERVAL
                continue
            delay = stop_at - time.monotonic()
            if active:
                delay = min(delay, next_poll - time.monotonic())
            if available > 0 and candidates:
                delay = min(delay, min(pending[page] for page in candidates) - time.time())
            if delay > 0:
                time.sleep(delay)

    return {name: results.get(name, {"status": "waiting", "code": "router_queued"}) for name in requests}


def run_requests(work, requests, deadline=None, max_workers=None, *, adaptive=False):
    if not requests:
        return {}
    stop_at = deadline if deadline is not None else time.monotonic() + 65
    attempts = {page: router_attempt(work, page) for page in requests}
    if adaptive:
        return run_adaptive_requests(work, requests, attempts, stop_at, wait_for_results=deadline is not None)
    workers = max_workers or ROUTER_CONCURRENCY

    def query(page):
        command = router_command(requests[page])
        attempt, retry_at, _, failure = attempts[page]
        while True:
            if failure:
                return failure
            delay = retry_at - time.time()
            if delay > 0:
                if deadline is None or delay >= stop_at - time.monotonic():
                    return rate_limit_backoff(retry_at)
                time.sleep(delay)
            receipt = prepare_task(work, attempt, ROUTER, command, 20, stop_at)
            if receipt["status"] == "error":
                next_attempt, retry_at, _, failure = router_attempt(work, page)
                if failure or next_attempt != attempt:
                    attempt = next_attempt
                    continue
            remaining = stop_at - time.monotonic()
            if deadline is None or receipt["status"] != "waiting" or remaining <= 0:
                return receipt
            time.sleep(min(ROUTER_POLL_INTERVAL, remaining))

    # Drain previously accepted pages before admitting new ones, including on a resumed poll window.
    saved = [name for name, (_, _, recorded, _) in attempts.items() if recorded]
    results = {}
    if saved:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            results.update(zip(saved, executor.map(query, saved)))
    available = workers - sum(r["status"] == "waiting" and bool(r.get("task_id")) for r in results.values())
    if available > 0 and time.monotonic() < stop_at:
        new = [name for name in requests if name not in results]
        # A single poll can return while the remote task is still running.
        if deadline is None:
            new = new[:available]
        with ThreadPoolExecutor(max_workers=available) as executor:
            results.update(zip(new, executor.map(query, new)))
    return {name: results.get(name, {"status": "waiting", "code": "router_queued"}) for name in requests}


def review_moving_tracks(work, media, candidates, deadline):
    proposals = propose_tracks(candidates)
    if not proposals:
        return {}, []
    requests, groups = {}, {}
    duration = number(media["video"].get("duration", media["duration"]))
    last_sample = last_preview_sample(media["video"], duration)
    for index, group in enumerate(proposals, 1):
        name = f"{MOVING}-{index:03}"
        directory = work / "moving-watermark-previews" / f"{index:03}"
        directory.mkdir(parents=True, exist_ok=True)
        image, times_path = directory / "preview.png", directory / "preview-times.json"
        if not image.is_file() or not times_path.is_file():
            anchors = sorted({candidate_time(row, duration) for row in group["candidates"]
                              if row[1].strip() == group["text"]})
            samples = anchors if len(anchors) <= 8 else [anchors[i * (len(anchors) - 1) // 7]
                                                         for i in range(8)]
            preview(media, [], [sample for sample in samples if sample < last_sample], directory)
        times = json.loads(times_path.read_text(encoding="utf-8"))
        prompt = (
            "只核对这一组疑似移动文字水印。按图格和 OCR 表，判断同款文字是否跨镜头或底图"
            "延续同一条独立的移动轨迹。根据它与立绘、名条和背景的相对位置判断来源。"
            "字幕、固定在底图上的署名、仅发生镜头移动的原生文字和证据不足的候选均跳过。\n"
            "只返回 JSON 数组。确认一条连续移动水印时返回一项，字段为 text、ocr_ids、reason。"
            "text 原样使用下方水印文字；ocr_ids 只用候选表已有 ID，列出本轨迹上的完整识别和相关残缺或误识。"
            "拼图只取代表帧，可用 OCR 时段和框核对同一轨迹中的其余候选。"
            "至少包含两个不同时刻完整识别为 text 的候选。reason 写出跨画面连续移动的可见依据。"
            "无法确认时返回 []。\n"
            f"原片 {media['video']['width']}×{media['video']['height']}，bbox 为原片像素。\n"
            f"图格按从左至右、从上至下排列，原片时刻：{json.dumps(times, ensure_ascii=False)}\n"
            f"水印文字：{group['text']}\n"
            "候选 [id, 文字, 起点秒, 终点秒, bbox]：\n"
            + "\n".join(json.dumps(row, ensure_ascii=False) for row in group["candidates"])
        )
        requests[name] = (str(image), prompt)
        groups[name] = group
    results = run_requests(work, requests, deadline)
    if any(result["status"] != "completed" for result in results.values()):
        return results, None
    tracks = []
    for name, group in groups.items():
        path = Path(results[name]["result_file"])
        try:
            found = []
            for content in read_result(path)["contents"]:
                content = content.strip()
                if content.startswith("```") and content.endswith("```"):
                    content = "\n".join(content.splitlines()[1:-1])
                returned = json.loads(content)
                if not isinstance(returned, list):
                    raise ValueError("moving watermark array expected")
                found.extend(returned)
            for track in validate_tracks(found, group["candidates"]):
                if track["text"] != group["text"]:
                    raise ValueError("unexpected watermark text")
                members = set(track["ocr_ids"])
                track["ocr_ids"] = [r[0] for r in group["candidates"] if r[0] in members]
            tracks.extend(found)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{name} 的移动水印回执不完整或格式无效，请查看 {path}") from error
    return results, validate_tracks(tracks, candidates)


def decide(work, deadline=None):
    state_path = work / "erasure-router.json"
    map_path = work / "erasure-preview-map.json"
    candidates = read_result(work / "ocr-routing.json").get("router_candidates")
    if not isinstance(candidates, list):
        raise ValueError("先生成含 router_candidates 的 ocr-routing.json")
    state = read_result(state_path)
    tracks_path = work / "moving-watermarks.json"
    tracks = load_tracks(work, candidates)
    generated = state.get("automatic_tracks")
    if generated is not None:
        if tracks_path.exists() and tracks != generated:
            raise ValueError("移动水印文件与 Router 回执不一致，请使用新工作目录")
        tracks = generated
        if not tracks_path.exists():
            save_json(tracks_path, tracks)
    saved_input = state.get("input")
    auto_review = saved_input.get("moving_watermark_review") if isinstance(saved_input, dict) else (
        "cross-frame" if not state_path.exists() and not tracks else None)
    media = read_result(work / "media" / "media.json")
    binding = {key: media[key] for key in ("source", "duration", "video")}
    binding["router_candidates"] = candidates
    binding["ocr_review"] = "per-preview"
    binding["watermark_review"] = "shared-previews"
    if auto_review:
        binding["moving_watermark_review"] = auto_review
    elif tracks:
        binding["moving_watermarks"] = tracks
    if state_path.exists():
        if state.get("input") != binding:
            raise ValueError("预览、OCR 候选或分流方式已变更，请使用新工作目录")
    else:
        if any(any(work.glob(f"{name}*-{stage}.json"))
               for name in (WATERMARK, TEXT, RECHECK, MOVING) for stage in ("submit", "query", "result")):
            raise ValueError("工作目录已有 Router 任务，请按已保存的任务 ID 查询")
        images, mapping = render_pages(media, candidates, work / "erasure-decision-previews")
        state = {"input": binding, "previews": images, "mapping": mapping}
        save_json(state_path, state)

    images = state["previews"]
    if (not images or len(images) != len(state["mapping"])
            or any(not Path(image).is_file() for image in images)):
        raise ValueError("找不到对应的擦除判断预览，请检查工作目录")
    save_json(map_path, state["mapping"])
    moving_steps = state.get("moving_watermark_steps", {})
    if auto_review and generated is None:
        if tracks:
            raise ValueError("移动水印确认已变更，请使用新工作目录")
        moving_steps, tracks = review_moving_tracks(work, media, candidates, deadline)
        if tracks is None:
            status = "error" if any(step["status"] == "error" for step in moving_steps.values()) else "waiting"
            return {"status": status, "steps": moving_steps, "previews": images, "preview_map": str(map_path)}
        state.update(automatic_tracks=tracks, moving_watermark_steps=moving_steps)
        save_json(state_path, state)
        save_json(tracks_path, tracks)
    confirmed = {identity: {"id": identity, "decision": "erase", "reason": track["reason"]}
                 for track in tracks for identity in track["ocr_ids"]}
    ordinary = [candidate for candidate in candidates if candidate[0] not in confirmed]
    grouped = candidate_pages(media, ordinary, state["mapping"])
    text_prompt = (REFERENCES / "erasure-decision-prompt.txt").read_text(encoding="utf-8").strip()
    video = media["video"]
    watermark_prompt = (REFERENCES / "watermark-decision-prompt.txt").read_text(encoding="utf-8").strip()
    mapping = json.dumps(state["mapping"], ensure_ascii=False, separators=(",", ":"))
    times = f"图格原片时刻（秒，按图片、行、列顺序）：\n{mapping}"
    requests = {WATERMARK: (",".join(images), f"{watermark_prompt}\n\n{times}")}
    expected = {}
    for index, (image, page_candidates) in enumerate(zip(images, grouped)):
        if not page_candidates:
            continue
        rows = "\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                         for row in page_candidates)
        page_mapping = json.dumps(state["mapping"][index], ensure_ascii=False, separators=(",", ":"))
        prompt = (f"{text_prompt}\n\n原片：{video['width']}×{video['height']}。"
                  f"bbox 为原片像素 [left, top, right, bottom]。\n"
                  f"本图各格原片时刻（秒，按行、列顺序）：\n{page_mapping}\n\n"
                  f"OCR 候选（每行 [id, 文字, start 秒, end 秒, bbox]）：\n{rows}")
        name = f"{TEXT}-{index + 1:03}"
        requests[name] = (image, prompt)
        expected[name] = [candidate[0] for candidate in page_candidates]

    results = {**moving_steps, **run_requests(work, requests, deadline)}
    receipt = {"steps": results, "previews": images, "preview_map": str(map_path)}
    decisions = dict(confirmed)
    if all(results[name]["status"] == "completed" for name in expected):
        decisions.update(read_decisions(results, expected))
        uncertain = {row[0]: row for row in ordinary if decisions[row[0]]["decision"] == "uncertain"}
        if uncertain:
            if "recheck_boxes" not in state:
                frames = render_recheck(media, uncertain.values(), work / "erasure-recheck-box-previews")
                state["recheck_boxes"] = frames
                save_json(state_path, state)
            recheck = state["recheck_boxes"]
            if [frame["id"] for frame in recheck] != list(uncertain):
                raise ValueError("待补查候选已变更，请使用新工作目录")
            requests, expected = {}, {}
            receipt["recheck_previews"] = []
            for index, frame in enumerate(recheck, 1):
                image = frame["image"]
                if not Path(image).is_file():
                    raise ValueError(f"带框补查图不存在：{image}")
                receipt["recheck_previews"].append(image)
                identity = frame["id"]
                prompt = (
                    f"{text_prompt}\n\n"
                    f"这是首轮不能确认的候选。图为原片 {frame['time']} 秒的一帧。"
                    "红框只用于定位，不属于原片，不是后期来源的证据。"
                    "按上述同一套来源判据，结合完整画面和同一行文字判断红框候选。"
                    f"原片：{video['width']}×{video['height']}；bbox 为原片像素。\n"
                    "OCR 候选（[id, 文字, start 秒, end 秒, bbox]）：\n"
                    f"{json.dumps(uncertain[identity], ensure_ascii=False)}\n"
                    "只返回该候选的一项 JSON 数组；reason 写明实际可见内容、时刻和来源依据。"
                )
                name = f"{RECHECK}-{index:03}"
                requests[name] = (image, prompt)
                expected[name] = [identity]
            followup = run_requests(work, requests, deadline)
            results.update(followup)
            if all(step["status"] == "completed" for step in followup.values()):
                decisions.update(read_decisions(followup, expected))
    statuses = {result["status"] for result in results.values()}
    status = "error" if "error" in statuses else "waiting" if "waiting" in statuses else "completed"
    receipt["status"] = status
    if status == "completed":
        path = work / "erasure-decisions.json"
        final_decisions = [decisions[candidate[0]] for candidate in candidates]
        if state.get("decisions") != final_decisions:
            state["decisions"] = final_decisions
            save_json(state_path, state)
        save_json(path, final_decisions)
        receipt["decisions_file"] = str(path)
    return receipt


def decide_in_workspace(work, deadline=None):
    try:
        with (work / ".erasure-router.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX if deadline is not None else fcntl.LOCK_EX | fcntl.LOCK_NB)
            return decide(work, deadline)
    except BlockingIOError:
        return {"status": "waiting", "next_action": "等待当前 Router 调用返回后沿原参数续查。"}
    except (OSError, KeyError, TypeError, ValueError) as error:
        return {"status": "error", "code": "erasure_router_failed", "message": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    work = parser.parse_args().work_dir.resolve()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    receipt = decide_in_workspace(work)
    print(json.dumps(receipt, ensure_ascii=False))
    return int(receipt["status"] == "error")


if __name__ == "__main__":
    raise SystemExit(main())
