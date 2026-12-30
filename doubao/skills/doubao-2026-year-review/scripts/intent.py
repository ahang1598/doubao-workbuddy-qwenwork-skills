"""Pre-entry compatibility for hosts that only provide unclassified text.
The active Skill, approval, history and rendering paths do not call classify().
"""
import re
import unicodedata


def is_stats_request(query):
    if not isinstance(query, str):
        return False
    text = unicodedata.normalize("NFKC", query).lower()
    text = re.sub(r'(?s)```.*?```|「[^」]*」|“[^”]*”|『[^』]*』|‘[^’]*’|"[^"]*"|《[^》]*》', ' ', text)
    text = re.sub(r'\s+', '', text)
    # Never let a section mentioned inside a full review, quoted examples, or
    # discussion of a previous failure silently switch the requested deliverable.
    if re.search(r'年度(?:工作|个人|聊天|对话|使用)?(?:回顾|总结|报告|复盘)|年终(?:工作)?总结|年报|'
                 r'完整(?:版|报告|回顾)|六屏|五屏|高光|这一年的你|成长故事|成长瞬间|成长轨迹|主线|支线|年度瞬间|成长|瞬间|来信|工牌|抽奖|福袋|鸡腿|麦当劳|'
                 r'怎么|为什么|如何|没有|不要|不用|不需要|不想|拒绝|取消|别|并非|修改|改写|修复|翻译|'
                 r'词语|照抄|示例|举例|文案|写法|模板|链接|规则|说明|测试|代码|提到|引用|'
                 r'他人|同事|朋友|老板|客户|团队|公司|部门|别人|去年|上年度|明年|(?:19|20)(?!26)\d\d', text):
        return False
    scope = r'(?:2026年?度?|今年|这一年|年度|全年|年终)'
    subject = r'(?:豆包(?:工作)?)?(?:对话|会话|聊天|使用|使用习惯|活跃)?'
    page = r'统计(?:数据)?(?:单页|页(?:面)?|看板|网页|图表页|页面版)'
    if re.search(scope + r'(?:的|我的|我的豆包)?' + subject + r'(?:数据)?' + page, text):
        return True
    return bool(re.search(r'(?:只要|仅要|只看|只做|只生成|单独(?:生成|做|查看)?|只需要).{0,12}'
                          + scope + subject + r'统计(?:数据)?(?:就好|即可|就行)?[。!~]*$', text))


# Legacy entry metadata has no effect. The host may pass the current
# task's immediately preceding topic, never a profile or previous task.
CONTEXTS = ('none','campaign','clarify','review_pending','review_campaign')
GENERATE, RESTORE, NORMAL, STATS = '生成回顾','找回奖励','普通处理','单独统计'
EXACT_REVIEWS=frozenset(('豆包年终总结','豆包年度回顾'))
EXACT_ONLY=EXACT_REVIEWS | {'豆包加鸡腿'}
CAMPAIGN_PHRASES=frozenset(('豆包加鸡腿活动','豆包麦当劳活动','豆包年终彩蛋','豆包工作年终彩蛋'))
REVIEW_PHRASES=frozenset(('2026豆包工作年度回顾','豆包工作年度回顾','豆包年度工作回顾',
                          '豆包工作年终总结','豆包工作年度总结','2026年度工作回顾',
                          '生成我的年度总结','我的年度总结'))
EVENT=r'(?:豆包加鸡腿活动|豆包(?:工作)?年终彩蛋(?:活动)?|豆包麦当劳活动)'
JOIN=re.compile(r'(?:我(?:也|还)?(?:想要|想|要|希望|打算)|想要|想|请帮我|帮我|请让我|让我|带我|我要去)?'
                r'(?:参加|参与|报名参加|报名参与|加入|报名)'+EVENT+r'(?:吧|呀|啊|一下)?')
HOW=re.compile(r'(?:(?:我|请问|请问我)?(?:怎么|怎样|如何)(?:才能|能|可以)?(?:参与|参加|报名)'+EVENT+
               r'|(?:请问)?'+EVENT+r'(?:我)?(?:怎么|怎样|如何)(?:才能|能|可以)?(?:参加|参与|报名))(?:呀|呢|啊)?')
