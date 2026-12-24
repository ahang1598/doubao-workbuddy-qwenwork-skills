# -*- coding: utf-8 -*-
"""
Qwen-Image 2.1 + LoRA 实机 A/B 验证

目的：证明 LoRA「在节点里能选到」之外，「真的能被加载并改变出图」，且不破坏基线。

做法：同一 seed / 同一步数 / 同一 prompt，只换 LoRA 槽。
      基线 = 无 LoRA；对照 = 挂一个风格 LoRA。
      断言 = 两个都成功出图，且图片字节不同（非同一张图 = LoRA 确实生效）。

★ 本文件最大的价值不是跑测试，而是**/prompt API 的正确形态**。
  下面 build() 里的引用格式踩了三轮才对，别改。

用法：
  python qwen21_ab_test.py
  python qwen21_ab_test.py http://127.0.0.1:8189
"""
import os
import sys
import json
import time
import uuid
import hashlib
import urllib.request

HOST = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8189'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qwen21_ab')
os.makedirs(OUT, exist_ok=True)

# ── 按本机实际文件名改 ★────────────────────────────────────────────
UNET = 'qwen_image_2.1_turbo_int8_convrot.safetensors'
TE = 'qwen3vl_8b_int8_convrot.safetensors'
VAE = 'qwen_image_2.1_vae_bf16.safetensors'

PROMPT = ('a young woman with short silver hair standing in a rain-soaked neon alley, '
          'holding a transparent umbrella, cinematic lighting, detailed face, 8k')
NEG = 'lowres, bad anatomy, blurry, watermark, text, extra fingers'
SEED = 20261017
# ★ turbo 模型，6 步够验证链路，不是最终出片配置。
#   挂了 turbo LoRA 又跑 30 步会过曝。
STEPS = 6
CFG = 4.0
W, H = 768, 768


def post(path, payload, timeout=600):
    req = urllib.request.Request(HOST + path,
                                 data=json.dumps(payload).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def get(path, timeout=60):
    return json.loads(urllib.request.urlopen(HOST + path, timeout=timeout).read())


def build(lora_name=None, strength=0.85):
    """搭一条 Qwen-Image 2.1 链路。lora_name 为 None 即基线。"""
    nodes = []
    nid = [0]

    # ★★★ ComfyUI 0.38 的 /prompt API（API-format）契约 ★★★
    #   - 顶层 prompt = { str(node_id): node } 字典（传 list → 500）
    #   - 节点里用 **class_type** 字段，不是 GUI 格式的 type
    #   - 节点里**不能**带 id，id 就是字典的 key（带了判 missing_node_type）
    #   三轮报错演进：
    #     ① list                    → 500 'list' has no attribute 'items'
    #     ② dict + type             → 400 missing_node_type
    #     ③ class_type + int 引用   → KeyError: prompt[o_id]
    def add(t, c):
        nid[0] += 1
        nodes.append({'class_type': t, 'inputs': dict(c)})
        return nid[0]

    unet = add('UNETLoader', {'unet_name': UNET, 'weight_dtype': 'default'})
    # ★ type 必须是 qwen_image，填 qwen3vl 或留空都会加载失败
    te = add('CLIPLoader', {'clip_name': TE, 'type': 'qwen_image', 'device': 'default'})
    vae = add('VAELoader', {'vae_name': VAE})

    pos = add('CLIPTextEncode', {'text': PROMPT, 'clip': [te, 0]})
    neg = add('CLIPTextEncode', {'text': NEG, 'clip': [te, 0]})

    model_src = unet
    if lora_name:
        # ★ LoraLoader 的 model/clip 都接，但 Qwen 只用 model 侧
        lr = add('LoraLoader', {'lora_name': lora_name, 'strength_model': strength,
                                'strength_clip': 1.0,
                                'model': [unet, 0], 'clip': [te, 0]})
        model_src = lr

    # ★ Qwen-Image 2.1 必须 ModelSamplingAuraFlow(shift=3.1)，
    #   **不是 ModelSamplingFlux** —— 用错会出图糊/结构崩。
    # ★ 顺序有讲究：latent 必须先于 KSampler 建好，
    #   否则 validate_prompt 报 KeyError: prompt[o_id]。
    samp = add('ModelSamplingAuraFlow', {'shift': 3.1, 'model': [model_src, 0]})
    # ★ 是 EmptySD3LatentImage，不是 EmptyLatentImage
    lat = add('EmptySD3LatentImage', {'width': W, 'height': H, 'batch_size': 1})
    ks = add('KSampler', {
        'seed': SEED, 'steps': STEPS, 'cfg': CFG,
        'sampler_name': 'euler', 'scheduler': 'simple', 'denoise': 1.0,
        'model': [samp, 0], 'positive': [pos, 0], 'negative': [neg, 0],
        'latent_image': [lat, 0],
    })
    dec = add('VAEDecode', {'samples': [ks, 0], 'vae': [vae, 0]})
    add('SaveImage', {'filename_prefix': 'qwen21_ab/' + lora_name_hint(lora_name),
                      'images': [dec, 0]})

    # ★★★ 连线的引用格式（踩了三轮才对，务必照抄）★★★
    #   execution.py:943   o_class_type = prompt[o_id]['class_type']
    #   JSON 序列化会把**顶层 key 统一变成 str**（{"1": ...}），
    #   而 o_id 直接取自 inputs 里的 [9, 0]。
    #   ⇒ 引用也必须写成 str，即 ["9", 0]；写 [9,0] 会 KeyError。
    #
    #   ⚠️⚠️ 这个 KeyError 会报在**下游节点**上！
    #   实测表现为「SaveImage 失败、details=9」，
    #   而真实错误在 node 9 自己身上，排查时极具误导性。
    #   → 看报错里的 details=<数字>，那才是真正出问题的节点 id。
    prompt = {}
    for i, n in enumerate(nodes):
        ins = {}
        for k, v in n['inputs'].items():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], int):
                ins[k] = [str(v[0]), v[1]]
            else:
                ins[k] = v
        prompt[str(i + 1)] = {'class_type': n['class_type'], 'inputs': ins}
    return {'prompt': prompt, 'extra_data': {}, 'client_id': str(uuid.uuid4())}


