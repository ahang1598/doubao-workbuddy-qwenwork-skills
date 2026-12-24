// 生图清单：剧本里写了 "pic"（这张图画什么）的整屏图、插图卡、头像，自动拼成完整的生图提示词——和地图一个调子的画风（跟着主题）、
// 写实克制、朝代的服饰和建筑、主角长相（person.look）、构图、“不出现任何文字”——写进 images.json，并打印能直接交给生图工具的请求。
// 用法：node plan.mjs <片子目录> [--json]
//   剧本里：整屏图   { "type": "image", "image": "sanxia", "pic": "三峡两岸峭壁入云，一叶轻舟顺流而下" }
//          插图卡   "card": { "type": "scene", "image": "zhuxi", "pic": "李白与孔巢父等人在竹林溪边饮酒赋诗", "cap": "竹溪六逸" }
//          头像     "avatars": [{ "at": "luoyang", "name": "杜甫", "image": "dufu", "pic": "三十出头的杜甫，清瘦，眉头微皱" }]
//          片头钩子、片名用图也一样写 "image" + "pic"；image 是这张图的 id（英文、数字、下划线），生成后就用这个 id 登记
//   画了真实人物的（pic 里写了主角或头像里那些人的名字、头像本身）记成“AI 想象”。主角出现两次以上时先出一张定妆像
//   （主角有头像就用他的头像，没有就另出一张 look），其余有主角的图拿它当参考图生成，长相才前后一致。
//   assets.json 里已经有的 id 不再列（重跑只列还没生成的）。--json 只打印 images.json 的内容。
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const argv = process.argv.slice(2), asJson = argv.includes('--json');
const [dirArg] = argv.filter(a => !a.startsWith('--'));
if (!dirArg) { console.error('用法：node plan.mjs <片子目录> [--json]'); process.exit(2); }
const dir = path.resolve(dirArg);
const story = JSON.parse(readFileSync(path.join(dir, 'story.json'), 'utf8'));
const assets = existsSync(path.join(dir, 'assets.json')) ? JSON.parse(readFileSync(path.join(dir, 'assets.json'), 'utf8')).assets || [] : [];
const have = new Set(assets.map(a => a.id));

const NO_TEXT = '画面中不出现任何文字、字母、数字、招牌字、印章字、书页上的字、水印和边框';
const STYLE = {   // 和地图一个调子：配色照各主题的地图底色
  ink: '和地图一个调子的宣纸水墨淡彩画：米黄宣纸底，淡墨勾线与晕染，低饱和的赭石、花青、石青，只在衣带、印章这类小处点一点朱红，留白多',
  paper: '和地图一个调子的米色纸本工笔淡彩：米色古纸底，细线工笔，低饱和的赭石与灰绿，柔和的暖光',
  gold: '和地图一个调子的暗金工笔重彩：深墨蓝近黑的底，金色勾线，暗金与赭红，侧光，整体偏暗',
};
const RESTRAINT = '写实、克制，画的就是史书里写到的那一刻；不要奇幻特效、发光粒子、夸张的大片构图和现代物件';
// 第一视角（剧本写 "pov": true，或 pic 写成“从……望 / 看……”）：镜头就是当事人的眼睛，看不到他自己的脸，所以不套主角长相、不拿定妆像当参考
const POV = '第一视角：镜头就是当事人的眼睛，从他所在的位置平视看出去，前景只露出他所在地方的一角（船头、城垛、山石、马首），画面里看不到他自己的脸；远处是他望见的那一幕';
const isPov = o => !!o && (o.pov === true || /^从[^，。]{1,24}(望|看|眺|远眺|回望)/.test(o.pic || ''));
// 朝代的服饰和建筑：AI 最容易画错的地方（唐朝人戴明朝乌纱帽、汉朝出现宋式屋檐）
function eraHint(year) {
  if (typeof year !== 'number') return '';
  if (year < -221) return '先秦的服饰与器物：上衣下裳或深衣，青铜器，夯土城墙，不画后世的瓦房和桌椅';
  if (year < 220) return '秦汉的服饰与建筑：深衣、袍服、冠，夯土高台、阙楼，人席地而坐';
  if (year < 581) return '魏晋南北朝的服饰与建筑：宽袍大袖、褒衣博带、小冠或幅巾，人多席地或坐榻';
  if (year < 907) return '唐代的服饰与建筑：男子戴幞头、穿圆领袍、系革带，女子高腰襦裙、披帛；建筑斗拱硕大、屋顶平缓、朱柱白墙';
  if (year < 1279) return '宋代的服饰与建筑：男子戴直脚或软脚幞头、穿圆领襕衫，建筑屋顶曲线柔和、木构精巧，青瓦粉墙';
  if (year < 1368) return '元代的服饰与建筑：质孙服、笠帽、辫发，宫殿多用帐殿与砖木结构';
  if (year < 1644) return '明代的服饰与建筑：男子戴网巾或乌纱帽、穿圆领袍或道袍，红墙黄瓦或青砖灰瓦';
  if (year < 1912) return '清代的服饰与建筑：长袍马褂、顶戴或瓜皮帽、男子留辫，青砖灰瓦';
  return '';
}
const USE = {
  full: { w: 2560, h: 1440, comp: '16:9 横幅，主体偏左或偏右，画面下方五分之一是安静的地面或水面（要压字幕），不放要紧的东西' },
  card: { w: 1920, h: 1080, comp: '16:9 横幅，主体集中在画面中部，景别是中景，一眼看得清在做什么' },
  avatar: { w: 1024, h: 1024, comp: '人物头像：头和肩，面向画面略侧，眼神自然，五官清楚，头部在画面正中（要裁成圆形），背景是素净的纸色' },
};
const theme = story.theme || 'ink', person = story.person || {}, look = person.look || '';
const avatarNames = (story.scenes || []).flatMap(s => (s.avatars || []).map(v => v.name)).filter(Boolean);
const people = [...new Set([person.name, ...avatarNames].filter(Boolean))];   // 片中的真实人物：画了他们的图标“AI 想象”
const shots = [];
let year = null;
for (const [i, s] of (story.scenes || []).entries()) {
  if (s.year === false) year = null;
  else if (typeof s.year === 'number') year = s.year;
  else if (s.year && typeof s.year.year === 'number') year = s.year.year;
  const add = (id, pic, use, who = null, pov = false) => {
    if (!id || !pic || have.has(id) || shots.some(x => x.id === id)) return;
    if (!/^[A-Za-z][\w-]*$/.test(id)) { console.error(`第 ${i + 1} 幕的图片 id「${id}」只能用英文字母开头的字母、数字、下划线`); process.exit(2); }
    const main = !pov && !!person.name && (who ? who === person.name : pic.includes(person.name));
    shots.push({ id, scene: i + 1, pic: who && !pic.includes(who) ? `${who}：${pic}` : pic, use, year, main, pov, real: !!who || people.some(n => pic.includes(n)) });
  };
  if (s.pic) add(s.image, s.pic, s.type === 'map' ? 'card' : 'full', null, isPov(s));
  if (s.card && s.card.pic) add(s.card.image, s.card.pic, 'card', null, isPov(s.card));
  for (const v of s.avatars || []) add(v.image, v.pic, 'avatar', v.name || '');
}
const mains = shots.filter(x => x.main);
if (mains.length >= 2 && !look) console.log(`提醒：主角出现在 ${mains.length} 张图里，story.json 的 person 里写一句 look（脸型、身形、胡须、常穿的衣着；有古画画像就照画像写），每张都带上，长相才一致`);
if (/\d+\s*岁|少年|青年|中年|老年|晚年|年轻|年迈/.test(look)) console.log('提醒：person.look 里别写年纪（每张有主角的图都会带上它），年纪写在各张的 pic 里，如“少年李白在窗下读书”');
// 定妆像：主角有头像就用他的头像；没有又出现两次以上，另出一张 look
const mainAvatar = mains.find(x => x.use === 'avatar');
const anchor = mainAvatar || (mains.length >= 2 && !have.has('look') ? { id: 'look', scene: 0, pic: `${person.name}的定妆像`, use: 'avatar', year: mains[0].year, main: true, real: true } : null);
const prompt = x => [STYLE[theme] || STYLE.ink, RESTRAINT, x.pic, x.pov ? POV : '', x.main && look ? `画中的${person.name}：${look}` : '', eraHint(x.year), USE[x.use].comp, NO_TEXT].filter(Boolean).join('。');
const all = [...(anchor && !mainAvatar ? [anchor] : []), ...shots];
const needsRef = x => anchor && x.main && x.id !== anchor.id;
const plan = { theme, note: '由 tools/image/plan.mjs 按剧本生成；改剧本里的 pic、person.look 后重跑', shots: all.map(x => ({
  id: x.id, scene: x.scene, use: x.use, person: x.real, size: `${USE[x.use].w}x${USE[x.use].h}`, prompt: prompt(x), ...(needsRef(x) ? { refs: [anchor.id] } : {}) })) };