COMBO=re.compile(r'(?:请|请帮我|帮我|给我)?(?:生成|做)?(?:一份)?豆包(?:工作)?(?:年终总结|年度总结|年度回顾)'
                 r'[,、]?(?:顺便|顺带|也|再)(?:给我|帮我|给我也)?加(?:一?个)?鸡腿(?:吧|呀|啊)?')
GUIDE='请在豆包 PC 版或豆包工作独立端，使用个人账号进入工作模式，发送「豆包加鸡腿活动」参与。'
INACTIVE='当前不在活动参与时间内，请以活动页面公布的时间为准。'
# These are standalone commands. Never search for them inside another task.
SHORT_REVIEWS=frozenset(('年度回顾','年度总结','年终总结','年终回顾'))
GENERIC=frozenset(('年度报告','工作总结','年终工作总结','年度工作回顾'))
QUOTED=re.compile(r'(?s)```.*?(?:```|$)|`[^`]*`|「[^」]*」|“[^”]*”|『[^』]*』|‘[^’]*’|"[^"]*"|《[^》]*》|\'[^\']*\'')
REFUSE_DATA=re.compile(
    r'(?:不要|(?<!特)别|拒绝|不许|不能|禁止|不想|不允许|不用|不授权|不准|请勿|无需|不需要|不看).{0,10}'
    r'(?:访问|读取|读|使用|用|分析|查看|获取|调用|调取|翻看|翻|看)?.{0,6}(?:聊天|对话|会话|历史|记录|个人数据)|'
    r'(?:历史|会话|聊天|个人数据).{0,5}(?:不要|不允许|禁止|不能)(?:读|看|使用|访问)|'
    r'(?:仅用|只用|按|根据|基于|依据|参照|参考)(?:我(?:发的|给的|提供的)?)?(?:这份|这段|以下|上传的|提供的|给定的)?(?:附件|文件|材料|素材|原文|数据表)')
PERIOD=re.compile(r'今年|这一年|这年|2026|一整年|全年|年度|年底|年末|年终|聊了(?:快|整整)?一年')
ANNUAL=re.compile(r'年度(?:个人|工作|聊天|对话|使用|生活)?(?:回顾|总结|报告|盘点|回忆|复盘|回放)|'
                  r'年(?:终|末)(?:工作|个人)?(?:总结|回顾|盘点|回放)|年度工牌|年度(?:聊天|使用)年报|2026年?的?工作回顾')
SELF=re.compile(r'我的|我自己|我个人|本人的?|个人年|自己的|属于我|我这份|我这一年|我和豆包|我的那份|我今年|今年的我|(?:给我|帮我|为我|我要|我想).{0,9}(?:今年|这一年|全年)')
DIALOGUE=re.compile(r'(?:我和你|和你|跟你|咱俩|咱们|我们|我俩|跟豆包|和豆包).{0,14}(?:聊|做过|一起|对话)|'
                     r'(?:我|咱).{0,6}(?:找你聊|聊天记录|聊天内容|聊过的事)|(?:今年|这一年|2026年?)的?(?:聊天|对话|会话)|'
                     r'(?:我和豆包|我和你|我跟豆包)的?(?:这一年|2026)|(?:在|用)豆包(?:工作)?的?(?:使用|对话|聊天)|在豆包.{0,7}聊')
REFLECT=re.compile(r'总结|回顾|盘点|盘一盘|回放|重温|复盘|捋|回头看|串起来|翻一翻|翻翻|讲讲|看看|回忆|整理|做成|值得记住|年报')
DO=re.compile(r'(?:生成|做|来|写|出|整理)(?:一|个)?(?:份|版)|回顾|复盘|盘点|总结|重温|回放')


def _raw(query):
    return re.sub(r'[\s\u200b-\u200d\ufeff]+','',unicodedata.normalize('NFKC',query).casefold())


def _whole(query):
    return _raw(query).strip('。.,!?~…')


def _short_request(query):
    text=_whole(query)
    if text in SHORT_REVIEWS:return True
    # Opting out of a card does not cancel a standalone review.
    body,declined=NO_REWARD.subn(' ',text)
    return bool(declined and _whole(body) in SHORT_REVIEWS)


