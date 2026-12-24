"""Methods usable with files already supplied by the researcher."""
from datetime import datetime, timezone
import json
from pathlib import Path


CATALOG = Path(__file__).resolve().parents[1] / "references" / "file-methods.json"


def guide(track, *, now=None):
    catalog = json.loads(CATALOG.read_bytes())
    item = catalog["methods"].get(track)
    if item is None:
        item = next((method for method in catalog["methods"].values() if method["id"] == track), None)
    now = now or datetime.now(timezone.utc)
    if not item:
        return {"state": "no_match", "message": "这个研究方向还没有随包方法。可以先登记问题、材料与待验证事实。"}
    status = item["status"]
    if not (datetime.fromisoformat(catalog["valid_from"]) <= now < datetime.fromisoformat(catalog["valid_until"])):
        status = "outside_validity"
    result = {"state": status, "id": item["id"], "name": item["name"], "goal": item["goal"],
              "revision": catalog["revision"], "source": catalog["source"], "valid_until": catalog["valid_until"]}
    if status == "active":
        result.update(applies=item["applies"], steps=item["steps"])
    else:
        result["message"] = "这版方法已暂停或超出有效期，请先整理原件和待核问题。"
    return result
