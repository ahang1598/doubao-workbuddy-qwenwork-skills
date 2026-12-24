"""Find trial publications by registry identifier. Python 3, standard library."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

EUROPE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
NCBI = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def url(base, **params):
    return base + "?" + urlencode(params)


def xml(address):
    req = Request(address, headers={"User-Agent": "MedicalSkill-TrialPublicationLookup/1.0", "Accept": "application/xml"})
    with urlopen(req, timeout=18) as answer:
        return ET.fromstring(answer.read())


def clean(s):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())


def txt(item, path):
    el = item.find(path)
    return clean(" ".join(el.itertext())) if el is not None else ""


def epmc(reg, limit):
    address = url(EUROPE, query='"' + reg + '"', resultType="core", pageSize=limit, format="xml")
    result = []
    for x in xml(address).findall("./resultList/result"):
        if txt(x, "source") != "MED" and not txt(x, "doi"):
            continue
        result.append(dict(title=txt(x, "title"), abstract=txt(x, "abstractText"), year=txt(x, "pubYear"),
                           journal=txt(x, "journalInfo/journal/title"), pmid=txt(x, "pmid"), doi=txt(x, "doi"),
                           kind=txt(x, "pubTypeList"), registry_fields=txt(x, "dataLinksTagsList"),
                           platform="Europe PMC"))
    return result


def pubmed(reg, limit):
    ids = [x.text for x in xml(url(NCBI+"esearch.fcgi", db="pubmed", term='"'+reg+'"', retmax=limit,
                                  sort="relevance")).findall("./IdList/Id") if x.text]
    if not ids:
        return []
    result = []
    for x in xml(url(NCBI+"efetch.fcgi", db="pubmed", id=",".join(ids), retmode="xml")).findall("PubmedArticle"):
        article = x.find("MedlineCitation/Article")
        if article is None:
            continue
        abstract = " ".join((a.get("Label","")+" "+clean(" ".join(a.itertext()))).strip()
                            for a in article.findall("Abstract/AbstractText"))
        result.append(dict(title=txt(article,"ArticleTitle"), abstract=abstract, year=txt(article,"Journal/JournalIssue/PubDate/Year"),
                           journal=txt(article,"Journal/Title"), pmid=txt(x,"MedlineCitation/PMID"),
                           doi=txt(x,"PubmedData/ArticleIdList/ArticleId[@IdType='doi']"), kind=txt(article,"PublicationTypeList"),
                           registry_fields=txt(article,"DataBankList"), platform="PubMed XML"))
    return result


def summarize(record, reg):
    title, abstract = record["title"], record["abstract"]
    primary_words = title.lower()
    if re.search(r"protocol|rationale and design|study design and rationale|statistical analysis plan",primary_words):
        stage = "protocol or design"
    elif re.search(r"systematic review|meta.analysis|secondary analysis|post.hoc|subgroup|pooled analysis|subanalysis",primary_words):
        stage = "review or secondary analysis"
    elif re.search(r"\bresults?\b|95%\s*CI|confidence interval|were (?:random|assign)|were enrolled",abstract,re.I):
        stage = "article reporting observations; compare endpoints"
    else:
        stage = "inspect full text"
    reg_seen = bool(re.search(re.escape(reg), " ".join([title,abstract,record["registry_fields"]]), re.I))
    link = ("https://doi.org/"+record["doi"]) if record["doi"] else ("https://pubmed.ncbi.nlm.nih.gov/"+record["pmid"]+"/")
    return dict(title=title, year=record["year"], journal=record["journal"], pmid=record["pmid"], doi=record["doi"],
                primary_link=link, identifier_visible=reg_seen, reading_cue=stage, abstract=abstract, source=[record["platform"]])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("registry_id")
    cli.add_argument("--limit", type=int, default=40, choices=range(1, 101), metavar="1..100")
    args = cli.parse_args()
    reg=args.registry_id.strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9./_-]{4,55}", reg):
        cli.error("provide one registry identifier")
    errors, records = {}, {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures={fn.__name__:pool.submit(fn,reg,args.limit) for fn in (epmc,pubmed)}
        for source,future in futures.items():
            try:
                hits=future.result()
            except Exception as exc:
                errors[source]=str(exc)
                continue
            for item in hits:
                r=summarize(item,reg)
                key=(r["doi"] or r["pmid"]).lower()
                if not key:
                    continue
                if key not in records:
                    records[key]=r
                else:
                    prior=records[key]
                    prior["source"]+=r["source"]
                    prior["identifier_visible"] |= r["identifier_visible"]
                    if len(r["abstract"])>len(prior["abstract"]):
                        prior["abstract"]=r["abstract"]
    candidates=sorted(records.values(),key=lambda r:(not r["identifier_visible"],
                       not r["reading_cue"].startswith("article reporting"),r["title"]))
    print(json.dumps(dict(registry_id=reg,lookup_date=str(date.today()),records=candidates,errors=errors,
                         pubmed_search=url("https://pubmed.ncbi.nlm.nih.gov/",term=reg),
                         europe_search="https://europepmc.org/search?"+urlencode({"query":reg})),ensure_ascii=False,indent=2))
    return 1 if len(errors)==2 else 0


if __name__=="__main__":
    sys.exit(main())