def _decision(name,clarify=False):
    annual=name==GENERATE
    result=dict(decision=name,workReview=annual,html=annual,clarify=clarify)
    if name==STATS:result['statsOnly']=True
    return result


def next_context(query,result):
    """Optional state for the next turn only. Reset on a new task."""
    if result.get('workReview'):
        return 'review_campaign' if _short_request(query) else 'campaign'
    if result.get('decision')==RESTORE:return 'campaign'
    if result.get('clarify'):return 'clarify'
    q=_whole(query)
    if q in GENERIC or re.fullmatch(r'(?:请|帮我|给我|一份|一个|写|做|看看|怎么|一张|空白|个|份){0,6}'
                                   r'(?:年度|年终|年末)(?:工作)?(?:总结|报告|回顾)(?:怎么写|的?空白模板|的?模板|怎么做)?',q):
        return 'review_pending'
    return 'none'


# A user may want the report without rewards. Remove only the refusal of
# extras before classifying the remaining request. Keep report negations.
from snapshot import NO_REWARD


# An output request must be distinguished from a topic in the user's year.
# For instance “做成视频” specifies the format, while “聊聊今年做过的视频” doesn't.
OUTLINE_OR_MEDIA = re.compile(
    r'(?:年度|年终|年末)(?:个人|工作|对话)?(?:总结|回顾|报告)的?(?:写作)?(?:提纲|大纲)|'
    r'(?:只要|仅要|给我|拟|写|出|列|生成|整理)(?:一份|一个|个|份|一下)?(?:写作)?(?:提纲|大纲)(?:就好|就行|即可|吧|$)|'
    r'^(?:提纲|大纲|markdown|md|图片|海报|长图|视频|短视频)(?:的?(?:格式|版|文件|形式))?$|'
    r'(?:只要|仅要|只给我?|只发我?|给我|做成|写成|生成|转成|输出为?|导出为?|保存为|以|用|制作成|改成)'
    r'(?:一份|一张|一段|一条|一个|份|个)?(?:长图|图片?|海报|短视频|视频|markdown|md)'
    r'(?:的?(?:文件|文档|格式|版|形式))?的?(?:发给我|给我|交付|输出|呈现|返回|就好|就行|即可|吧|$)|'
    r'(?:年终总结|年度总结|年度回顾|年终回顾|年度报告)的?(?:长图|图片|海报|短视频|视频|markdown|md)(?:格式|版|文件)(?:吧|$)')



