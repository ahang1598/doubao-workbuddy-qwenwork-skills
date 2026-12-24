"""Check locally proposed excerpts against whole sentences in the user's current prompt."""
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re


# Store keyed digests and their order only. Whole sentences prevent a clause
# taken out of a negation or a conditional from becoming a confirmed source.
BOUNDARY = re.compile(r"[。！？!?]+[”’」』]*|\.(?=\s|$)|\r?\n+")
MAX_SENTENCES = 192


def sentences(text):
    start = 0
    for end in BOUNDARY.finditer(text):
        sentence = text[start:end.end()].strip()
        if sentence:
            yield sentence
        start = end.end()
    tail = text[start:].strip()
    if tail:
        yield tail


def signature(sentence, key):
    return hmac.new(key, sentence.encode("utf-8"), sha256).hexdigest()


def signatures(prompt, key):
    result = []
    for sentence in sentences(prompt):
        result.append(signature(sentence, key))
        if len(result) >= MAX_SENTENCES:
            break
    return result


def matched(text, key, known):
    proposed = {}
    for sentence in sentences(text):
        digest = signature(sentence, key)
        if digest in known:
            proposed[digest] = sentence
    # Only full sentences individually checked against the source are quoted.
    # Distinct lines preserve gaps in the original and keep citations unambiguous.
    return [proposed.pop(digest) for digest in known if digest in proposed]


def proof_bytes(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def write_proof(root, source, original, kind, confirmed):
    import project_card
    key = project_card._confined(root, "strategy/.desk-method-key").read_bytes()
    if len(key) != 32:
        raise ValueError("本次原单的本地资料校验密钥无法核对。")
    record = {"schema": "paper.inline-source.v1", "kind": kind, "sourceSha256": sha256(source.read_bytes()).hexdigest(),
              "originalSha256": sha256(original.encode()).hexdigest(), "verifiedLines": list(range(1,len(confirmed)+1))}
    record["mac"] = hmac.new(key, proof_bytes(record), sha256).hexdigest()
    encoded = proof_bytes(record)
    target = project_card._confined(root, (source.parent / ".research-source.json").relative_to(root).as_posix())
    if target.exists():
        if target.read_bytes() != encoded:
            raise ValueError("这份原号的来源记录已有更改，请保留原件并核对。")
    else:
        with target.open("xb") as stream:
            stream.write(encoded)


def read_proof(project, source_path, original):
    import project_card
    try:
        root = Path(project).resolve(strict=True)
        file = Path(source_path).resolve(strict=True)
        file.relative_to(root / "method-inputs")
        relative = (file.parent / ".research-source.json").relative_to(root).as_posix()
        path = project_card._confined(root, relative)
        if path.stat().st_size > 8192:
            return {}
        record = json.loads(path.read_bytes())
        mac = record.pop("mac")
        key = project_card._confined(root, "strategy/.desk-method-key").read_bytes()
        if len(key) != 32 or not hmac.compare_digest(hmac.new(key, proof_bytes(record), sha256).hexdigest(), mac):
            return {}
        if (record["schema"] != "paper.inline-source.v1" or record["originalSha256"] != sha256(original.encode()).hexdigest()
                or file.stat().st_size > 1024 * 1024 or record["sourceSha256"] != sha256(file.read_bytes()).hexdigest()):
            return {}
        return record
    except (OSError, TypeError, KeyError, ValueError, AttributeError):
        return {}


def write_source(root, token, operation, proposed):
    import meeting_task_choice as choices
    import project_card
    confirmed = choices.verified_sentences(root, operation, proposed)
    folder = f"method-inputs/{token[:16]}"
    previous = project_card._confined(root, folder + "/现场摘要.md")
    note = project_card._confined(root, folder + "/查询整理说明.md")
    previous.parent.mkdir(exist_ok=True, parents=True)
    if confirmed:
        source = previous
        body = "\n".join(confirmed) + "\n"
        kind = "user_sentences"
    else:
        source = note
        body = "本段为查询时的整理说明，来源原话待核。\n" + proposed + "\n"
        kind = "unconfirmed_summary"
    # Existing projects may have an unlabelled pre-upgrade summary. Do not
    # overwrite a person's notes or turn the historical paraphrase into a quote.
    if previous.is_file() and previous.read_bytes() != body.encode():
        if previous.read_bytes() != (proposed + "\n").encode():
            raise ValueError("原摘要已有手工修改，请保留该版本并核对材料。")
        return previous, {"kind": "previous_summary", "verifiedLines": [],
                          "guidance": "这是原项目保存的摘要。引为用户原话前需另核原件。"}
    if source.is_file():
        if source.read_bytes() != body.encode():
            raise ValueError("原摘要已有手工修改，请保留该版本并核对材料。")
    else:
        with source.open("xb") as output:
            output.write(body.encode())
    write_proof(root, source, operation, kind, confirmed)
    guidance = ("每行都是本轮发问中逐句核对过的完整原话。引用写实际行号；研究目的和建议另写。"
                if confirmed else "这份说明只用来选方法。现场判断需由用户原句或指定原件支持。")
    return source, {"kind": kind, "verifiedLines": [
        {"at": f"L{i}", "quote": value} for i, value in enumerate(confirmed, 1)], "guidance": guidance}
