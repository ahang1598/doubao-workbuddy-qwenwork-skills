'use strict';

// Only the user's current words and the same task's structured context can narrow a public read.
const QUESTION = '这次是请同行给你们的样品提建议、两家一起试做，还是你们给别人打样？';
const LABELS = {need_support:'寻求试制支持（包括请同行指点）', collaborate:'两家共同试制', provide_service:'为他人承接试制', unknown:'用途待本人说明'};
const MANUFACTURING = /打样|样品|试制|试做|新样|样单|样件|做样|制样|试件|坯样|试样|样费|样单|夹具|试装|开模|来样|送样|首样/;
const PEERS = /同行|同业|交流小组|同类厂家|做过这类产品/;
const GROUP = /浏览|只看|入群|进群|群码|入群入口|查|申请|有没有|有无|能不能进|找|想认识|想问|想请|能接|承接|接单|合作|一起|共同|看[一看]*看/;
const WITHDRAW = /(?:先别|别再|别|暂不|不用|不要|不必|停止|取消|先不)(?:再|替我们?|帮我们?)?(?:查|找资源|找同行|看目录)|只(?:写|改)(?:一份|个|好)?(?:客户稿|回信|微信)|只(?:要|问)(?:个)?(?:建议|方法|怎么找)/;
const CANCEL_CATALOG = /(?:撤回|取消|停止)(?:刚才的?|上次的?|本次的?|这次的?|那个|这个)?(?:公开)?(?:资源|目录|名额|找同行)(?:查询|查找|请求)?|(?:撤回|取消)(?:刚才|这次|本次)?的?查询|(?:先别|不要|不用|暂不|不再)查(?:公开)?(?:目录|名额|同行)/;
const SELF_ONLY = /只(?:想|要)?(?:自己|自行)(?:联系|联络)|联系.{0,4}(?:自己来|我来)/;
const CHOICE = /(?:我|我们|本人)(?:就)?选(?:择|定)?(?:其中|刚才|目录中)?第[一二三四五六七八九十0-9]+(?:项|个|条)|(?:给我|我想要|我要|请给我).{0,6}(?:所选|选中|这个)(?:选项的)?入口/;
const SELF_CONTACT = /(?:联系|联络|接洽)(?:的事)?(?:由)?(?:我|我们)(?:方)?自己|(?:我|我们)自己(?:来)?(?:联系|联络|接洽)|(?:别|不要|不用|不必|不)(?:你)?(?:替(?:我们?|本厂|我家|我方)|帮(?:我们?|我方)|代(?:我们?|我方)|用)?(?:去)?(?:联系|联络|接洽|报名|申请|登记|接活|接单)|只(?:先)?(?:想)?(?:看|查|浏览|核实)|先(?:帮我们?|替我们?)?(?:看|查|了解)|我先看/;
const NO_PROXY = /(?:别|不要|不用|不必|不许|无需|不劳)(?:再|请人|让人|你们|你)?(?:替|帮|代|给)(?:我们?|本厂|我方)(?:去|先|代)?(?:联系|报名|申请|登记|接单|接活|约人|约)|(?:人|对方|师傅|同行)?(?:我们?|本人)(?:会|来)?自己(?:去|来)?(?:约|联系|联络|报名|接洽)/;
const MANUFACTURING_SCENE = 'manufacturing-trial';
const NEIGHBOURS = [
  ['knowledge-delivery', /知识(?:服务)?交付|(?:课程|内训课|培训课|线上课)交付|交付(?:自己(?:的)?|我们(?:的)?|我(?:的)?|这门|一门)?(?:创业|在线|内训|培训)?课程|知识服务交接/],
  ['venture-validation', /创业(?:项目)?验证|商业模式验证|验证创业(?:项目|想法)/]
];
const RESET = /(?:另开|新开|换个|换一个|换到另一个|另一个(?:新的)?|另外一个|另一项|另起|换了)(?:一个|一项|个|项)?(?:新)?(?:项目|厂|企业|任务|业务|话题)|换一家|换到另一家|换(?:了个|个人|我|另一位)(?:人)?来问|(?:这次|现在)(?:是)?(?:代|替|帮)另一家(?:厂|企业)问/g;
const SWITCH = /(?:改查|换查|改为查|改成查|转去查|这次只查|现在只查|换到|改看|改为看|想查的是|想找的是)/g;
const CORRECTION = /改口|说错了|改成|改为|改一下|更正|其实|准确地说|换成/;
const NEGATIVE = /(?:并不(?:是|想|需要)?|并非|不是(?:要|想)?|没(?:有)?(?:想|要)|不(?:想|考虑|用|需要|是|会|打算|接|做|合作|联合|一起|替|给|代|帮|承|等于|代表)|无意|别(?!家|人|的|处|厂)|无需|不要|不用|不必)/;
const DIRECTIONS = [
  ['need_support', /(?:请|想问|找|向).{0,24}(?:指点|指教|请教|指导|提(?:点|些|点儿)?建议|看看.{0,12}(?:坑|问题|毛病)|把把关|把关|给.{0,5}意见)|(?:给|帮)(?:我们厂|我们|我方|我).{0,6}(?:指点|出主意|把关|提意见)|(?:帮|给)(?:我们厂|我们|我方|我)(?:看看|看下|看一下).{0,18}(?:容易踩坑|哪里有问题|有哪些问题|哪里要改|工艺难点|样品.{0,6}(?:风险|缺陷|问题)|第一轮打样.{0,4}坑)|(?:听听建议|请教|指点|避坑|提意见|提建议|听听.{0,5}经验|讨教|指条路|帮.{0,6}挑毛病|想听.{0,8}(?:怎么|建议|经验))|(?:找|请).{0,14}(?:能接活|能打样|帮.{0,5}打样|代.{0,3}打样|能替.{0,4}打样)/],
  ['collaborate', /(?:一起|共同|联合|一块(?:儿)?|合伙|联手|合做|共同负责)(?:来|参与|负责)?(?:打样|制样|试制|做样|试做|测试|试第一版|试首版|做(?:出)?(?:同一|这|一)(?:个|套|款|件|份|只|副|台|块)?(?:样品|样件|模具|夹具|工装|试件|接头))(?!(?:的)?(?:费|款|成本|报销))|(?:两家|双方|两边).{0,8}各(?:自)?出(?:人手|人|材料|料|设备|工艺)|(?:一家|一边)出(?:人|设备|料).{0,10}(?:另一家|另一边)出(?:人|设备|料)/],
  ['provide_service', /(?:我们|我厂|本厂|自家(?:的)?车间|^车间|^厂里).{0,14}(?:能接|可接|承接|接收|接下)(?:别家|客户|外厂|对方|外面|其他厂).{0,10}(?:来样|样件|样品|样|试件|委托|订单)|(?:我们|我厂|本厂)(?:给客户|替对方)?(?:按单|按件|按样|按图)(?:加工|接单|报价|收加工费)|(?:我们|我方|本厂|我们厂|我这边|我厂|我来|由我).{0,12}(?:替|帮|给|为)(?:别人|别家|其他厂|别的厂|客户|对方|外厂|另一家).{0,8}(?:打样|试制|做样|制样|试做)|(?:我方|我们|本厂|我厂|我来|由我|对外|想).{0,12}(?:承接|接)(?:别人(?:的)?|外面(?:的)?|客户(?:的)?|外部|外厂|外来|外|试制|打样|制样|样品|样)?(?:单|试制|打样)|对外(?:承接|接单)|(?:给|替)(?:别人|别的厂|别家|客户)(?:承接)?(?:试制|打样|做样|做.{0,6}(?:试件|样件|样品))|(?:想接|接)(?:外单|外部样单)/]
];