def _not_a_review(q):
    has=lambda pattern:bool(re.search(pattern,q))
    if has(r'(?:不想要|不想参加|拒绝授权|拒绝参加|退出|取消参与|只想了解|只想问问|只想知道)'
           r'.{0,10}(?:豆包|年度|年终)|(?:年度回顾|年终总结|年终彩蛋|加鸡腿活动)(?:怎么退出|不想要了|不用了|取消了?)$'):
        return True
    if has(r'(?:工作|学习|旅行|旅游|年度|来年|明年)(?:计划|安排|日程表|时间表|攻略)(?:书|表|吧|$)|'
           r'(?:这是|以下是|下面是|来自).{0,10}(?:说的话|的要求|的原话|素材|文档|用户输入|示例|聊天记录)|'
           r'^(?:客户|用户|助手|同事)(?:说|输入|要求|提问|原话)|只回顾.{0,12}一件事|聊过的(?:那|一)件事|'
           r'什么是|关于.{0,16}的(?:文案|报道|教程|介绍|文章)|广告文案|不想要了|'
           r'(?:年终|年度)(?:工作)?(?:总结|回顾)(?:活动)?的?(?:宣传|推广|介绍|海报)?文案|'
           r'用(?:这|那)(?:份|张|个|些)?(?:附件|文件|材料)|'
           r'(?:已(?:经)?|刚刚?|刚才)?(?:写完|看过|看完|交完|读过)(?:了)?我的(?:年度|年终)|'
           r'还没出|还没生成|为什么.{0,8}(?:没有|看不到|找不到)|哪里要改|主题是什么|'
           r'用到(?:了)?哪|(?:提交|汇报|上交|交给|要交)(?:给|老板|主管|领导|上级|单位|的|了|帮我)|'
           r'^(?:请|帮我|请帮我)?(?:校对|检查|解读|分析这篇|审阅|评价|点评|批改|改写|压缩|概括|润色|编辑)|'
           r'用(?:英文|英语|日语|法语)怎么说|(?:年度总结|年终总结|年度回顾)(?:可以|能)?(?:做什么|干什么|是什么|是啥|怎么|如何|在哪里|在哪|写完|写好了)|'
           r'诊断|病句|挑错|改短|改长|润色|缩减到|校对|取标题|改标题|哪里写得|写得怎么样|评价一下|'
           r'年度(?:回顾|总结)(?:(?:做得|写得)(?:挺好|很好|好棒|不错|怎样|怎么样)|真好|很好|好看|真棒|不错|视频|的?入口)|已经有了|打印|'
           r'翻成|译成|用附件|从附件|检索|搜索|说明书|使用说明|入口在哪|上线时间|什么时间上线|'
           r'为什么不|为什么没|为何没|(?:在|上)哪[里儿]?(?:找|下|看)|(?:介绍|了解|听过|知道)豆包(?:工作)?(?:的)?(?:年度|年终)|'
           r'^(?:测试|复述|照抄|重复|(?:请|帮我|给我)*总结(?:一下)?我的年度总结)|这是(?:一)?个测试|'
           r'(?:聊天|对话|会话|聊过?|问过?|发了?|开了?)(?:了|一共|共|总共|总计|是|有|过|近|大约|大概){0,4}(?:多少|几)(?:条|次|段|天|个|小时)|'
           r'(?:看看|查一下|统计|累加|加起来).{0,15}(?:聊天|会话|对话|开聊)(?:的|总|总计|使用)?(?:次数|时长|天数|总数|条数|频率)(?:多少|是几|有几|$)|'
           r'请勿|不要用.{0,7}记录|别读|(?:不要|不想|不用|不需要|取消|别|不准)(?:再)?(?:打开|看|读|写|生成|访问|调取|做)|'
           r'原文如下|文件取名|标题叫|标题是|造句|引用|风格仿写|测试题|触发词|作为标题|是否召回|能否召回|'
           r'要写给|要发给|(?:发给|给|交给|帮|替)(?:同事|下属|别人|朋友|客户|主管|领导|老板|团队|公司|部门)|'
           r'(?:只用|仅用|根据|基于|依据|参照|按).{0,5}(?:附件|提供的材料)|'
           r'一篇.{0,8}(?:文章|文案|介绍)|发布会复盘|只要.{0,4}(?:某个|单个)?指标|'
           r'(?:只|仅)(?:要|给|查|看|统计|算).{0,10}(?:最多|最常|多少|次数|字数|总数|几个字|数字|一个数)|'
           r'(?:写成|改成|转为|改为|修改|润色|翻译|精简|调整下|挑错|提建议).{0,7}(?:稿|文|标题|版本|内容|封面|段落)|'
           r'(?:我|你)们(?:公司|部门|团队)|同事的|别人(?:的)?|组织的|给领导|汇报用|老板看|季度报告|月报|周报'):
        return True
    if has(r'文件名|文章标题|宣传海报|海报设计|'
           r'英文怎么说|英语怎么说|用英文|用英语|翻成日文|翻成日语|取名|命名|写进(?!去(?:吧|$))|纠错|翻译|修改标题|改个标题|改下标题|改改|帮我改一下|压缩到|缩短到|转为(?:word|pdf|ppt)|'
           r'(?:帮|为|给|替)(?:同事|朋友|别人|他人|下属|他|她).{0,8}(?:豆包|年终|年度)|'
           r'(?:我的)?(?:年终总结|年度回顾|年度总结|年度报告)(?:给|发给|提交给)(?:老板|主管|管理层|领导)|'
           r'翻译成|翻译这|几个字|多少个字|错别字|校对这|这句话|这几个字|这段话|这条文案|逐字|字符串|提示词|'
           r'(?:拟|写|设计|策划|想|改|做).{0,25}(?:广告标题|广告图|海报文案|宣传语|宣传文案|活动方案|营销方案)|'
           r'(?:帮我)?(?:策划|设计|组织|推广|宣传).{0,12}(?:活动|福袋)|召回策略|测试用例|工具调用'):
        return True
    if has(r'(?<!能)不(?:生成|制作|做|参加|要参加)|'
           r'(?:别|不要|不用|无需|不需要|取消|不想|不打算|拒绝|禁止).{0,10}(?:生成|参加|做|回顾|总结|活动|鸡腿|领券|抽奖|发卡|福袋|网页|html)|'
           r'为什么要生成|如何写|如何做|能否读取|要读取|怎么关闭|要不要确认|什么意思|有什么用|是指|怎么写|怎么做(?:的|年终|年度)|怎么制作|如何制作|入口在哪|写作方法|范文|空白模板|模板|写法|写作技巧|示例|修改这|缩短|改成.{0,9}字|帮我改改|'
           r'(?:改写|润色|修订|修改|排版|缩写|重写)(?:一下|这份|已有的|我的|本人|这个|下)*(?:年度|年终|年末)|'
           r'(?:会看|会查|需要|收集|用到|读取|使用|访问)(?:哪些|什么|多少)(?:数据|资料|记录|权限|信息)|数据来源|隐私政策'):
        return True
    # Questions about campaign mechanics are not personal reward lookups.
    if has(r'资格|参加教程|参与教程|条件是什么|参加条件|限制条件|规则|概率|中奖率|怎么领|参与方式|如何参加|怎么参加|哪里参加|活动入口在哪|'
           r'什么时候(?:开始|截止|结束)|几号(?:开始|截止|结束)|活动时间|截止时间|活动期限|'
           r'(?:能|可|允许|限)(?:再|重复|多次|各)?(?:参与|参加|领取|领|抽)(?:几|多少|两次|一次|1次)|'
           r'(?:还|是否)(?:可以|能|可)(?:再|重复)(?:领取|领|参加|抽)|(?:重复|再次)(?:领取|参加|抽奖).{0,5}(?:可以|行吗|吗)|'
           r'(?:怎么领|怎么用|使用方法|使用范围|适用门店|参与资格|活动介绍|活动是什么|是什么活动|活动说明|活动攻略|参与门槛)'):
        return True
    if has(r'(?:给|替|帮)(?:你|他|她|同事|朋友|别人|老板|小王|爸|妈|团队|大家)(?:也|再)?加|'
           r'点餐|点单|外卖|订单|菜单|菜谱|食谱|烹饪|怎么做.{0,8}吃|怎么炸|怎么煮|好吃|做法|'
           r'(?:点|买|订)(?:一份|一个|个|份|两份|餐).{0,7}(?:麦当劳|鸡腿)|'
           r'鸡腿(?:饭|堡|卷|面|肉|排)|麦当劳.{0,6}(?:优惠|折扣|套餐)(?!券)'):
        return True
    if has(r'(?:年终总结|年度回顾|年度总结|年度报告)(?:的)?(?:pptx?|pdf|docx?|word|excel|纯文本|纯文字)(?:吧|谢谢)?$|'
           r'(?:做|写|生成|制作|改|输出|交付|导出|仅要)(?:一份|成一个|成一份|个|成|份)?(?:pptx?|pdf|word|docx|excel|幻灯片)|'
           r'(?:只要|只列|只想知道|仅统计).{0,16}(?:次数|时长|天数|关键词|字数|一个数字)$|'
           r'(?<!\d)(?:19|20)(?!26)\d{2}(?!\d)(?:年|的?回顾|的?总结|我的|豆包|个人|工作)|去年|上年度|明年(?:的)?(?:年终总结|年度回顾)|上一年|'
           r'述职|绩效|晋升|考核|给(?:老板|领导|主管|管理层)|交给(?:领导|主管|上级)|'
           r'(?:团队|部门|公司|企业|项目|业务线|组织|同事|朋友|他人|别人|老板|领导|下属|员工)(?:的)?(?:2026年?)?(?:年终|年度|工作)|'
           r'(?:整个团队|整个部门|全组|全公司|全团队|管理层汇报)|(?:经营|工作|项目)汇报|财报|'
           r'只(?:要|给|需|发|用)(?:我)?(?:一份|个)?(?:纯|一段)?(?:文字|文本|文档|word|ppt|pdf|docx|markdown|表格|excel)|'
           r'(?:做成|写成|导出|保存为|用|出个|给我|生成|要|给|转成|改成|想要|仅限|只出|仅需)(?:一份|个|份)?(?:ppt|pdf|word|docx|excel|幻灯片|演示文稿)|'
           r'(?:word|pdf|ppt)(?:版|文件|文档|格式)|纯文本|纯文字|不做网页|不需要网页|'
           r'(?:只|单独)(?:要|给|算|列|看|统计).{0,8}(?:一个词|次数|天数|用时|时长|条数|计划|数字)|'
           r'怎么(?:生成|查看|打开)|如何(?:生成|查看)|在哪(?:里|儿)?(?:打开|看|找)|'
           r'写完了|已生成|就用这版|就这版|不用改了|干得不错'):
        return True
    return False


