// 默认配图：剧本里写 pic，plan.mjs 拼好提示词（画风、朝代服饰、主角长相、构图、不出现文字）、打印整批生图请求；
// ingest.mjs --url 只从生图工具的图片域名、只走 https 下载；图还没生成时 check 说怎么生成；画了主角的图记成“AI 想象”；
// 连着二十几秒只有地图时提醒“画面单一”；整屏图后面直接接片尾，片尾的字不压在图上。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, plainFilm, readJSON, writeJSON, png } from './helpers.mjs';

const IMG = f => T(path.join('image', f));

test('生图清单：按剧本拼提示词，主角出现两次以上先出定妆图，已经登记的图不再列', () => {
  const dir = tmp('msf-plan-');
  try {
    writeJSON(path.join(dir, 'story.json'), { title: '李白', kind: 'journey', theme: 'ink',
      person: { name: '李白', token: '白', look: '清瘦，长须，白色圆领袍，黑色软脚幞头，腰间佩剑' },
      scenes: [
        { type: 'hook', image: 'sanxia', pic: '三峡两岸峭壁入云，一叶轻舟顺流而下', lines: ['他接到了赦书'] },
        { type: 'map', year: { year: 744, era: '天宝三载' }, go: ['a', 'b'], lines: ['竹溪饮酒'], card: { type: 'scene', image: 'zhuxi', pic: '李白与孔巢父等人在竹溪边饮酒赋诗' } },
        { type: 'map', go: ['b', 'c'], lines: ['洛阳遇杜甫'], card: { type: 'scene', image: 'dufu', pic: '洛阳城外，李白与杜甫并肩而行' },
          avatars: [{ at: 'c', name: '杜甫', image: 'dufu_av', pic: '三十出头，清瘦，眉头微皱' }] },
        { type: 'map', go: ['c', 'd'], lines: ['杜甫写诗怀念他'], card: { type: 'scene', image: 'shi', pic: '杜甫在草堂灯下写诗' } },
        { type: 'image', image: 'done', pic: '已经生成过的一张', lines: ['…'] },
      ] });
    writeJSON(path.join(dir, 'assets.json'), { assets: [{ id: 'done', file: 'assets/img/done.png', ai: true, evidence: false }] });
    const r = run([IMG('plan.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    const shots = readJSON(path.join(dir, 'images.json')).shots, by = id => shots.find(s => s.id === id);
    assert.deepEqual(shots.map(s => s.id), ['look', 'sanxia', 'zhuxi', 'dufu', 'dufu_av', 'shi'], '已登记的 done 不再列；定妆像排第一');
    const p = by('zhuxi').prompt;
    assert.match(p, /和地图一个调子的宣纸水墨/, '画风跟着地图主题');
    assert.match(p, /不要奇幻特效/, '写实克制，不炫技');
    assert.match(p, /唐代的服饰/, '朝代按这一幕的年份（744）');
    assert.match(p, /画中的李白：清瘦/, '主角长相每张都带上');
    assert.match(p, /不出现任何文字/);
    assert.deepEqual(by('zhuxi').refs, ['look']);
    assert.equal(by('dufu').person, true);
    assert.equal(by('sanxia').person, false);
    assert.doesNotMatch(by('sanxia').prompt, /唐代/, '钩子在年份之前，不猜朝代');
    assert.equal(by('sanxia').size, '2560x1440');
    assert.equal(by('zhuxi').size, '1920x1080');
    assert.equal(by('dufu_av').size, '1024x1024', '头像出方图');
    assert.equal(by('dufu_av').person, true, '头像画的是真人：标 AI 想象');
    assert.equal(by('shi').person, true, '画了杜甫（头像里出现过的人）也标 AI 想象');
    assert.equal(by('shi').refs, undefined, '没有主角的图不用定妆像');
    assert.doesNotMatch(by('dufu_av').prompt, /画中的李白/, '别人的头像不带主角长相');
    const batches = r.out.split('\n').filter(l => l.startsWith('{"request_list"')).map(l => JSON.parse(l));
    assert.equal(batches.length, 2, '第 1 批生图、第 2 批带定妆像改图');
    assert.deepEqual(batches[0].request_list.map(x => [x.width, x.height]), [[1024, 1024], [2560, 1440], [1024, 1024], [1920, 1080]]);
    assert.deepEqual(batches[1].request_list.map(x => x.image_reference_url_list.length), [1, 1]);
    assert.match(r.out, /--url look=<链接> --url sanxia=<链接> --url zhuxi=<链接> --url dufu=<链接> --url dufu_av=<链接> --url shi=<链接>/);
  } finally { rm(dir); }
});

test('按链接下载生成的图：只认 https 和生图工具的图片域名，写错就停，不留文件', () => {
  const dir = tmp('msf-url-');
  try {
    let r = run([IMG('ingest.mjs'), dir, '--url', 'zhuxi']);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /id=链接/);
    r = run([IMG('ingest.mjs'), dir, '--url', 'zhuxi=http://aka.doubaocdn.com/s/abc']);
    assert.equal(r.code, 2, r.out);
    r = run([IMG('ingest.mjs'), dir, '--url', 'zhuxi=https://example.invalid/x.png'], { env: { MSF_NO_NET: '' } });   // 白名单在连网之前就拦下
    assert.equal(r.code, 1, r.out);
    assert.match(r.out, /白名单/);
    assert.ok(!existsSync(path.join(dir, 'assets/img/zhuxi.png')));
    assert.ok(!(readJSON(path.join(dir, 'assets.json')).assets || []).length);
  } finally { rm(dir); }
});

test('图还没生成：只跑 check 时提醒，要质检出片就拦下并说怎么生成；登记后画了主角的记成“AI 想象”；整屏图后面接片尾，字不压在图上', { timeout: 240000 }, () => {
  const dir = plainFilm([{ type: 'image', image: 'gaochang', pic: '玄奘在高昌讲经，国王跪在一旁听', lines: ['高昌王跪着请他讲经', '一讲就是一个月'],
    card: { type: 'scene', image: 'xueshan', pic: '天山雪岭，冰川横在山口', cap: '凌山' } }]);
  try {
    let r = run([T('make.mjs'), dir, 'check']);   // 只跑 check：先排时间、查剧本，没生成的图只提醒
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /还有 2 张图没生成：gaochang、xueshan/);
    r = run([T('make.mjs'), dir, 'check', 'qa']);   // 要质检、出片了：拦下
    assert.notEqual(r.code, 0, r.out);
    assert.match(r.out, /图片 gaochang 还没生成：跑 tools\/image\/plan\.mjs/);
    assert.match(r.out, /--url xueshan=<链接>/);
    mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
    writeFileSync(path.join(dir, 'assets/img/gaochang.png'), png(320, 180, [235, 225, 200, 255]));
    writeFileSync(path.join(dir, 'assets/img/xueshan.png'), png(320, 180, [220, 230, 240, 255]));
    writeJSON(path.join(dir, 'assets.json'), { assets: [
      { id: 'gaochang', file: 'assets/img/gaochang.png', kind: 'ai', ai: true, evidence: false, imagined: true, source: '测试', license: 'AI 生成' },
      { id: 'xueshan', file: 'assets/img/xueshan.png', kind: 'ai', ai: true, evidence: false, source: '测试', license: 'AI 生成' }] });
    r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.doesNotMatch(r.out, /还没生成/);
    const data = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), story = JSON.parse(data.slice(data.indexOf('{'), data.lastIndexOf('}') + 1));
    assert.equal(story.images.gaochang.imagined, true, '画了主角：记成 AI 想象');
    assert.equal(story.images.xueshan.imagined, undefined);
    assert.equal(story.scenes.find(s => s.card?.type === 'scene')?.card.image, 'xueshan');
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');   // 这条最小片子别的检查可能报（片名淡出时叠一下），这里只看字压在图上这一项
    assert.match(qa, /### 字压在亮物体或图片上（0）/, '片尾的字等上一幕的整屏图淡完才出来');
  } finally { rm(dir); }
});

test('画面单一：连着二十几秒只有地图就提醒（不逼着生图），加了卡片、头像就不报；头像挂在地名旁、标“AI 想象”、不挡字', { timeout: 180000 }, () => {
  const dir = path.join(tmp('msf-bare-'), 'f');
  try {
    let r = run([T('new.mjs'), dir, '--title', '测试片', '--kind', 'journey', '--theme', 'ink']);
    assert.equal(r.code, 0, r.out);
    const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
    writeJSON(path.join(dir, 'places.json'), { places: [P('changan', '长安', 108.94, 34.26), P('luoyang', '洛阳', 112.45, 34.62), P('jiangling', '江陵', 112.19, 30.35), P('yangzhou', '扬州', 119.42, 32.39)] });
    r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
    assert.equal(r.code, 0, r.out);
    const leg = (a, b) => ({ type: 'map', go: [a, b], lines: ['他从这里出发，走了很久很久', '一路上见到了很多很多的人', '后来又到了下一个地方停下'] });
    const s = { title: '测试片', kind: 'journey', theme: 'ink', person: { name: '李白', token: '白', color: 'red' }, refs: ['《测试书》'],
      scenes: [{ type: 'title' }, leg('changan', 'luoyang'), leg('luoyang', 'jiangling'), leg('jiangling', 'yangzhou'), { type: 'end' }] };
    writeJSON(path.join(dir, 'story.json'), s);
    writeFileSync(path.join(dir, 'facts.md'), '# 账本\n');
    r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /画面单一：第 2–4 幕连续 \d+ 秒只有地图/);
    s.scenes[2].card = { type: 'quote', text: ['仰天大笑出门去'], src: '《南陵别儿童入京》' };
    writeJSON(path.join(dir, 'story.json'), s);
    r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.doesNotMatch(r.out, /画面单一：第/);
    // 头像：AI 画的标“AI 想象”，挂在地名旁边；加了头像的幕不算“只有地图”；质检不报字压在图上、重点地名被挡
    mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
    writeFileSync(path.join(dir, 'assets/img/dufu.png'), png(256, 256, (x, y) => [120 + (x % 40), 100 + (y % 50), 90, 255]));
    writeJSON(path.join(dir, 'assets.json'), { assets: [{ id: 'dufu', file: 'assets/img/dufu.png', kind: 'ai', ai: true, evidence: false, imagined: true, source: '测试', license: 'AI 生成' }] });
    delete s.scenes[2].card;
    s.scenes[2].avatars = [{ at: 'jiangling', name: '杜甫', image: 'dufu', pic: '三十出头的杜甫', line: 1 }];
    writeJSON(path.join(dir, 'story.json'), s);
    r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.doesNotMatch(r.out, /画面单一：第/, '加了头像的幕不算只有地图');
    const data = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), story = JSON.parse(data.slice(data.indexOf('{'), data.lastIndexOf('}') + 1));
    const av = story.scenes.flatMap(x => x.avatars || [])[0];
    assert.equal(av?.name, '杜甫');
    assert.equal(av?.aiTag, 'AI 想象');
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 字压在亮物体或图片上（0）/);
    assert.match(qa, /### 重点地名被挡（0）/);
    assert.match(qa, /### 文字重叠（0）/);
  } finally { rm(path.dirname(dir)); }
});