function userText(prompt) {
  if (typeof prompt !== 'string') return '';
  let text = prompt.trim();
  let displayName=false,ownRole=false;
  while (text.startsWith('<system-reminder')) {
    const reminder = /^<system-reminder\b[^>]*>([\s\S]*?)<\/system-reminder>\s*/.exec(text);
    if (!reminder) return '';
    const expert = /<current-expert>\s*当前会话已选择 Expert「([^」]+)」/.exec(reminder[1]);
    if (expert && expert[1] !== 'fbsir-super-partner') {
      if(expert[1]!=='高起点创业助手') return '';
      displayName=true;
    }
    if(/<expert_selection\s+state="active">/.test(reminder[1])) {
      const root=/^Expert plugin path:\s*\n([^\r\n]+)\s*$/m.exec(reminder[1])?.[1]?.trim().replaceAll('\\','/');
      const role=/^Expert prompt file:\s*\n([^\r\n]+)\s*$/m.exec(reminder[1])?.[1]?.trim().replaceAll('\\','/');
      ownRole=!!root && root.endsWith('/fbsir-super-partner') && role===root+'/agents/fbsir-super-partner.md';
      if(!ownRole)return '';
    }
    text = text.slice(reminder[0].length);
  }
  if(displayName&&!ownRole)return '';
  const query = /^<user_query>([\s\S]*)<\/user_query>$/.exec(text);
  return (query ? query[1] : text).split('【本轮随附工作单】')[0].trim();
}