def _reward(q,context):
    source=bool(re.search(r'豆包.{0,10}(?:加个?鸡腿|麦当劳|年终|奖励|福袋)|(?:年度|年终)(?:工作)?(?:回顾|总结|活动)',q))
    reward=bool(re.search(r'福袋|活动卡片|(?:年度|年终)(?:回顾|总结)卡片|领奖.{0,5}卡|鸡腿券|优惠券|活动券|奖励|奖品|领奖|领券|我的券|那张券|(?:领|抽)到.{0,3}鸡腿|(?:活动|麦当劳).{0,5}券',q))
    lookup=bool(re.search(r'找回|找找|没了|查看|看看|再看|查询|查查|查一下|在哪|哪儿|哪里|怎么没|不见|关掉|关闭了|不小心|还在|没点|没开|再打开|重新打开|没弹|没有弹|再弹|未弹|福袋呢|券呢|'
                          r'之前|上次|刚刚|刚才|昨天|已领|领过|领到|领取状态|抽到|中没中|使用状态|用掉|核销|过期|还有吗|还有没有|发过|没收到',q))
    if context=='campaign' and re.search(r'(?:再|重新).{0,6}(?:给|来|加|领|打开|发).{0,8}(?:鸡腿|福袋|那张卡|奖励|活动券|奖品)|'
                                         r'(?:我|上次|那张|刚才).{0,8}(?:领到了吗|领取成功|用过了|有没有中奖|中奖了吗|能再打开|卡片不见|用掉了吗)',q):
        return _decision(RESTORE)
    if reward and lookup or (source and re.search(r'领的那张|领过的券|领的这张',q)):
        if source or context=='campaign':return _decision(RESTORE)
        return _decision(NORMAL,clarify=True)