def lora_name_hint(n):
    if not n:
        return 'baseline'
    return (n.replace('qwen21_', '').replace('style_', '')
             .replace('.safetensors', '').replace('\\', '_'))


def run(label, lora_name=None, strength=0.85):
    payload = build(lora_name, strength)
    t0 = time.time()
    try:
        tid = post('/prompt', payload)
    except Exception as e:
        print('  [%s] 提交失败: %r' % (label, e))
        return None
    for _ in range(180):
        time.sleep(3)
        h = get('/history/%s' % tid['prompt_id'])
        if tid['prompt_id'] in h:
            r = h[tid['prompt_id']]
            st = r.get('status', {}).get('status_str')
            if st == 'error':
                print('  [%s] 生成失败' % label)
                for msg in r['status'].get('messages', []):
                    # ★ 报错在下游节点，真正的错看 details 里那个数字
                    print('     ', str(msg)[:260])
                return None
            if st == 'success':
                img = None
                for o in r.get('outputs', {}).values():
                    for f in o.get('images', []):
                        img = f
                        break
                    if img:
                        break
                if img:
                    p = '/view?filename=%s&subfolder=%s&type=output' % (
                        img['filename'], img.get('subfolder', ''))
                    data = urllib.request.urlopen(HOST + p, timeout=120).read()
                    fp = os.path.join(OUT, '%s.png' % label)
                    with open(fp, 'wb') as fh:
                        fh.write(data)
                    print('  [%s] OK  %.1fs  %d KB  sha=%s'
                          % (label, time.time() - t0, len(data) / 1024,
                             hashlib.md5(data).hexdigest()[:12]))
                    return {'path': fp, 'md5': hashlib.md5(data).hexdigest(),
                            'size': len(data), 'secs': round(time.time() - t0, 1)}
    print('  [%s] 超时' % label)
    return None


CASES = [
    ('baseline',         None,                                                     0.0),
    ('AnimeFlat',        r'qwen21_styles\style_AnimeFlat.safetensors',              0.85),
    ('CinematicPhoto',   r'qwen21_styles\style_CinematicPhotography.safetensors', 0.9),
    ('Inkling_ink',      r'qwen21_styles\style_Inkling_v2.safetensors',            0.8),
    ('Turbo8step_speed', r'qwen21_speed\qwen_image_2.1_turbo_8step.safetensors',  1.0),
]

if __name__ == '__main__':
    try:
        st = get('/system_stats')
    except Exception as e:
        print('连不上 ComfyUI（%s）：%r' % (HOST, e))
        sys.exit(2)
    print('ComfyUI %s   VRAM %.1f GB'
          % (st.get('system', {}).get('comfyui_version', '?'),
             st.get('devices', [{}])[0].get('vram_total', 0) / 2 ** 30))
    print()
    print('=== Qwen-Image 2.1 + LoRA 实机 A/B ===')
    res = {}
    for label, lora, strength in CASES:
        print('--- %s' % label)
        res[label] = run(label, lora, strength)

    print()
    ok = [k for k, v in res.items() if v]
    print('成功 %d / %d' % (len(ok), len(CASES)))
    md5s = {k: v['md5'] for k, v in res.items() if v}
    if 'baseline' in md5s:
        same = [k for k, m in md5s.items() if k != 'baseline' and m == md5s['baseline']]
        print('与基线同图（= LoRA 没生效）: %s' % (same or '无'))
    print()
    print('VERDICT:', 'PASS' if len(ok) == len(CASES) and len(set(md5s.values())) == len(ok) else 'CHECK')
    print()
    print('⚠️ md5 不同只证明「像素有变化」，不证明「变化是想要的」。')
    print('   产物在 %s —— 必须人眼过一遍再下结论。' % OUT)