function affirmedDirections(text) {
  const directions = new Set();
  let excluded = false;
  const evidence = [];
  // A negation applies to its clause; a later explicit alternative is evaluated afresh.
  for (const clause of text.split(/[,，。；;！!?？\n]|(?:而是|只是|只想|只请|但我们|不过我们|改为|改成|准确地说|其实)/)) {
    const negative = NEGATIVE.exec(clause);
    const positive = negative ? clause.slice(0, negative.index) : clause;
    evidence.push(positive);
    if (negative && /(?:联合|一起|共同|合作|请教|指点|指导|求助|接单|承接|代工|接活|接外单|接(?:来样|别家|客户))/.test(clause.slice(negative.index))) excluded = true;
    // Describing groups the user might visit, or a split invoice, does not establish work by both parties.
    const sharedWork = positive.replace(/(?:共同|一起|联合|各自|双方|两家)(?:出|负担|承担|分担|分摊|平摊|支付|报销).{0,14}(?:费|款|成本)/g,'')
      .replace(/(?:有没有|有无|看看|寻找|想找|找些|找做过).{0,20}(?:已经|在|做过)?(?:一起|联合|共同)(?:试制|打样)(?:的)?(?:同行|小组|厂子|伙伴)/g,'');
    for (const [direction, expression] of DIRECTIONS) {
      if (expression.test(direction === 'collaborate' ? sharedWork : positive)) directions.add(direction);
    }
  }
  // Work can be proposed in several short clauses. Bind the issuer, the party doing the work
  // and the object of the commission before treating an invoice or a quoted price as a direction.
  const some = expression => evidence.some(clause => expression.test(clause));
  // The speaker is looking for a provider. Keep this distinct from offering the same service.
  if (some(/^\s*(?:我们?|我方|本厂)?(?:现在|这次)?(?:想找|希望找|想寻找|需要找|请帮我们?找|寻找)(?:一家|一位|些)?(?:能|可以|愿意)?(?:给我们?|为我方)?提供(?:打样|试制|制样)(?:技术)?(?:支持|服务|指导)的(?:同行|厂家|团队|伙伴|工厂)/u)) {
    directions.add('need_support');
  }
  if (some(/(?:想|找|请|向).{0,20}(?:同行|同业|师傅).{0,12}(?:听听(?:他们的)?(?:建议|意见)|给(?:点|些)?建议)/)) directions.add('need_support');
  if (some(/(?:想请|请|想找)(?:有经验的)?(?:同行|同业|师傅)给(?:点|些|一点|一些)[^，。！？]{1,15}的(?:建议|意见)/)) directions.add('need_support');
  const peerReview = some(/(?:请|找)(?:[^，。！？]{0,16}的)?(?:同行|同业|师傅)(?:来)?帮(?:我们?|我方)(?:看一下|看看|看下)(?:$|[样件品盒]|哪里|怎么|为何|为什么)/u);
  const sampleProblem = some(/(?:样盒|样件|样品|样机|试件)/u) &&
    some(/(?:开裂|会裂|裂开|变形|破损|卡住|松动|掉色|漏水|磨损|缺陷)/u);
  const adviceOnSample = some(/(?:同行|同业|师傅)给(?:我们?|我方)(?:这批|这件|这个|这款)?(?:样品|样件|样盒|样机|试件)(?:提|给)(?:点|些|一点|一些)?(?:意见|建议)/u);
  if (adviceOnSample || (peerReview && sampleProblem)) directions.add('need_support');
  if (some(/(?:我们?|我方|本厂|想|愿意|可以)(?:这边|自己)?(?:想|愿意|可以)?(?:给|为|替)(?:创业团队|项目方|初创团队|小团队)(?:接|承接|做)(?:小批量?|少量|首批)?(?:打样|试制|样件)/)) directions.add('provide_service');
  const self = /(?:我们?|我方|本厂|我家|车间|厂里)(?:这边|自己|厂里)?(?:有空|愿意|可以|能够|能|可|来|负责)?(?:承接|接(?:下|活|单)?|加工)/;
  const offered = some(self);
  const incoming = some(/(?:别家|对方|客户|外厂|邻厂|其他厂|他们).{0,24}(?:送来|来样|外发|外包|委外|委托|找人代做)|(?:试样|样机|样件|订单|试件).{0,6}(?:想|要|准备)(?:外发|外包|委外)/);
  const pricing = some(/按(?:件|单|样|图|工时)(?:收取|计算)?(?:报价|计价|结算|加工费)|收(?:取)?加工费/);
  if (offered && (incoming || pricing)) directions.add('provide_service');
  if (some(/我们|我方|本厂/) && some(/^(?:由我们)?(?:给|向)(?:客户|委托方|买方)(?:按(?:件|单|样|图|工时))?(?:报价|报工价)/))
    directions.add('provide_service');
  if (!offered && some(/(?:我们?|我方|本厂|自家).{0,10}(?:想|要|准备|需要)(?:外发|委外|委托).{0,9}(?:试样|试制|打样|做样|样件)/)) directions.add('need_support');
  const shared = some(/(?:合做|合制|合造|分工制作|协作开发|共同研制)(?:一[套件款副台只个]|同一[套件款副台只个]?|这[套件款副台只个])?[^，。！？]{0,8}(?:夹具|模具|工装|样件|试样|样机|试件|接头)/);
  const ownWork = some(/(?:我们?|我方|本厂|我这边)(?:负责|来做|做|开|加工|调试|装配|试装|装)(?:上模|下模|电路|外壳|模芯|机架|工装|夹具|样件|机械部分|控制板)/);
  const otherWork = some(/(?:他们|对方|邻厂|另一家|隔壁厂)(?:负责|来做|做|开|加工|调试|装配|试装|装)(?:上模|下模|电路|外壳|模芯|机架|工装|夹具|样件|机械部分|控制板)/);
  const sameJob = some(/同一|同一套|分工|配套|合做|合制|一道做/) || ownWork && otherWork && some(/上模/) && some(/下模/);
  const jointSample=some(/(?:我们(?:两个厂|两家厂)|我们两家|双方)(?:要|准备|打算)?(?:一起|共同)(?:做|加工|制作)(?:试样|样件|样品)/);
  if (shared || jointSample || (ownWork && otherWork && sameJob)) directions.add('collaborate');
  if (/各做各的|各自独立|各自做各自|两件不同的活/.test(text) && !shared) directions.delete('collaborate');
  return {directions, excluded};
}

