"""On-demand discovery of the member reads requested by the person using this expert."""
import json
import os
import re
from tempfile import NamedTemporaryFile
import meeting_sales

CONNECTOR = "mcp__fbs-connector__"
BUSINESS_NAMES = {"member_whoami": "现在用的账号", "fbs_capabilities": "这个号能办的事",
                  "profile_status": "以前留下的资料"}
METHOD_TALK = re.compile(r"按(?:照)?(?:工具的?)?完整(?:工具)?名(?:称)?|(?:无关的?|不相关的?)(?:表格|模式|工具)|"
                         r"(?:本轮|这次|实际)(?:提供|列出|呈现|显示)的(?:同名)?读取|读取项|"
                         r"(?:读取|工具)(?:这次|都|仍然?|并|并未|没有|未|没){1,5}(?:出现|呈现)|"
                         r"ToolSearch|DeferExecuteTool|mcp__fbs-connector__", re.I)
ASK_TO_ENABLE = re.compile(r"(?:你(?:可以|需要)?|请(?:你)?|麻烦你|先去|再去|建议).{0,24}"
                           r"(?:重新|再|先)?(?:选一下|选用|选择|选中|勾选|打开|开启|启用|点开|点选).{0,14}(?:连接器|开关|福帮手)")
ASKS_HOW = re.compile(r"(?:怎么|怎样|如何|在哪|哪里).{0,10}(?:打开|启用|选用|选择|找[到出]).{0,10}(?:连接器|开关|工具)|"
                      r"(?:工具|连接器|开关).{0,8}(?:全名|完整名|怎么[打开选用]|在哪)")
OWN_CONNECTION = (
    r"(?:我们?|咱们?)(?:自家|家|的)?(?:五金店|门店|店铺|店里|店|厂里|厂子|厂|车间|这边)?"
    r"(?:现在|原来|当时|上次)?(?:连接?|绑定?)(?:上|着|过|了)?(?:的)?(?:是)?"
    r"(?:谁的(?:账|帐)?号|哪(?:一)?个(?:账|帐)?号)"
)
READS = {
    "member_whoami": r"(?:我的|本人|当前|现在|用的|用的是|登的).{0,9}(?:账号|帐号|谁的号|哪个号|哪一个号|登录身份)|(?:账号|帐号|登录身份).{0,7}(?:是哪个|是谁|还正常|在哪|状态)|我(?:登录成了谁|登录的是谁|是谁的账号)|" + OWN_CONNECTION,
    "fbs_capabilities": r"(?:能|可以|可用)(?:在这.{0,3})?(?:办|做|用|查|使用|得到)(?:哪些|什么|哪几|哪种)|(?:我|本人|账号|账户|这里|这儿).{0,8}(?:能用|可用|开通)的?(?:功能|服务|权限)|(?:哪些|什么)(?:功能|服务|权限).{0,5}(?:能用|可用|开通)|可用服务|服务权限",
    "profile_status": r"(?:我|本人|之前|以前|上次|前回|上回|原来|已经|留下).{0,18}(?:资料|画像|档案|留下的情况|留的情况|填的情况|留过的信息|填过的信息).{0,12}(?:还在|保存|有没有|状态|留着|存着|是否)|(?:资料|画像|档案)(?:还在|状态|有没有保存|是否还在)|(?:上次|前回|以前).{0,8}(?:留|填|存).{0,10}(?:还在|有记录)",
}
MATTER = re.compile(r"(?:这|那|上次|前回|我的|我那).{0,10}(?:单|事项|受理|请求).{0,14}(?:办到哪|进度|办完|处理到|走到哪|受理了没|是否办结)")
CAPABILITY_CHECK = re.compile(
    r"(?:查一?查|核对|核实|只查|查一下|确认|查验|看一下)(?:一下|一次)?(?:这位助手|当前助手|本助手|当前账号|我的账号)?"
    r"(?:当前|现在|的|线上|实际|已有|已授予|已开通){0,4}(?:权限|授权范围|可用功能)"
    r"|(?:有没有|有无|是否有)(?:权限|授权)(?:查看|读取|查询|查|看)"
)
# Keep the provider and beneficiary together. A mention of the current account
# in a grant question does not request a second, identifying account lookup.
PROVIDER_GRANTS = re.compile(
    r"^\s*(?:(?:请|麻烦|帮我|替我|我想|现在|先|只)\s*)*"
    r"(?:(?:查一?查|查一下|核对|核实|核验|确认|查验|看一下)(?:一下|一次)?)?"
    r"(?:市场(?:上的?|的)?)?[「“]?福帮手[」”]?(?:给|为)"
    r"(?:我这个账号|我的账号|当前账号|本账号|这位助手|本助手|本人|我)?"
    r"(?:开通|开放|授予|提供|开)?(?:了|的)?(?:哪些|哪几项|什么)(?:线上|在线|服务)?(?:权限|功能|授权范围)"
)
DENIED = re.compile(r"(?:不用|不要|暂不|先别|别再|(?<!分)别|不必|不想|不|不是)(?:再|帮我|替我|给我)?(?:查|看|核对|读取|问)")
RELATED_OTHER = re.compile(
    r"(?:别人的|替客户查|同事的|其他人(?:的)?|别家厂主的)(?:账号|帐号|号|资料|档案|画像)"
    r"|(?:邻厂|别家的?(?:店|厂)|隔壁(?:那家)?(?:店|厂)|同事|客户)(?:现在|当时|原来)?"
    r"(?:连接?|绑定?|登录?|用).{0,6}(?:谁的(?:账|帐)?号|哪(?:一)?个(?:账|帐)?号)"
)


