"""Validate and return optional local writing leads, never fetching messages."""
import argparse
import re
import sys
from pathlib import Path

import checkpoint
from catalog import dump, require, verified_stats
from tracks import compare
from themes import animal_candidates
from moments import hints, local_rows


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--request',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--pair',help='两个在全年目录中的位置，如 3,47')
    a = p.parse_args()
    plan = checkpoint.authorize(a.request, a.work)
    require(plan['scope']=='review','仅在授权本人回顾时辅助写作')
    s = verified_stats(a.work,plan)
    rows = list(local_rows(a.work))
    if a.pair is None:
        out = hints(rows,s)
        out["animalCandidates"]=animal_candidates(rows)
    else:
        require(re.fullmatch(r'[0-9]+,[0-9]+',a.pair),'请传入两个用半角逗号分隔的非负整数')
        out = compare(rows,*map(int,a.pair.split(',')))
    require(checkpoint.authorize(a.request,a.work)==plan, '本次确认已失效')
    return out


if __name__=='__main__':
    try:
        print(dump(main()))
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:
        sys.exit('无法定位本轮线索。'+str(exc))
