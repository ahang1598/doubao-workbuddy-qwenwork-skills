"""Keep a voluntary interview distinct from matching individuals to an activity log."""
import csv
import re

from research_forms import channel_boundary


def unknown_outcome(sources):
    for source in sources:
        words = source["quote"]
        if not re.search(r"未采集|未记录|未统计|没有采集", words):
            continue
        for field in next(csv.reader([words]), []):
            label = field.strip()
            if len(label) <= 24 and re.fullmatch(r"(?:实际|最终|最终实际).{1,16}(?:文件|款项|货物|订单|交付|签收)", label):
                return label
    return None


REQUESTS_ID = re.compile(r"(?:报|留|提供|给|带|回填|对上).{0,14}(?:手机号|手机尾号|账号尾号|号尾四位|邮箱|邮件地址)")
UNMEASURED = re.compile(r"(?:很少|少有|几乎没有|少数).{0,14}(?:导出|到手|收到|到账|收货|签收)|"
                        r"(?:真正|实际|最终).{0,15}(?:导出|拿到|收到|到账|收货|签收).{0,15}(?:不多|很少|少数)")


def voluntary_instructions(spec):
    outcome = unknown_outcome(spec["sources"])
    if not outcome or not channel_boundary(spec) or not spec.get("outreach"):
        return spec
    invitation = spec["outreach"]["invitation"]
    if REQUESTS_ID.search(invitation) or UNMEASURED.search(invitation):
        invitation = ("大家好，想请愿意参加的同学讲讲最近一次使用的经历。"
                      f"现有统计没有记录“{outcome}”。当时你想完成什么、操作到了哪一步、后来怎么处理的？"
                      "完成了、没完成或中途换了做法的经历都欢迎。愿意的话可以私聊，只讲过程即可。")
    alternative = "请对方自愿描述最近一次实际操作，按其自述分组；是否属于后台某一账号另记待核。"
    def revise(text, replacement=alternative):
        clauses = re.split(r"(?<=[。！？])", text)
        return "".join(replacement if REQUESTS_ID.search(clause) else clause for clause in clauses)
    outreach = {**spec["outreach"], "invitation": invitation,
                "questions": [revise(question, "你最近那次操作到了哪一步？")
                              for question in spec["outreach"]["questions"]]}
    rows = [{**row, "cells": [row["cells"][0], *(revise(cell) for cell in row["cells"][1:])]}
            for row in spec["rows"]]
    return {**spec, "next": revise(spec["next"]), "rows": rows, "outreach": outreach}