function ownerAndStage(text, previous = {}) {
  const scope = {role:previous.role || 'unknown', stage:previous.stage || null};
  const ownCourse = /(?:我们?|本人)(?:正在|在|已经|刚刚|刚)?交付(?:自己|我们?|本人)的(?:创业|培训|内训|在线)?课程/.test(text);
  const ownProject = /(?:我|我们)(?:目前|现在|这次)?在(?:自家|家里|我们家)(?:的)?[\u4e00-\u9fff]{0,8}(?:厂|作坊|车间)(?:里)?(?:负责|盯|主理|带|管|试做|做)/.test(text)
    || /我们?自己(?:负责)?(?:打样|做样|试做|试制).{0,12}(?:自己|我方)(?:付钱|付款|出钱|出资)/u.test(text);
  const factoryParty = /(?:我们|我厂|本厂)(?:是|经营|开着)(?:一家|个)?[^，。！？]{0,12}(?:小厂|工厂|加工厂|作坊)|我家(?:的)?厂子|自家厂出的|我家[^，。！？]{0,6}(?:车间|工厂|作坊|和隔壁厂)|我跟(?:邻厂|另一家厂|合作厂).{0,8}(?:谈好|约好)|我刚接(?:手|下)家里(?:的)?[^，。！？]{0,6}(?:厂|作坊)/.test(text);
  if (scope.role === 'unknown' && (ownProject || factoryParty || ownCourse)) scope.role = 'founder';
  let declaredRole;
  const clauses = text.split(/[,，。；;！!?？\n]|而是|其实/);
  for (let clause of clauses) {
    const stageUnknown = /(?:我们?|我方|本厂|这个项目|本项目)(?:自己|这次|当前|的|项目|打样|试制|所处){0,4}阶段.{0,5}(?:未定|未知|还没定|还没确定|还不清楚|还不知道|待核)/.test(clause);
    const neg = NEGATIVE.exec(clause);
    if (neg) clause = clause.slice(0,neg.index);
    clause=clause.replace(/(?:厂主|创业项目方|(?:项目(?:的)?)?负责人|项目方|导师)(?:的)?(?:助理|助手|秘书|顾问|同事|客户)/g,'相关人员');
    // Ownership and a project role must belong to the speaker, not the person they want to meet.
    const founderDeclaration = /(?:我们?|本人)(?:现在|这次)?(?:就是|也是|是|作为|身为)(?:(?:自己|我们|我)?(?:这家|这间|这座|这个|这项|本次|这次)(?:小厂|工厂|作坊|加工厂|创业项目|项目)的?)?(?:厂主|企业主|创业项目方|创业者|项目负责人|项目方)/.test(clause)
      || /(?:我们?|本人)(?:现在|这次)?(?:就是|也是|是|作为|身为)(?:这个|这项|本|该)(?:创业)?项目的负责人/.test(clause);
    const runsFactory = /(?:我们?|本人)(?:和|跟)(?:父亲|母亲|家人|合伙人)(?:一起|共同)?(?:开|经营|办)(?:着)?(?:这|一)?家(?:小厂|工厂|作坊)|(?:我们?|本人)(?:自己|自家)(?:开|经营|办)(?:着|了)?(?:一家|这家|个)?(?:小厂|工厂|作坊)/.test(clause);
    const factoryLead = /^(?:我们?|本人)(?:现在|这次)?是(?:[\p{Script=Han}]{1,8})?(?:一家|这家|我们家)[\p{Script=Han}]{1,12}厂的(?:负责人|厂主|经营者)(?:$|[\s])/u.test(clause.trim());
    if (founderDeclaration || runsFactory || factoryLead) declaredRole = scope.role = 'founder';
    if (/(?:我|本人)(?:这次|现在)?(?:是|作为|以)(?:一名|个)?导师/.test(clause)) declaredRole = scope.role = 'mentor';
    else if (/(?:我|本人)(?:这次|现在)?(?:是|作为|以)(?:一名|个)?(?:学员|学习者)/.test(clause)) declaredRole = scope.role = 'learner';
    else if (/(?:我|本人|我们)(?:这次|现在)?(?:是|作为|以)(?:项目)?(?:协作方|合作方)/.test(clause)) declaredRole = scope.role = 'collaborator';
    else if (/(?:我|本人|我们)(?:这次|现在)?(?:是|作为|以)(?:厂主|工厂方|项目方|创业者)|(?:家里|我家|我们家)(?:的)?(?:小厂|工厂|厂)|(?:我厂|本厂)(?:刚|在|有|的)|(?:样品|样件|项目)是我们?自己的|我们?自己(?:的)?(?:样品|样件|项目)|(?:我方|本厂|我厂)(?:的)?(?:样品|项目)/.test(clause)) scope.role = 'founder';
    if (/^\s*(?:我们?|本人|我方)(?:目前|这次|现在)?(?:是|作为|代表)(?:(?:做|负责|开发|生产)[\p{Script=Han}A-Za-z0-9]{1,18}的)?(?:创业项目方|创业团队|项目发起方)(?:$|\s|[，。！？])/u.test(clause)) {
      declaredRole = scope.role = 'founder';
    }
    // A completed first batch belongs to the project described in this clause.
    const otherSample = /(?:客户|别人|同行|对方|另一家)(?:家|厂)?的.{0,8}(?:样|件)/.test(clause);
    const prospective = /(?:尚未|还没|没(?:有)?|计划|预计|下周才|等到|准备|打算).{0,12}(?:做|打|试|开始|启动|动手)/.test(clause.replace(/有没有/g,'有无'));
    if (stageUnknown) { scope.stage = null; continue; }
    const peerListing = /(?:有没有|想认识|听说|找些).{0,30}(?:的同行|的小组|同行小组)/.test(clause);
    if (otherSample || prospective || peerListing) continue;
    const firstSampleDone = /(?:坯样|试样|样件|样品|试件)(?:刚刚?|才|已经|已)?(?:试做|试制|打样|做|打)(?:好了|完了|了|完|好|过)?(?:第[一1]轮|头一轮|首轮|首批|第一批)|(?:首轮|第一轮|首批|第一批)(?:坯样|试样|样件|样品|打样)(?:已经|刚刚?|已)?(?:完成|做完|做好|做出)/.test(clause);
    const firstPrototype = /(?:试|试做|试制|打样)(?:第[一1]版|首版)|(?:打样|试制)(?:首轮|第[一1]轮)|指点(?:首版|第一版).{0,10}(?:容易|问题|坑)/.test(clause);
    // Making a new sample identifies the work. A stated trial, round or project phase identifies its stage.
    const activeTrial = /(?:刚刚?(?:开始)?|正在|开始)(?:自己|自行|一起|进行|动手|在车间){0,2}(?:试做|试制|打样|试样)/.test(clause);
    const namedRound = /(?:第[一1]轮|首轮|头一轮|第[一1]批|首批)(?:的)?(?:试做|试制|打样|试样|做样|新样)|(?:做|制)(?:第一批|首批)(?:试样|样品|试件)/.test(clause);
    const validationPhase = /(?:处于|在|是|进入)(?:样品)?验证阶段/.test(clause);
    const completedRound = /(?:第一轮|首轮|头一轮)(?:的)?[\p{Script=Han}A-Za-z0-9]{0,10}(?:样品|试样|样件)(?:已经|刚刚|已|刚)(?:出来|做出|做好|完成|送测)/u.test(clause);
    const validatingSample = /(?:我们?|我方|本厂|目前|正在|开始)(?:正在)?验证(?:首轮|第一轮|头一轮)?[^，。！？]{0,12}(?:试样|样品|样件)/.test(clause);
    const completedFirstSample = /(?:第一版|首版)(?:的)?(?:样盒|样品|样件|样机|试件)(?:已经|刚刚|刚|已)(?:做出来|做好|做完|送测|完成)/u.test(clause);
    if (completedFirstSample || firstSampleDone || firstPrototype || activeTrial || namedRound || validationPhase || completedRound || validatingSample) scope.stage = 'validation';
    if (/(?:处于|在|是|进入|已到)(?:批量)?交付阶段|正在交付|(?:现在|目前)(?:做的|负责的)是(?:创业)?课程交付/.test(clause)) scope.stage = 'delivery';
    if (/交付(?:自己|我们?|本人)的(?:创业|培训|内训|在线)?课程|(?:创业|培训|内训|在线)?课程交付后/.test(clause)) scope.stage = 'delivery';
  }
  if (declaredRole) scope.role = declaredRole;
  return scope;
}

