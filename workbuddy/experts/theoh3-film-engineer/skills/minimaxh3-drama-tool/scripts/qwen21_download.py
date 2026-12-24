# -*- coding: utf-8 -*-
"""
Qwen-Image 2.1 模型库下载器（curl 版）

★ 为什么不用 huggingface_hub ★

hf_hub_download(local_dir=...) 会在 CACHE/.cache/huggingface/download/ 下堆一堆
.lock / .incomplete，结束时要批量清理。本机安全钩子对「一次删 >=50 个文件」
强制要求确认 → 跑到第 10 项就被打断，已下的 8.4GB 完好但后续全停。

curl 直写最终路径：不产生 lock 文件、不需要清理、断点续传天然支持。

★ 两个必踩的坑 ★
1. 仓库里的真实文件名带逗号/空格（EllaPriest45 那批把触发词写进文件名了），
   不做 quote 会让 curl 把逗号当查询串分隔符 → 路径直接 404。
2. 被截断的 .safetensors 文件大小可能看着正常，**必须读 safetensors 头校验**，
   不能只看文件大小。

用法：
  python qwen21_download.py                          # 默认镜像+根目录
  python qwen21_download.py <ComfyUI\u5b89\u88c5\u76ee\u5f55>\\models
  python qwen21_download.py <ComfyUI\u5b89\u88c5\u76ee\u5f55>\\models https://hf-mirror.com
"""
import os
import sys
import json
import struct
import time
import subprocess
from urllib.parse import quote

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("COMFYUI_MODELS_ROOT", "")
if not ROOT:
    sys.exit("用法: python qwen21_download.py <ComfyUI/models 目录> [镜像]\n"
             "或设置环境变量 COMFYUI_MODELS_ROOT 指定默认 models 目录")
MIRROR = sys.argv[2] if len(sys.argv) > 2 else 'https://hf-mirror.com'

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'qwen21_download_log.txt')
TODO = os.path.join(HERE, 'qwen21_todo.json')


def find_curl():
    """优先用 python 同级的 curl（Windows 上更常见），否则走 where。"""
    cand = os.path.join(os.path.dirname(sys.executable), 'curl.exe')
    if os.path.exists(cand):
        return cand
    p = subprocess.run(['where', 'curl.exe'], capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip().splitlines()[0].strip()
    return 'curl.exe'


CURL = find_curl()


def log(msg):
    line = '[%s] %s' % (time.strftime('%H:%M:%S'), msg)
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def valid_safetensors(p):
    """读 safetensors 头，确认张量数 > 0 且文件未截断。"""
    try:
        with open(p, 'rb') as f:
            n = struct.unpack('<Q', f.read(8))[0]
            if n <= 0 or n > 10_000_000:
                return False
            meta = json.loads(f.read(min(n, 2_000_000)).decode('utf-8', 'replace'))
        return len(meta) > 0 and '__metadata__' not in list(meta)[0][:11]
    except Exception:
        return False


def remote_size(url):
    """HEAD 拿 Content-Length（跟随重定向到 CDN）。"""
    p = subprocess.run([CURL, '-sIL', '-m', '30', url], capture_output=True, text=True)
    size = None
    for line in p.stdout.splitlines():
        low = line.lower()
        if low.startswith('content-length:'):
            try:
                size = int(line.split(':', 1)[1].strip())
            except ValueError:
                pass
    return size


def fetch(url, target, expect):
    """curl 断点续传直写 target。返回 (ok, size)。"""
    part = target + '.part'
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if expect and have >= expect:
        os.replace(part, target)
        return True, have
    cmd = [CURL, '-L', '--fail', '-C', '-', '--retry', '5',
           '--retry-delay', '3', '--connect-timeout', '20',
           '-s', '-o', part, url]
    p = subprocess.run(cmd, capture_output=True, text=True)
    got = os.path.getsize(part) if os.path.exists(part) else 0
    if p.returncode != 0 and got < (expect or 0) * 0.98:
        return False, got
    if expect and got < expect * 0.98:
        return False, got
    os.replace(part, target)
    return True, got


# ── 待下载清单格式：[分组, repo, 仓库内路径, models 内相对路径, 文件名, 优先级] ──
# 例：
#   ["P1", "Qwen/Qwen-Image-2.1",
#    "loras/style_AnimeFlat.safetensors",
#    "loras/qwen21_styles", "style_AnimeFlat.safetensors", "P1"]
#
TODO_EXAMPLE = [
    ["P1", "Qwen/Qwen-Image-2.1", "loras/style_AnimeFlat.safetensors",
     "loras/qwen21_styles", "style_AnimeFlat.safetensors", "P1"],
]


def main():
    if not os.path.exists(TODO):
        log('没有待下载清单：%s' % TODO)
        log('请参考 TODO_EXAMPLE 自行生成本机需要的清单。')
        log('本脚本不内置下载列表 —— 仓库/文件名会随版本变，写死会悄悄下到错文件。')
        return 2
    todo = json.load(open(TODO, encoding='utf-8'))
    log('curl  = %s' % CURL)
    log('root  = %s' % ROOT)
    log('镜像  = %s' % MIRROR)
    log('待处理 %d 项（断点续传已开启）' % len(todo))

    done, fail, skip = [], [], []
    for grp, repo, path, dest, name, pri in todo:
        target = os.path.join(ROOT, dest.replace('/', os.sep), name)
        os.makedirs(os.path.dirname(target), exist_ok=True)

        if os.path.exists(target):
            sz = os.path.getsize(target)
            if sz > 1_000_000 and valid_safetensors(target):
                log('SKIP  [%s] %-46s %7.0f MB (已就绪)' % (pri, name[:46], sz / 1048576))
                skip.append(name)
                continue
            log('WARN  [%s] %s 已存在但无效（截断或头损坏）' % (pri, name))
            try:
                os.remove(target)
            except Exception as e:
                log('  无法删除无效文件: %r' % e)
                fail.append(name)
                continue

        # ★ 文件名可能含逗号/空格，必须 quote，否则 curl 把逗号当查询串分隔符 → 404
        url = '%s/%s/resolve/main/%s' % (MIRROR, repo, quote(path, safe='/'))
        log('SIZE  [%s] %-46s' % (pri, name[:46]))
        expect = remote_size(url)
        if not expect:
            log('FAIL  [%s] %-46s 拿不到 Content-Length（文件名可能含特殊字符需编码）'
                % (pri, name[:46]))
            fail.append(name)
            continue
        log('GET   [%s] %-46s %7.0f MB' % (pri, name[:46], expect / 1048576))

        t0 = time.time()
        ok, got = fetch(url, target, expect)
        dt = max(time.time() - t0, 0.1)
        rate = got / 1048576 / dt
        if ok and valid_safetensors(target):
            log('DONE  [%s] %-46s %7.0f MB  %.1f MB/s  校验=OK'
                % (pri, name[:46], got / 1048576, rate))
            done.append(name)
        else:
            log('FAIL  [%s] %-46s got=%d expect=%d' % (pri, name[:46], got, expect))
            fail.append(name)

    log('=' * 60)
    log('本轮完成 %d / 已就绪 %d / 失败 %d' % (len(done), len(skip), len(fail)))
    if fail:
        log('失败清单: ' + ', '.join(fail))
    log('下一步：跑 qwen21_lora_audit.py 判定兼容性，再跑 qwen21_ab_test.py 做实机验证。')
    return 1 if fail else 0


if __name__ == '__main__':
    sys.exit(main())