writeFileSync(path.join(dir, 'images.json'), JSON.stringify(plan, null, 1));
if (asJson) { console.log(JSON.stringify(plan, null, 1)); process.exit(0); }
if (!all.length) { console.log(have.size ? '剧本里写了 pic 的图都已经登记过了' : '剧本里没有写 pic 的图：哪一刻需要让观众看见，就给那一幕的整屏图、插图卡或头像写 "pic": "画什么"'); process.exit(0); }

const req = x => ({ prompt: prompt(x), width: USE[x.use].w, height: USE[x.use].h });
const first = all.filter(x => !needsRef(x)), second = all.filter(needsRef);
const n = u => all.filter(x => x.use === u).length;
console.log(`生图清单 ${all.length} 张（整屏 ${n('full')}、插图卡 ${n('card')}、头像 ${n('avatar')}${anchor && !mainAvatar ? '，其中 1 张是定妆像 look' : ''}）→ ${path.join(dir, 'images.json')}`);
for (const x of all) console.log(`  ${x.id.padEnd(10)} ${x.scene ? `第 ${x.scene} 幕` : '定妆像'}${x.pov ? '（第一视角）' : ''}${x.real ? '（画了真人，标“AI 想象”）' : ''}：${x.pic}`);
console.log(`\n第 1 批：调用生图工具一次生成（豆包工作里是 image_gen，参数照抄；其他平台照提示词和宽高生成）：`);
console.log(JSON.stringify({ request_list: first.map(req) }));
if (second.length) {
  console.log(`\n第 2 批：等第 1 批的定妆像（${anchor.id}）出来，把它的链接填进 image_reference_url_list，调用改图工具（豆包工作里是 image_edit）：`);
  console.log(JSON.stringify({ request_list: second.map(x => ({ ...req(x), image_reference_url_list: [`<${anchor.id} 的链接>`] })) }));
}
console.log(`\n生成后一条命令下载并登记（链接照工具返回的填，一张一个 --url）：`);
const q = p => (/\s/.test(p) ? `"${p}"` : p);
console.log(`node ${q(path.join(path.dirname(fileURLToPath(import.meta.url)), 'ingest.mjs'))} ${q(dirArg)} ${all.map(x => `--url ${x.id}=<链接>`).join(' ')}`);
console.log('没有生图工具时：有火山方舟密钥就跑 seedream.mjs <目录>；都没有就把 images.json 里的提示词给用户去即梦生成，下载后 ingest.mjs --file 逐张登记');