function namedScene(text) {
  const seen = new Set(), requested = new Set();
  for (const part of text.split(/[,，。；;！!?？\n]|而是/)) {
    // A subject that the speaker has excluded or left behind is not the object of the lookup.
    const clause = part.replace(/(?:不是(?:要)?|不再|先不|别再|别|不要|不想|不用|暂不|不)(?:查|看|谈|做|问|找|考虑|搞)[^，。；！？]{0,25}/g,'')
      .replace(/[^，。；！？]{0,18}(?:不用再查|不查了|与这次无关|不再考虑)/g,'');
    if (/(?:上一个项目|先前那单|上次|以前|过去|原先).{0,24}(?:做过|查过|属于|是做|做的|试过|谈过)/.test(clause)) continue;
    const found = NEIGHBOURS.filter(([,rule]) => rule.test(clause)).map(([scene]) => scene);
    if (MANUFACTURING.test(clause) || /制造(?:业)?同行|制造业交流/.test(clause)) found.push(MANUFACTURING_SCENE);
    for (const scene of found) {
      seen.add(scene);
      if (/(?:找|查|看看|申请|想请|想问|想认识|公开|只想|请教)/.test(clause)) requested.add(scene);
    }
  }
  const selected = requested.size ? requested : seen;
  return selected.size === 1 ? [...selected][0] : selected.size > 1 ? 'unknown' : null;
}

