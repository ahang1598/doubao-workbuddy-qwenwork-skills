# 英语

英语页的写法：词卡练习。发音按钮和设备语音的用法见 [组件](../components.md)「16 发音」，音标和单词的排版见 [视觉规范](../design-system.md)「英语单词与音标」。

## 写法

### 用卡片队列反复认、记、拼

适合：要反复认读、辨义、拼写的内容（单词、短语，也可以是生字、元素符号）。一张大词卡占满实验区，题型由易到难：认读、选义、听音选词、拼写。

```js
var LANG = 'en-US';                 // 发音和音标的口音：美式 en-US；教材用英式时改 en-GB，音标一起换
var PICK = 12;                      // 每次打开从 WORDS 里随机取几个
var WORDS = [
  { word: 'bread', ipa: '/bred/', pos: 'n.', zh: '面包', ex: 'I have bread and milk for breakfast.', exZh: '我早饭吃面包、喝牛奶。' },
  // …
];
var MODES = ['认读', '选义', '听音选词', '拼写'];
// 带种子的随机数 rng 来自 instruments/math.js，inline.py 按调用拼入；shuffle 写在页面里
function shuffle(xs, rand) { xs = xs.slice(); for (var i = xs.length - 1; i > 0; i--) { var j = Math.floor(rand() * (i + 1)), t = xs[i]; xs[i] = xs[j]; xs[j] = t; } return xs; }
// 打开页面时随机抽词定顺序；重置回到这个顺序，不重新抽
var DECK = shuffle(WORDS.map(function (_, i) { return i; }), Math.random).slice(0, Math.min(PICK, WORDS.length));

// 每种题型一条队列：queue 待学的词，known 已记住数；shown、picked、spelled 是当前卡片的作答状态
function fresh() { return { queue: DECK.slice(), known: 0, shown: false, picked: null, spelled: [] }; }
var state = { mode: 0, runs: MODES.map(fresh) };
function run() { return state.runs[state.mode]; }
function clearCard(r) { r.shown = false; r.picked = null; r.spelled = []; }
function remember() { var r = run(); r.queue.shift(); r.known++; clearCard(r); draw(); }
function again() { var r = run(); var w = r.queue.shift(); r.queue.splice(Math.min(3, r.queue.length), 0, w); clearCard(r); draw(); }

// 选择题选项：正确项加 3 个干扰项，位置由词的序号定，重绘时不变
function options(w) {
  var rand = rng(w + 7), others = shuffle(DECK.filter(function (k) { return k !== w; }), rand).slice(0, 3);
  others.splice(w % 4, 0, w);
  return others;
}

var hasVoice = true;
voiceFor(LANG, function (v) { hasVoice = !!v; draw(); });

function draw() {
  var L = fit(svg, [0, 0, 1, 1], { pad: 0, yUp: false }), W = L.W, H = L.H, cx = W / 2;
  var r = run(), done = !r.queue.length, w = r.queue[0], d = WORDS[w];
  scene.textContent = '';
  // …词头：单词（听音选词、拼写时隐去）、音标、发音按钮 speakButton(…, d.word, LANG)
  // …认读：「看释义」翻开后出「再来」「记住了」；选义、听音选词：四选一；拼写：点字母填进格子
  var answered = state.mode === 3 ? r.spelled.length === d.word.length : r.picked !== null;
  var right = state.mode === 3 ? r.spelled.map(function (k) { return d.word[k]; }).join('') === d.word : r.picked === w;
  if (answered) {   // 反馈和下一张：答对移出队列，答错插回 3 张之后
    var msg = right ? '回答正确：' + d.word + ' ' + d.zh : '再想想：正确答案是 ' + d.word + ' ' + d.zh;
    // …写出 msg，「下一个」按钮的回调是 right ? remember : again
  }
}

toggles($('mode'), function (i) { state.mode = i; draw(); });
resetButton($('reset'), function () { state = { mode: 0, runs: MODES.map(fresh) }; draw(); });
```

- 打乱和干扰项用带种子的随机数（`rng`，种子取词的序号）：每次重绘选项不换位置，学生点过的选项还在原处。只有开课抽词用 `Math.random`。
- 每种题型各有一条队列，切题型不清掉另一种的进度；进度只在本次打开有效，不存储，不跨天。
- 「听音选词」先确认设备有对应口音的语音（`voiceFor`）。没有时选项变灰，并提示换「选义」或「拼写」，不让学生对着没有声音的题作答。
- 反馈写出正确答案（「正确答案是 bread 面包」），不只写对错。
