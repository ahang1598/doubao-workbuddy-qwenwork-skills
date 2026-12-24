// 用火山方舟的 Seedream 按 images.json 批量生图，图片立刻落盘（接口返回的链接 24 小时后失效），并登记进 assets.json。
// 【未验证】写这个脚本时没有可用的密钥，接口字段按火山方舟图片生成 API（兼容 OpenAI images 接口）的公开文档写；第一次用先跑 --only 一张试试。
// 需要环境变量：ARK_API_KEY（用户自己的密钥，不要写进任何文件）、ARK_IMAGE_MODEL（控制台里的模型 ID 或推理接入点 ID）
//              ARK_BASE_URL（可选，默认 https://ark.cn-beijing.volces.com/api/v3）
// 用法：node seedream.mjs <片子目录> [--only s01,s02] [--n 2] [--dry]
//   --dry 只打印每个镜头最终发出去的提示词和参数，不调用接口、不花钱
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { safeFetch, sniffImage, IMAGE_MAX_BYTES } from '../safe.mjs';

// 接口地址是用户自己配的（只许 https、公网地址）；返回的图片链接只从方舟的存储域名下载
const IMG_HOSTS = ['.volces.com', '.volccdn.com', '.byteimg.com', '.bytepluses.com', '.byteplus.com'];

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const only = flag('--only'), nArg = flag('--n'), dry = argv.includes('--dry');
const [dirArg] = argv.filter(a => a !== '--dry');
if (!dirArg) { console.error('用法：node seedream.mjs <片子目录> [--only s01,s02] [--n 2] [--dry]'); process.exit(2); }
const dir = path.resolve(dirArg);
const plan = JSON.parse(readFileSync(path.join(dir, 'images.json'), 'utf8'));
const assetsPath = path.join(dir, 'assets.json');
const assets = existsSync(assetsPath) ? JSON.parse(readFileSync(assetsPath, 'utf8')) : { assets: [] };
// 图里不放任何字：片名、字幕、人名、引文都由代码排版
const NO_TEXT = '画面中不出现任何文字、字母、数字、招牌字、印章字、书页字、水印';
const key = process.env.ARK_API_KEY, model = process.env.ARK_IMAGE_MODEL, base = process.env.ARK_BASE_URL || 'https://ark.cn-beijing.volces.com/api/v3';
if (!dry && (!key || !model)) { console.error('缺环境变量：ARK_API_KEY 和 ARK_IMAGE_MODEL 都要设。没有密钥时改走手动流程：按 images.json 在即梦里生成，再用 ingest.mjs 登记'); process.exit(2); }

const dataUrl = file => {
  const ext = path.extname(file).slice(1).toLowerCase().replace('jpg', 'jpeg');
  return `data:image/${ext};base64,${readFileSync(path.join(dir, file)).toString('base64')}`;
};
// 参考图：plan.mjs 写的是图片 id（如定妆图 look），换成登记过的文件；老写法里是 plan.refs 的名字或文件路径
const refFile = r => assets.assets.find(a => a.id === r)?.file || plan.refs?.[r] || r;
const shots = plan.shots.filter(s => !only || only.split(',').includes(s.id));
mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
for (const shot of shots) {
  const prompt = [shot.prompt, plan.style, shot.prompt.includes('不出现任何文字') ? '' : NO_TEXT].filter(Boolean).join('。');
  const refs = (shot.refs || []).map(refFile);
  if (!dry && refs.some(f => !existsSync(path.join(dir, f)))) { console.error(`${shot.id} 要的参考图还没有（${refs.join('、')}）：先生成定妆图 --only look`); process.exit(1); }
  const n = Number(nArg || shot.n || 1);
  const body = { model, prompt, size: shot.size || plan.size || '2560x1440', response_format: 'b64_json', watermark: false,
    sequential_image_generation: 'disabled', ...(refs.length ? { image: refs.length === 1 ? dataUrl(refs[0]) : refs.map(dataUrl) } : {}) };
  if (dry) { console.log(`${shot.id} ×${n}\n  提示词：${prompt}\n  参考图：${refs.join('、') || '无'}\n  尺寸：${body.size}`); continue; }
  for (let k = 1; k <= n; k++) {
    const id = n === 1 ? shot.id : `${shot.id}_${k}`;   // 只要一张时 id 就是剧本里写的那个
    if (assets.assets.some(a => a.id === id)) { console.log(`${id} 已存在，跳过`); continue; }
    let res;
    try { res = await safeFetch(`${base}/images/generations`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${key}` }, body: JSON.stringify(body), maxBytes: 80 * 2 ** 20, timeout: 180000 }); }
    catch (e) { console.error(`${id} 失败：${e.message}`); process.exit(1); }
    const text = res.body.toString('utf8');
    if (!res.ok) { console.error(`${id} 失败（HTTP ${res.status}）：${text.slice(0, 500)}`); process.exit(1); }
    const j = JSON.parse(text), item = j.data?.[0];
    let buf;
    try {
      if (item?.b64_json) buf = Buffer.from(item.b64_json, 'base64');
      else if (item?.url) buf = (await safeFetch(item.url, { allow: IMG_HOSTS, expect: 'image', maxBytes: IMAGE_MAX_BYTES, timeout: 120000 })).body;   // 链接 24 小时失效，马上下载
      else { console.error(`${id} 返回里没有图片：${text.slice(0, 500)}`); process.exit(1); }
    } catch (e) { console.error(`${id} 图片下载失败：${e.message}`); process.exit(1); }
    const kind = sniffImage(buf);
    if (!kind || buf.length > IMAGE_MAX_BYTES) { console.error(`${id} 返回的不是 30 MB 以内的 png/jpg/webp 图片，没有保存`); process.exit(1); }
    const file = `assets/img/${id}.${kind}`;
    writeFileSync(path.join(dir, file), buf);
    assets.assets.push({ id, file, kind: 'ai', ai: true, evidence: false, ...(shot.person ? { imagined: true } : {}), source: `火山方舟 ${j.model || model}`, license: 'AI 生成（发布时需标识并声明）',
      shot: shot.id, use: shot.use || '', prompt, refs, size: item.size || body.size, created: new Date().toISOString(),
      sha256: createHash('sha256').update(buf).digest('hex') });
    writeFileSync(assetsPath, JSON.stringify(assets, null, 1));   // 每张都立即写回，中断也不丢记录
    console.log(`${id} → ${file}`);
  }
}
if (!dry) console.log('下一步：node ocr.mjs assets/img 检查图里有没有字；挑好的图在 story.json 里引用（image 幕或 card 的 image 写图片 id），不用的从 assets.json 删掉');