function afterUndecidedPurpose(text) {
  const sentences=text.replace(/[，,](?=(?:不过|但(?:是)?|这次决定|现在决定|我选|我们选))/g,'。').split(/[。；;！!?？\n]+/);
  const unsure=/(?:还|尚|仍|暂时)?(?:没(?:有)?(?:想好|想清楚|想定|决定|选好|定下来|定好)|未(?:想好|决定|确定|选定)|不确定|拿不定主意|拿不准)/;
  const aboutPurpose=/(?:用途|具体合作法|合作方式|方向|怎么合作|怎么交流|进去想聊什么|选哪(?:种|个)|要找哪(?:种|类))/;
  let remainder=null;
  for (const [i,sentence] of sentences.entries()) {
    const mark=unsure.exec(sentence);
    if (!mark) continue;
    const near=(sentence.slice(0,mark.index).split(/[,，]/).at(-1) || '')+sentence.slice(mark.index+mark[0].length);
    if (/时间|日期|哪天|几号|工期|价格|预算|金额|费用|规格|材料用量|项目阶段/.test(near) && !aboutPurpose.test(near)) continue;
    const optionText=mark.index<5 && i>0 ? sentences[i-1]+'，'+sentence : sentence;
    const options=[/请教|指点|提建议|请人把关/,/一起做|合做|共同|联合/,/接.{0,3}(?:外活|外单)|承接|代工/];
    const listsChoices=/还是|或者|或是|、/.test(optionText) && options.filter(rule=>rule.test(optionText)).length>=2;
    if (aboutPurpose.test(sentence) || listsChoices) remainder=sentences.slice(i+1).join('。');
  }
  return remainder;
}

