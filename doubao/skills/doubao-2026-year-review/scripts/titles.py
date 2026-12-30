"""Locate narrow insertions between adjacent directory titles."""
import re


def inserted(a, b):
    """One contiguous insertion is a lead. It does not establish a follow-up."""
    n = len(b)-len(a)
    if len(a)<2 or not 1<=n<=6:
        return 0
    start = next((j for j in range(len(a)) if a[j]!=b[j]),len(a))
    if a[start:]==b[start+n:] and re.fullmatch(r'[\u3400-\u9fff]+', b[start:start+n]):
        return n
    return 0
