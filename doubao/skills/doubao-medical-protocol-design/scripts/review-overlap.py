"""Search for existing reviews across Crossref and Europe PMC before looking up trials."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def fetch(base, args):
    url = base + "?" + urlencode(args)
    with urlopen(Request(url, headers={"User-Agent": "MedicalSkill-ReviewLookup/1.0"}), timeout=18) as r:
        return json.load(r)


def cluster(value):
    terms = [v.strip() for v in value.split("|") if v.strip()]
    if not terms or len(terms) > 5:
        raise argparse.ArgumentTypeError("use one to five synonymous phrases separated by |")
    return terms


def crossref(query, work_type, n):
    params = {"query.bibliographic": query, "rows": n, "select":"title,DOI,type,published,relation"}
    if work_type:
        params["filter"] = "type:" + work_type
    hits = fetch("https://api.crossref.org/works", params)["message"]["items"]
    return [dict(title=(x.get("title") or [""])[0], doi=x.get("DOI",""), category=x.get("type",""),
                 year=(x.get("published",{}).get("date-parts") or [[""]])[0][0],
                 relation=x.get("relation",{})) for x in hits]


def europe(sets, n):
    def clause(terms):
        return "("+" OR ".join('TITLE_ABS:"'+t.replace('"','')+'"' for t in terms)+")"
    query=" AND ".join(clause(s) for s in sets)+" AND (TITLE_ABS:review OR TITLE_ABS:meta-analysis OR PUB_TYPE:review)"
    hits=fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search",dict(query=query,format="json",pageSize=n))["resultList"]["result"]
    return [dict(title=x.get("title",""),doi=x.get("doi",""),pmid=x.get("pmid",""),category=x.get("pubType","indexed record"),
                 year=x.get("pubYear",""),relation={}) for x in hits]


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("population","intervention","outcome"):
        cli.add_argument("--"+key,type=cluster,required=True,help="representative term | broader title synonym | other synonyms")
    cli.add_argument("--limit",type=int,default=8,choices=range(1,21),metavar="1..20")
    arg=cli.parse_args()
    sets=[arg.population,arg.intervention,arg.outcome]
    # One literal cross-concept query and one that swaps in broader title wording.
    literal=" ".join(s[0] for s in sets)+" systematic review meta-analysis"
    broad=" ".join([arg.population[0],arg.intervention[0],arg.outcome[min(1,len(arg.outcome)-1)]])+" systematic review meta-analysis"
    tasks={}
    for q in dict.fromkeys([literal,broad]):
        for kind in ("posted-content","journal-article"):
            tasks["Crossref "+kind+": "+q]=(crossref,(q,kind,arg.limit))
    tasks["Europe PMC"]=(europe,(sets,arg.limit))
    records,errors={},{}
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs={label:pool.submit(fn,*args) for label,(fn,args) in tasks.items()}
        for name,job in jobs.items():
            try:
                rows=job.result()
            except Exception as exc:
                errors[name]=str(exc)
                continue
            for hit in rows:
                title=hit["title"].strip()
                if not title: continue
                key=(hit['doi'] or title).lower()
                if key in records:
                    records[key]["indexes"].append(name)
                    continue
                norm=title.lower()
                hit["title_groups"]=sum(any(t.lower() in norm for t in s) for s in sets)
                hit["review_in_title"]=bool(re.search(r"meta.analysis|systematic review|umbrella review|evidence synthesis|scoping review",norm))
                hit["url"]="https://doi.org/"+hit["doi"] if hit["doi"] else "https://pubmed.ncbi.nlm.nih.gov/"+hit.get("pmid","")+"/" if hit.get("pmid") else ""
                hit["indexes"]=[name]
                records[key]=hit
    ordered=sorted(records.values(),key=lambda r:(-int(r["review_in_title"]),-r["title_groups"],r["title"]))
    print(json.dumps(dict(query_concepts=sets,query_sources=list(tasks),candidates=ordered,errors=errors),ensure_ascii=False,indent=2))
    return int(len(errors)==len(tasks))


if __name__=="__main__":
    raise SystemExit(main())