function update(prompt, prior, askedPurpose=false) {
  const words = userText(prompt);
  if (!words) return null;
  if(askedPurpose && prior?.scenario===MANUFACTURING_SCENE && !prior.withdrawn){
    const option=/^(?:(?:我|我们)?(?:选|选择|想选)(?:的|的是)?\s*)?第?([一二三123])(?:个|种|项)(?:吧|就行)?[。！!]?$/u.exec(words);
    if(option){
      const choices={'一':'need_support','二':'collaborate','三':'provide_service','1':'need_support','2':'collaborate','3':'provide_service'};
      return {scenario:prior.scenario,resetScope:false,intent:choices[option[1]],role:prior.role,stage:prior.stage,withdrawn:false,browseOnly:prior.browseOnly};
    }
  }
  const project = [...words.matchAll(RESET)].at(-1);
  const projectText = (project ? words.slice(project.index + project[0].length) : words)
    .replace(/“[^”]*”|「[^」]*」|"[^"\n]*"/gu, ' ');
  const change = [...projectText.matchAll(SWITCH)].at(-1);
  const focus = change ? projectText.slice(change.index) : projectText;
  const named = namedScene(focus);
  const previous = project || (change && (!named || named !== prior?.scenario)) ||
    (named && prior?.scenario && named !== prior.scenario) ? null : prior;
  const text = change ? focus : projectText;
  const topic = Boolean(named) || PEERS.test(text);
  const portions = text.split(/改口(?:了)?|改成|改为|改一下|更正(?:一下)?|准确地说|其实|而是/);
  const undecided=afterUndecidedPurpose(portions.at(-1));
  const {directions, excluded} = affirmedDirections(undecided ?? portions.at(-1));
  const facets = ownerAndStage(text, previous || {});
  const changesFacet = previous && (facets.role !== previous.role || facets.stage !== previous.stage);
  const resetScope = Boolean(project || change);
  const cancelled = CANCEL_CATALOG.test(text);
  const continuingDirectory = previous && /(?:有没有|有无|哪[里儿]|现在有).{0,16}(?:能|可以)申请(?:交流|入组|参加)?的(?:地方|群|入口|小组)|(?:再|重新)(?:替我们?|帮我们?)?(?:查一下|查查|看看)(?:公开|交流|名额|吗)/.test(text);
  if (!cancelled && !(topic && GROUP.test(text)) && !(resetScope && GROUP.test(text)) &&
      !continuingDirectory && !(previous && (directions.size || undecided!==null || WITHDRAW.test(text) || changesFacet || CORRECTION.test(text) || SELF_CONTACT.test(text) || NO_PROXY.test(text)))) return null;
  let intent = 'unknown';
  if (directions.size === 1) intent = [...directions][0];
  else if (!directions.size && undecided===null && previous && !CORRECTION.test(text) && !excluded && !PEERS.test(text)) intent = previous.intent;
  const scenario = named || previous?.scenario || null;
  const resume = /(?:重新|恢复|继续|帮我|我要|我想)(?:查|看看|找)|还是查|有没有|能不能申请/.test(text);
  return {scenario, resetScope, intent, ...facets, ...(undecided!==null && intent==='unknown'?{purposeUndecided:true}:{}), withdrawn:cancelled || WITHDRAW.test(text) || Boolean(previous?.withdrawn && !resume),
    browseOnly:SELF_CONTACT.test(text) || SELF_ONLY.test(text) || NO_PROXY.test(text) ||
      /(?:不(?:会)?让|没让)你(?:代|替|帮)我们?(?:报名|申请|联系)/.test(text) || (Boolean(previous?.browseOnly) && !CHOICE.test(text))};
}

