# 语文

语文页的写法：课文原文对应情境图上的位置。

## 课文阅读

原文的句子、图上热点、讲解步骤共用一个 id：点热点或前后句，三处一起变成当前。讲解里只显示当前句和前后各一句，热点词加荧光底，生僻字注音，字词注释排成 `.bd-terms`：

```js
var SENTENCES = [
  { id: 's7', text: '阡陌交通，鸡犬相闻。', pin: '阡陌交通', at: [0.62, 0.7],   // pin 取句中词语；at 是图片宽、高的比例
    notes: { 阡陌: '田间小路', 交通: '交错相通' }, ruby: { 阡陌: 'qiān mò' }, gloss: '译文（可省）' },
  { title: '小结', html: '<p class="bd-conclusion">…</p>' },                         // 没有 text 的是普通讲解步
];
var Z = zoomable(document.querySelector('.bd-stage'));
var R = reader($('explain'), SENTENCES, {
  opener: $('explain-btn'), lang: 'zh-CN',                 // lang：面板底部加「朗读」，读当前句
  onFocus: function (s) { draw(); if (s && s.at) { var q = place(s); Z.to(q[0], q[1], s.zoom || 2); } else Z.reset(); },
});
function draw() { scene.textContent = ''; R.pins(scene, place); }   // place(s) 把 s.at 换成 viewBox 坐标，返回 null 不画
```

- `pin` 是热点上的字，也是讲解标题，必须是这句原文里的词，热点放在图中真正画着它的地方。
- 一句一个热点；没有 `at` 的句子只在讲解里出现。注释超过 3 条时自动排两列；一句的注释不超过 4 条，长句拆成两项。
- 返回 `{ pins(parent, place), open(id), close(), current(), panel }`。翻页笔、重置由内部的 `panel` 接好。
- 360° 全景里 `place` 用相机投影，`onFocus` 转动视角，见 [图片](../images.md)「360° 全景」。

## 其他

- 课文景物的 360° 环视：全景图贴进球体，见 [图片](../images.md)「360° 全景」；热点和讲解照样用 `reader`。
- 汉字笔顺：用离线的 HanziWriter 和笔顺数据，见 [组件](../components.md)「13 第三方库」。