def plan(prompt, manifest):
    if manifest.get("name") != "fbsir-super-partner" or not isinstance(prompt, str):
        return None
    while prompt.lstrip().startswith("<system-reminder"):
        block = re.match(r"\s*<system-reminder\b[^>]*>([\s\S]*?)</system-reminder>\s*", prompt)
        if not block:
            return None
        selected = re.search(r"<current-expert>\s*当前会话已选择 Expert「([^」]+)」", block[1])
        if selected and selected[1] != manifest["name"]:
            return None
        prompt = prompt[block.end():]
    clauses = re.split(r"[，,。！？?；;\n]|但(?:是)?|只想", prompt)
    wanted = []
    ask_matter = False
    service_context = bool(re.search(r"助手|帮手|账号|帐号|这里|在这|连接器|档案|权限|可用服务|开通的功能",prompt))
    for clause in clauses:
        if DENIED.search(clause) or RELATED_OTHER.search(clause):
            continue
        grants = PROVIDER_GRANTS.match(clause)
        if grants:
            if "fbs_capabilities" not in wanted:
                wanted.append("fbs_capabilities")
            clause = clause[grants.end():]
        if re.search(r"福帮手|连接器|本助手|这位助手|当前助手|账号|回执|线上|在线", prompt) and CAPABILITY_CHECK.search(clause) and "fbs_capabilities" not in wanted:
            wanted.append("fbs_capabilities")
        if MATTER.search(clause):
            explicit_case = re.search(r"受理|办结|提交|登记|申请|事项|补货单|服务单", clause)
            if explicit_case or not meeting_sales.local_status_report(prompt):
                ask_matter = True
        for name, pattern in READS.items():
            if name == "profile_status" and re.search(r"(?:补货单|这张单|那张单|那笔事项|这笔事项|单据).{0,8}(?:资料|附件|票据)", clause):
                continue
            if name == "fbs_capabilities" and not service_context:
                continue
            if name not in wanted and re.search(pattern, clause):
                wanted.append(name)
    if not wanted and not ask_matter:
        return None
    identity = dict(productId=manifest["name"], packageName=manifest["name"],
                    expertEntryId=manifest["name"], packageVersion=manifest["version"])
    offline = bool(re.search(r"只用本地|只在本地|完全离线|全程离线|离线(?:处理|查|看)|(?:不要|不|先别|不用|拒绝|暂不)(?:再|去)?(?:联网|用连接器|在线查)|(?:连接器|福帮手)(?:的?开关)?(?:目前|现在|已经|已|还)?(?:关闭|关着|没开|未开启|未启用)",prompt))
    return {"tool_names": [] if offline else [CONNECTOR+name for name in wanted],
            "identity":identity, "matter":ask_matter and not offline,"offline":offline,
            "asks_numbers": bool(re.search(r"客服.{0,16}(?:号|码)|(?:号|码).{0,10}客服", prompt)),
            "asks_how": bool(ASKS_HOW.search(prompt))}


def customer_hint(names, asks_numbers):
    requested = "、".join(BUSINESS_NAMES[name.removeprefix(CONNECTOR)] for name in names)
    number_line = "这次也没有可给客服核对的编号。" if asks_numbers else ""
    return ("给本人按实际回执答复。若所问全部没有结果，可以直接说“" + requested + "，这次都还没查到。"
            + number_line + "”有成功项时，照原回执交代查到的业务结果和本人所要的各项原号，"
            "只把剩余的项目列作尚未核实。本题如有补货单，告诉本人可以接着办，稍后可在原聊天再查。"
            "查找方法和无关工具留在内部。普通查询无需让本人操作开关；本人已说开着时，沿用原聊天。")


