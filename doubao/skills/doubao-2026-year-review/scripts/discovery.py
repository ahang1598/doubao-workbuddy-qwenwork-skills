"""Start this authorized annual listing once. Native results need no trace."""
import argparse
from pathlib import Path
import sys

import pages
from catalog import dump


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--request',type=Path,required=True)
    p.add_argument('--begin',action='store_true',required=True)
    p.add_argument('--current-key')
    a=p.parse_args()
    return pages.begin(a.request,a.current_key)


if __name__=='__main__':
    try:
        print(dump(main()))
    except (ValueError,OSError,KeyError,TypeError,RecursionError) as exc:
        sys.exit('未启动目录。'+str(exc))
