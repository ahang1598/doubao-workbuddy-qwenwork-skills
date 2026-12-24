"""Locate selected plain-text phrases for escaped inline rendering."""


def emphasis_spans(text, phrases):
    spans=[]
    for phrase in phrases or []:
        if not isinstance(phrase,str) or not phrase:
            continue
        start=text.find(phrase)
        if start>=0:
            spans.append((start,start+len(phrase)))
    result=[]
    for start,end in sorted(set(spans)):
        if result and start<result[-1][1]:
            continue
        result.append((start,end))
    return result