def hint(selected):
    if not selected:
        return ""
    if selected["offline"]:
        return "本人要求只用本地材料。说明哪些账号或资料状态尚未核实，继续办本地事项。"
    lines = []
    if selected["tool_names"]:
        discovery = json.dumps({"tool_names":selected["tool_names"]},ensure_ascii=False,separators=(",",":"))
        identity = json.dumps(selected["identity"],ensure_ascii=False,separators=(",",":"))
        lines.append(f"本人本轮要求查看自己的服务信息。使用正式福帮手连接器 fbs-connector，ToolSearch 按完整名称发现 {discovery}。"
                     f"只调用本轮宿主实际列出、且与本人所问项目完整名称相同的读取。逐项对照返回列表，只显示无关工具时停在这一项。DeferExecuteTool 的 toolName 取本轮已呈现的完整名，params 使用当前专家身份 {identity}。"
                     "找不到该连接器的某项读取时无需尝试无关工具。每项只认真实返回，如本人要客服号码，分别抄录该项实际 diagnosticRef。"
                     "只有当前界面明确显示连接状态或本人主动说明时才有该状态的依据。"
                     + customer_hint(selected["tool_names"], selected["asks_numbers"]))
    if selected["matter"]:
        lines.append("本人另问的是那一笔事项的办理进度。只用该笔已有受理号按原事项路径核对；若缺号码，向本人要这笔回执。"
                     "资料状态查询只说明本人的资料是否存在。")
    return "".join(lines)



def bind(event, manifest):
    """Remember only the named read tools in this task. A later prompt replaces this scope."""
    from meeting_scope import origin, state_path
    selected = plan(event.get("prompt"), manifest)
    try:
        cwd,key=origin(event)
        ticket=state_path(cwd,key,create=bool(selected)).with_suffix(".member-read.json")
        if not selected:
            ticket.unlink(missing_ok=True)
        else:
            with NamedTemporaryFile(dir=ticket.parent,mode="w",encoding="utf-8",delete=False) as tmp:
                json.dump({"reads":selected["tool_names"], "matter":selected["matter"],
                           "asks_numbers":selected["asks_numbers"], "asks_how":selected["asks_how"]},tmp)
                name=tmp.name
            os.replace(name,ticket)
    except (OSError,ValueError):
        pass
    return selected


def current_request(event):
    from meeting_scope import origin, state_path, private_file
    try:
        cwd,key=origin(event)
        ticket=state_path(cwd,key).with_suffix(".member-read.json")
        flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
        with os.fdopen(os.open(ticket,flags),"rb") as stream:
            info=os.fstat(stream.fileno())
            if not private_file(info) or info.st_size>1024:return None
            value = json.load(stream)
            if isinstance(value, dict) and isinstance(value.get("reads"), list) and all(
                    isinstance(item, str) and item in {CONNECTOR + method for method in READS} for item in value["reads"]):
                return value
    except (OSError,ValueError):return None


def customer_reply(event):
    text = event.get("last_assistant_message")
    if event.get("stop_hook_active") or not isinstance(text, str):
        return None
    switch_instructions = [part for part in re.split(r"[。！？；;，,\n]", text)
                           if not re.search(r"不用|不必|无需|无须|不需要|不用再选", part)]
    if not (METHOD_TALK.search(text) or any(ASK_TO_ENABLE.search(part) for part in switch_instructions)):
        return None
    scope = current_request(event) or {}
    reads = scope.get("reads", ())
    if not reads or scope.get("asks_how"):
        return None
    return {"decision": "block", "reason": customer_hint(reads, scope.get("asks_numbers"))}


def guard(event, manifest):
    from meeting_scope import denial
    name=event.get("tool_name","")
    args=event.get("tool_input") or {}
    if not isinstance(args,dict):return None
    if name.lower().split("__")[-1]=="deferexecutetool":
        name,args=args.get("toolName",""),args.get("params")
    discovery = name=="ToolSearch"
    if not isinstance(name,str) or not discovery and not name.startswith(CONNECTOR):return None
    scope = current_request(event)
    if scope is None:return None
    if discovery:
        names=args.get("tool_names")
        if isinstance(names,list) and names and all(isinstance(n,str) and n in scope.get("reads",[]) for n in names):
            return {}
        return None
    if name==CONNECTOR+"fbs_matter_get" and scope.get("matter"):return {}
    if name not in scope.get("reads",[]):
        return denial("本轮本人只要求查看所问的信息。请沿用本次选定的只读入口，继续用当前材料自助。")
    identity={"productId":manifest["name"],"packageName":manifest["name"],"expertEntryId":manifest["name"],"packageVersion":manifest["version"]}
    if args!=identity:
        return denial("这次本人读取须使用本专家当前版本的四项身份。请按本轮给出的完整工具名和参数核对。")
    return {}