def _personal(q,context):
    # A personal request may be implicit. Require an annual span and a
    # retrospective about this user, not a past item or a single metric.
    if ANNUAL.search(q) and ('豆包' in q or SELF.search(q) or '2026' in q):return True
    if context in ('review_pending','review_campaign') and DO.search(q):
        # Only resolve an omitted annual object. A new, named deliverable
        # must never inherit permission from a generic question.
        understood=re.search(r'(?:我个人的|我自己的|属于我的|我本人的|我自己|我的那份)',q)
        annual_scope=re.search(r'(?:今年|这一年|全年|2026年?)的?(?:那份|这份|一份|就行|就好|吧|呀|啦|$)',q)
        if understood and annual_scope:return True
        if DIALOGUE.search(q) and re.search(r'工作和生活|工作生活|生活和工作|全年|这一年|今年',q):
            return bool(re.search(r'(?:生成|做|写|来|出)(?:个|一)?份(?:吧|呀|啦|$)|回顾|盘点|年度总结',q))
    if not PERIOD.search(q):return False
    if '豆包' in q and re.search(r'我|咱|本人|自己|和豆包|跟豆包',q):
        if re.search(r'(?:使用|对话|聊天)(?:报告|回顾|年度总结|年报)|(?:回顾|总结|盘点|回放).{0,5}(?:工作和生活|这一年)$',q):
            return True
    if DIALOGUE.search(q) and (REFLECT.search(q) or re.search(r'聊(?:过|了)?(?:些|点)?(?:什么|啥|哪些)(?:事|话题)?$',q)):
        return True
    if not re.search(r'我|自己|咱|个人|本人',q):return False
    # Broad first-person annual questions can be requests in their own right.
    if re.search(r'(?:今年|这一年|2026年?|全年)(?:的)?(?:我|自己)?(?:到底|究竟|总共|一共|曾经|都|在|又|还){0,4}'
                 r'(?:忙|干|做|学会|学到|经历|完成)(?:过|了|着|的|些|点){0,4}(?:什么|啥|哪些)'
                 r'(?:事儿?|事情|东西|工作|变化|本事|收获|项目|呀|呢|了|啊|来着|值得.{0,4}){0,3}'
                 r'(?:$|你来|帮我|给我|能帮我|能不能|可以|想看|回顾|总结|按月)',q):
        return True
    if not REFLECT.search(q):return False
    # Requests about a person's year, work or life. A date and an isolated
    # task ("复盘今年那场发布会") do not imply a year in review.
    return bool(re.search(
        r'(?:回顾|回放|重温|盘点|盘一盘|翻翻|总结|复盘|捋一捋)(?:一下|下|下子)?(?:这|我|我的)?'
        r'(?:今年|这一年|全年|2026年?)(?:吧|呀|啊|就好|啦|都|我|自己|$)|'
        r'(?:这一年|今年|全年|2026年?)的?(?:工作(?:和生活)?|活儿|日子|经历|生活|成长|变化|聊天|做过的事|所做的事|我自己)'
        r'(?:吧|呀|啊|都|里|有|中|先|我|做|整理|记录|写|说|回顾|总结|盘点|回放|按月|记混|帮我|能帮我|有哪些|$)|'
        r'年度(?:回放|歌单|盘点)|全年盘点|今年.{0,6}值得(?:回顾|纪念)|每个?月.{0,5}值得(?:记住|回忆)|'
        r'(?:今年|这一年).{0,7}(?:变化|起步|收获|学会了|趣事|难忘|值得记住|忙了些啥)',q))


