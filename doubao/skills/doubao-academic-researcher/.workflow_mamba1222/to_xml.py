import re
from pathlib import Path

WF = Path(".workflow_mamba1222")
body = (WF / "report_body.md").read_text(encoding="utf-8")
draft = (WF / "review_draft.md").read_text(encoding="utf-8").strip()
wb = (WF / "figures" / "logic_graph.whiteboard.xml").read_text(encoding="utf-8").strip()

body = body.replace("{{REVIEW_DRAFT}}", draft)
body = body.replace("{{WHITEBOARD}}", wb)


def esc(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return t


def inline(t: str) -> str:
    t = esc(t)

    def link(m):
        label, url = m.group(1), m.group(2)
        return '<a href="%s">%s</a>' % (url, label)

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    return t


lines = body.split("\n")
out = []
i = 0
while i < len(lines):
    line = lines[i]
    s = line.strip()
    if not s:
        i += 1
        continue
    if s.startswith("<whiteboard"):
        block = [line]
        while "</whiteboard>" not in block[-1]:
            i += 1
            block.append(lines[i])
        out.append("\n".join(block))
        i += 1
        continue
    if s.startswith("# "):
        out.append("<title>%s</title>" % inline(s[2:]))
    elif s.startswith("## "):
        out.append("<h1>%s</h1>" % inline(s[3:]))
    elif s.startswith("### "):
        out.append("<h2>%s</h2>" % inline(s[4:]))
    elif s.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        header = rows[0]
        data = [r for r in rows[1:] if not re.match(r"^[-: ]+$", "".join(r))]
        tbl = ["<table>", "<thead><tr>"]
        for c in header:
            tbl.append("<th><p>%s</p></th>" % inline(c))
        tbl.append("</tr></thead>")
        tbl.append("<tbody>")
        for r in data:
            tbl.append("<tr>")
            for c in r:
                tbl.append("<td><p>%s</p></td>" % inline(c))
            tbl.append("</tr>")
        tbl.append("</tbody></table>")
        out.append("".join(tbl))
        continue
    elif s.startswith("> "):
        out.append("<p>%s</p>" % inline(s[2:]))
    elif re.match(r"^\d+\.\s", s):
        items = []
        while i < len(lines):
            cur = lines[i]
            cs = cur.strip()
            if re.match(r"^\d+\.\s", cs):
                items.append(inline(re.sub(r"^\d+\.\s+", "", cs)))
            elif cs and cur.startswith(("   ", "\t")):
                items[-1] += "<br/>" + inline(cs)
            else:
                break
            i += 1
        out.append("<ol>" + "".join("<li>%s</li>" % it for it in items) + "</ol>")
        continue
    elif s.startswith("- "):
        items = []
        while i < len(lines) and lines[i].strip().startswith("- "):
            items.append(inline(lines[i].strip()[2:]))
            i += 1
        out.append("<ul>" + "".join("<li>%s</li>" % it for it in items) + "</ul>")
        continue
    else:
        out.append("<p>%s</p>" % inline(s))
    i += 1

xml = "\n".join(out)
(WF / "report_doc.xml").write_text(xml, encoding="utf-8")
print("chars:", len(xml), "blocks:", len(out))
print(xml[:600])