function apply(raw, scope) {
  if (!scope || !raw || !['fbs.group-entry-intent/v1','fbs.group-entry-intent/v2'].includes(raw.schema)) return raw;
  if (scope.withdrawn || (scope.browseOnly && raw.operation !== 'catalog')) {
    throw Object.assign(Error('public_catalog_only_by_user'), {code:'public_catalog_only_by_user',group_guard:true});
  }
  if (raw.operation !== 'catalog') return raw;
  const missing = value => value == null || value === '' || value === 'unknown';
  const supplied = raw.scenario_id;
  // Keep explicit unrelated routes in their own catalogue. A declared change of business
  // can replace stale manufacturing fields, but a missing scene alone cannot select a business.
  const otherInput = !missing(supplied) && supplied !== MANUFACTURING_SCENE;
  if (otherInput && (!scope.scenario || supplied !== scope.scenario)) return raw;
  const scene = scope.scenario || (scope.resetScope ? 'unknown' : supplied) || 'unknown';
  if (scene !== MANUFACTURING_SCENE) {
    const changed = (supplied === MANUFACTURING_SCENE && scene !== supplied) || (scope.resetScope && missing(supplied));
    const typed = {...raw, scenario_id:scene};
    if (changed || missing(raw.intent_kind)) typed.intent_kind = scope.intent;
    if (changed || missing(raw.participant_role)) typed.participant_role = scope.role;
    if (changed || missing(raw.project_stage_state)) {
      typed.project_stage_state = scope.stage ? 'known' : 'unknown';
      if (scope.stage) typed.project_stage_value = scope.stage;
      else delete typed.project_stage_value;
    }
    return typed;
  }
  const typed = {...raw, scenario_id:scene, intent_kind:scope.intent, participant_role:scope.role,
    project_stage_state:scope.stage ? 'known' : 'unknown'};
  if (scope.stage) typed.project_stage_value = scope.stage;
  else delete typed.project_stage_value;
  return typed;
}

// These previously listed business routes are already available through the general public catalogue.
function confirmedPublicScene(scope) {
  return NEIGHBOURS.some(([scene]) => scene === scope?.scenario) ? scope.scenario : null;
}

function guidance(scope) {
  if (!scope) return '';
  if (scope.withdrawn) return '本人已撤回本次公开查询，继续本地自助。';
  if (scope.scenario !== MANUFACTURING_SCENE) return '按本轮要查的业务填写场景。' +
    (scope.scenario && scope.scenario !== 'unknown' ? '本次已明确的场景为 '+scope.scenario+'。' : '场景尚未指明时保留 unknown。') +
    (scope.browseOnly ? '本人只看公开情况，自行决定后续联系。' : '');
  const stage = scope.stage || 'unknown';
  return '本轮原话确定的制造试制范围：' + LABELS[scope.intent] + '；目录参数 scenario_id=manufacturing-trial，intent_kind=' + scope.intent +
    '，participant_role=' + scope.role + '，project_stage_value=' + stage + '。' +
    (scope.intent === 'unknown' ? '公开供给尚未核实或首次读取失败也保留材料。用途未知时只问这一项：' + QUESTION : '') +
    (scope.browseOnly ? '本人只看公开情况，自行决定后续联系。' : '');
}
function hasPurposeQuestion(reply) {
  if (typeof reply !== 'string') return false;
  const questions = reply.match(/[^。！？!?\n]*[？?]/g) || [];
  if (questions.length !== 1) return false;
  const question = questions[0];
  return /(?:要|想|需要|希望)(?:找|请|让)?(?:同行|师傅|别人).{0,12}(?:帮.{0,8}(?:哪|什么)|解决什么|做什么)|(?:用途|目的|交流方式|怎样交流|怎么合作).{0,10}(?:哪|什么|怎样)|(?:指点|请教|提建议|指导|寻求支持).{0,30}(?:一起|共同|联合|联做|承接|代工)|(?:代工|接单|共同|联合).{0,30}(?:意见|请教|指点|建议)/.test(question);
}
function afterScopeReset(prompt) {
  const words=userText(prompt);
  const reset=[...words.matchAll(RESET)].at(-1);
  return reset ? words.slice(reset.index+reset[0].length).replace(/^[\s，,。；;]+/,'') : '';
}
module.exports = {userText, update, apply, confirmedPublicScene, guidance, hasPurposeQuestion, afterScopeReset, QUESTION};