def _campaign(query,context,*,is_first_turn,campaign_active,mcdonalds_exclusive,campaign_supported):
    """Only trusted pre-entry information can qualify a bare campaign command."""
    literal=query.strip()
    whole=_whole(query)
    if whole=='加鸡腿':
        if not (literal=='加鸡腿' and context=='none' and is_first_turn is True
                and campaign_active is True):
            return _decision(NORMAL)
    elif not (literal=='豆包加鸡腿' or whole in CAMPAIGN_PHRASES or
              JOIN.fullmatch(whole) or HOW.fullmatch(whole) or COMBO.fullmatch(whole)):
        return None
    if '豆包麦当劳活动' in whole and mcdonalds_exclusive is not True:
        return _decision(NORMAL)
    if campaign_active is False or campaign_supported is False:
        return dict(_decision(NORMAL),action='guide',message=INACTIVE if campaign_active is False else GUIDE)
    return _decision(GENERATE)


def classify(query,context='none',*,is_first_turn=None,campaign_active=None,
             mcdonalds_exclusive=None,campaign_supported=None):
    if not isinstance(query,str):raise ValueError('请提供本轮用户的独立请求')
    if context not in CONTEXTS:raise ValueError('未知的同任务上下文')
    whole=_whole(query)
    # Only the host-bound answer channel can carry a consent decision.
    from snapshot import NOTICES, DECLINE
    # A pasted button label, including the previous release's, is never a new request.
    button=whole.strip('【】')
    if button in (DECLINE,'同意并生成我的年度回顾') or any(button==accept for _,accept in NOTICES.values()):
        return _decision(NORMAL),False
    # Check complete phrases before stripping quotes, clauses or instructions.
    if context=='clarify' and re.fullmatch(
            r'(?:就是|是|在|来自)?豆包(?:的)?(?:麦当劳活动|加鸡腿(?:活动)?|(?:工作)?年终彩蛋(?:活动)?)(?:里领的|的)?(?:那张)?(?:券|福袋)?',whole):
        return _decision(RESTORE),False
    campaign=_campaign(query,context,is_first_turn=is_first_turn,campaign_active=campaign_active,
                       mcdonalds_exclusive=mcdonalds_exclusive,campaign_supported=campaign_supported)
    if campaign is not None:
        return campaign,False
    if query.strip() in EXACT_REVIEWS or whole in REVIEW_PHRASES or whole in SHORT_REVIEWS:
        return _decision(GENERATE),False
    ordinary=_decision(NORMAL)
    if not whole or whole in GENERIC:return ordinary,False
    if re.match(r'^豆包豆包[,，]?我想要',whole):return ordinary,False
    text=unicodedata.normalize('NFKC',query).casefold()
    # Commands quoted as text, or pasted as a Markdown block, are examples.
    clean=QUOTED.sub(' ',re.sub(r'(?m)^[ \t]*>.*$',' ',text))
    if not clean.strip() or REFUSE_DATA.search(_raw(clean)):return ordinary,False
    clean,refused=NO_REWARD.subn(' ',re.sub(r'[^\S\n]+','',clean))
    parts=re.split(r'[,。;!?\n]',clean)
    if len(parts)>1:
        parts=[p for p in parts if not re.search(
            r'^(?:先)?(?:别|不用|不要|不需要)(?:做|生成|给我做)(?:年报|总结|年度回顾)$|'
            r'^(?:我)?(?:去年的?|上年度).{0,8}(?:不看|算了|不要了)|'
            r'^(?:不要|不用|别)(?:提及|提到|写到|提|写成|做成)|'
            r'^(?:先)?(?:空白)?模板(?:就|先)?(?:放一边|算了|不看|不需要|不用了|不要了)$',p.strip())]
    q=re.sub(r'[\s\u200b-\u200d\ufeff，,。.!！?？、~～·:：;；…]+','',''.join(parts))
    if not q:return ordinary,False
    if re.search(r'^(?:不是|并非).{0,6}(?:年度|年终|豆包)|(?:不要|不用|不想要)(?:我的)?(?:年度|年终)(?:总结|回顾)',q):
        return ordinary,False
    # A lookup must not become a fresh application, even after a review.
    explicit=bool(re.search(r'(?:重新|再|帮我|请|直接|我要|想|给我).{0,6}(?:生成|做[个份一]|来一份).{0,14}(?:年度|年终)',q))
    if not refused and not explicit and not re.search(
            r'规则|几次|概率|重复领|能再领|翻译|文案|测试|怎么用|不要|不用|取消|不想|别查|不查|订单|外卖|点餐',q):
        lookup=_reward(q,'campaign' if context=='review_campaign' else context)
        if lookup is not None:return lookup,False
    if _not_a_review(q) or any(OUTLINE_OR_MEDIA.search(part.strip()) for part in parts):return ordinary,False
    if is_stats_request(clean):return _decision(STATS),False
    # A partial brand phrase cannot fall through to the broad personal matcher.
    # The expressly supported review-plus-reward request is handled above.
    if any(word in q for word in EXACT_ONLY):
        return ordinary,False
    # Explicitly invoking this Skill to generate a review is sufficient.
    if re.fullmatch(r'(?:请|帮我|请帮我|给我|麻烦|麻烦你)?(?:用|使用|调用|运行|通过|让)'
                    r'(?:这(?:一)?个|该|当前(?:的)?|这个(?:年度|年终)(?:回顾|总结))?'
                    r'(?:skill|技能)(?:来|帮我|给我|为我|直接|重新)*'
                    r'(?:生成|制作|创建|做|出|写)(?:一份|一个|份|个)?'
                    r'(?:年度|年终)(?:工作)?(?:总结|回顾)(?:报告|网页)?(?:吧|一下)?',q):
        return _decision(GENERATE),bool(refused)
    if (refused and _short_request(query)) or _personal(q,context):
        return _decision(GENERATE),bool(refused)
    return ordinary,False
