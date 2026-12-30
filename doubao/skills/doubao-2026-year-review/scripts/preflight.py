"""Check the authorized directory snapshot and validate the draft before binding."""
import re
import unicodedata

import checkpoint
from catalog import require, verified_stats

PRIVATE = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|mailto:|file:/|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
    r"[a-z0-9-]+\.(?:com|cn|net|org|io|link|app|edu|gov|co|me|ai|xyz|cloud|dev)(?![a-z0-9])|"
    r"[a-z]:[\\/]|\\\\|(?:/|~/)(?:Users|home|private|tmp|var|mnt|data|Volumes|storage)/|"
    r"~[/\\]|(?:^|[\s：:“（(])(?:[/~]|\.\.?/)[^/\s]+/|"
    r"(?:电话|手机号码?|住址|地址|姓名|邮箱|工号|微信号?|用户昵称)\s*[:=]\s*[^，。]|"
    r"(?<!\d)1[3-9]\d[- ]?\d{4}[- ]?\d{4}(?!\d)|\d{12,}|[a-z0-9_-]{26,}|"
    r"(?:会话|用户|设备|聊天|日志|客户)\s*id|身份证|银行卡号|账号密码|家庭住址|"
    r"(?:验证码|密码|密钥|令牌|token|secret|api[ _-]?key)\s*[:=]|"
    r"人事档案|离职|实习经历|招聘|薪资|薪酬|工资条|病历|确诊|体检报告|家庭成员|同事评价|绩效评语|"
    r"客户(?:名称|名单|资料|信息|号码)|商业机密|内部机密|未公开(?:策略|指标|数据))", re.I)
INVALID = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069"
                     r"\ud800-\udfff\ufeff]|\{\{[A-Z_]+\}\}|__REVIEW_(?:ID|JSON)__")
INTERNAL = re.compile(
    r"编号|目录|新开对话|发起|触发|样本|工作流|会话|用户|峰值|提取标题|原始标题|时间戳|"
    r"目录核算|取材过程|校验脚本|统计口径|对话条目|conversation_id|created_at",re.I)
# Common subjects such as a book's contents or a product's user experience
# are not descriptions of our data source. Never mask a privacy check.
EVERYDAY = re.compile(
    r"(?:图书|书籍|书本|课本|教材|书稿|书中|图册|章节|论文|文件夹|文件|产品|商品|课程|菜单|文档|报告)(?:的)?目录|"
    r"目录(?=页|排版|层级|样式|字号|页码|标题|索引|做得|排得|看起来)|"
    r"(?:整理|制作|设计|绘制|自动生成|更新|编辑|插入|调整|生成|编写)(?:一份|一个)?目录(?!核算|提取|记录|数据)|"
    r"用户(?=体验|研究|反馈|调研|需求|手册|测试|指南|访谈|界面)|"
    r"发起(?=活动|投票|接龙|会议|邀请|挑战)|触发(?=动画|特效|器|按钮|事件)|"
    r"样本(?=量|方差|均值|分布)|工作流(?=程)")
UNSUITABLE = re.compile(
    r"祈福|星座|宗教|占卜|医疗|做过(?!(?:年(?!度|终|报)|节|冬|渡页|渡句|渡动画|场动画|程图))|练过|上传了|改完了")


def plain(s):
    return re.sub(r"\s+","",s)


def check_line(line, name, check):
    text = unicodedata.normalize('NFKC',line)
    check(not PRIVATE.search(text) and not INVALID.search(text), name+"含敏感信息或无效字符，请换用可公开的细节")
    words = plain(text)
    check(';' not in words, name+"请去掉分号")
    check(not INTERNAL.search(EVERYDAY.sub(" ",words)), name+"请将内部用语换成日常说法")
    check(not UNSUITABLE.search(words), name+"请避开敏感话题和未经证实的动作")
    check(not re.search(r"[〔〕\[\]<>@]|[a-zA-Z0-9]{13,}",text)
          and not any(mark in text for mark in ('**', '\x60', '《占位》', '___')),
          name+"请用纯文本，不含占位符、标记或过长的连续字符")


def approved_input(request, work, stats_only):
    plan = checkpoint.authorize(request, work)
    require(stats_only == (plan['scope'] == 'statistics'), '输出与本轮授权范围不一致')
    stats = verified_stats(work, plan)
    if stats_only:
        return plan, stats, None
    draft = work / 'draft.txt'
    require(not draft.is_symlink() and draft.is_file(), '本轮缺少有效的 draft.txt')
    require(draft.stat().st_size <= 16384, '草稿过长')
    return plan, stats, draft.read_text(encoding='utf-8-sig')
