"""Anonymous HTTP adapters for literature, clinical, regulatory, and PGx evidence.

All I/O is delegated to the bounded ``runtime.Client`` supplied by the caller. This module never reads
credentials, environment variables, local data files, or full-text/PDF bytes.
"""

from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import json
import re
from urllib.parse import quote, urlencode, urlsplit
import xml.etree.ElementTree as ET

try:
    from runtime import QueryError
except ImportError:  # Makes the adapter independently importable in unit tests.
    class QueryError(ValueError):
        def __init__(self, code, message, http_status=None):
            super().__init__(message)
            self.code, self.http_status = code, http_status


def _operation(description, params, required, example):
    return {
        "description": description,
        "params": params,
        "required": required,
        "example": example,
    }


SOURCES = {
    "pubmed": {
        "hosts": ["eutils.ncbi.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Search PubMed and return citation metadata; abstracts/full text are not fetched.",
                {"query": "string", "limit": "integer", "offset": "integer"},
                ["query"],
                {"query": "BRCA1 PARP inhibitor", "limit": 3, "offset": 0},
            )
        },
    },
    "ncbi-e-utilities": {
        "hosts": ["eutils.ncbi.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Run a bounded ESearch against a supported Entrez database and return identifiers.",
                {"database": "string", "query": "string", "limit": "integer", "offset": "integer"},
                ["database", "query"],
                {"database": "gene", "query": "BRCA1[gene] AND human[organism]", "limit": 3, "offset": 0},
            )
        },
    },
    "ncbi-id-converter": {
        "hosts": ["pmc.ncbi.nlm.nih.gov"],
        "operations": {
            "convert": _operation(
                "Convert a bounded homogeneous list of PMID, PMCID, or DOI identifiers.",
                {"id_type": "string", "ids": "array"},
                ["id_type", "ids"],
                {"id_type": "pmcid", "ids": ["PMC3401969"]},
            )
        },
    },
    "pmc-oa": {
        "hosts": ["pmc-oa-opendata.s3.amazonaws.com"],
        "operations": {
            "metadata": _operation(
                "Resolve PMC Open Access package metadata and legal object links without downloading article files.",
                {"pmcid": "string"},
                ["pmcid"],
                {"pmcid": "PMC9984800"},
            )
        },
    },
    "pubtator3": {
        "hosts": ["www.ncbi.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Search PubTator3 article metadata; annotations/full text are not exported.",
                {"query": "string", "page": "integer", "limit": "integer"},
                ["query"],
                {"query": "BRCA1", "page": 1, "limit": 3},
            )
        },
    },
    "europe-pmc": {
        "hosts": ["www.ebi.ac.uk"],
        "operations": {
            "search": _operation(
                "Search Europe PMC metadata; set abstract_limit explicitly to request bounded abstracts.",
                {"query": "string", "page": "integer", "limit": "integer", "abstract_limit": "integer"},
                ["query"],
                {"query": "BRCA1 PARP inhibitor", "page": 1, "limit": 3, "abstract_limit": 0},
            )
        },
    },
    "litsense2": {
        "hosts": ["www.ncbi.nlm.nih.gov"],
        "operations": {
            "search_sentences": _operation(
                "Search LitSense2 sentence-level passages with local bounded pagination.",
                {"query": "string", "limit": "integer", "offset": "integer"},
                ["query"],
                {"query": "BRCA1 PARP inhibitor", "limit": 3, "offset": 0},
            )
        },
    },
    "clinicaltrials-gov": {
        "hosts": ["clinicaltrials.gov"],
        "operations": {
            "search": _operation(
                "Search ClinicalTrials.gov registration records with optional exact study/intervention/site-country filters, structured-condition inclusion/exclusion terms, and its opaque next-page token.",
                {
                    "query": "string", "condition": "string", "intervention": "string",
                    "location": "string", "location_country": "string", "status": "string",
                    "study_type": "string", "intervention_type": "string",
                    "condition_terms_any": "array", "exclude_condition_terms_any": "array",
                    "cursor": "string", "limit": "integer",
                },
                [],
                {
                    "condition": "non-small cell lung cancer", "location_country": "China",
                    "status": "RECRUITING", "study_type": "INTERVENTIONAL",
                    "intervention_type": "DRUG", "limit": 3,
                },
            ),
            "get": _operation(
                "Get bounded core registration metadata for one validated NCT identifier.",
                {"nct_id": "string"},
                ["nct_id"],
                {"nct_id": "NCT03012321"},
            ),
        },
    },
    "dailymed": {
        "hosts": ["dailymed.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Search DailyMed drug labels by generic or brand name.",
                {"drug_name": "string", "name_type": "string", "page": "integer", "limit": "integer"},
                ["drug_name"],
                {"drug_name": "olaparib", "name_type": "both", "page": 1, "limit": 3},
            ),
            "get": _operation(
                "Get one DailyMed Structured Product Label and its substantive label sections by SET ID.",
                {"setid": "string"},
                ["setid"],
                {"setid": "741ff3e3-dc1a-45a6-84e5-2481b27131aa"},
            ),
        },
    },
    "rxnorm": {
        "hosts": ["rxnav.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Resolve an exact or normalized English drug name to current RxNorm concept identifiers.",
                {"name": "string", "limit": "integer"},
                ["name"],
                {"name": "olaparib", "limit": 5},
            ),
            "products": _operation(
                "List active clinical and branded RxNorm drug products related to an English drug name.",
                {"name": "string", "limit": "integer"},
                ["name"],
                {"name": "olaparib", "limit": 5},
            ),
            "get": _operation(
                "Get one RxNorm concept and its currently associated US National Drug Codes.",
                {"rxcui": "string"},
                ["rxcui"],
                {"rxcui": "1597582"},
            ),
        },
    },
    "openfda": {
        "hosts": ["api.fda.gov"],
        "operations": {
            "search": _operation(
                "Search one allowlisted openFDA drug/device dataset without an API key.",
                {"dataset": "string", "query": "string", "limit": "integer", "offset": "integer"},
                ["dataset", "query"],
                {"dataset": "drug-label", "query": "openfda.generic_name:olaparib", "limit": 3, "offset": 0},
            ),
            "drug_label_and_events": _operation(
                "Search openFDA drug labels and adverse-event reports for one English generic drug name, returning separately accounted result classes.",
                {"drug_name": "string", "limit": "integer", "label_offset": "integer", "event_offset": "integer"},
                ["drug_name"],
                {"drug_name": "olaparib", "limit": 3, "label_offset": 0, "event_offset": 0},
            ),
        },
    },
    "fda-orphan-designations": {
        "hosts": ["www.accessdata.fda.gov"],
        "operations": {
            "search": _operation(
                "Search FDA orphan designations by exact generic/trade name; designation is not treated as approval.",
                {"drug_name": "string"},
                ["drug_name"],
                {"drug_name": "olaparib"},
            )
        },
    },
    "medlineplus": {
        "hosts": ["wsearch.nlm.nih.gov"],
        "operations": {
            "search": _operation(
                "Search MedlinePlus health topics with an optional bounded summary excerpt.",
                {"query": "string", "limit": "integer", "summary_limit": "integer"},
                ["query"],
                {"query": "breast cancer", "limit": 3, "summary_limit": 300},
            )
        },
    },
    "nih-reporter": {
        "hosts": ["api.reporter.nih.gov"],
        "operations": {
            "search_projects": _operation(
                "Search NIH RePORTER project title/abstract fields and return bounded grant metadata.",
                {"query": "string", "fiscal_years": "integer_array", "limit": "integer", "offset": "integer"},
                ["query"],
                {"query": "breast cancer", "limit": 3, "offset": 0},
            )
        },
    },
    "figshare": {
        "hosts": ["api.figshare.com"],
        "operations": {
            "search_articles": _operation(
                "Search public Figshare article metadata; files are not downloaded.",
                {"query": "string", "limit": "integer"},
                ["query"],
                {"query": "BRCA1 supplementary data", "limit": 3},
            )
        },
    },
    "cpic": {
        "hosts": ["api.cpicpgx.org"],
        "operations": {
            "query": _operation(
                "Use recommendations_by_gene or recommendations_by_drug for phenotype/context-specific recommendation text and strength; pairs_by_gene/pairs_by_drug return pair metadata only. Other views: guidelines_by_gene, frequencies_by_gene. Preserve the exact gene-drug pairing within returned records.",
                {"view": "string", "term": "string", "limit": "integer", "offset": "integer"},
                ["view", "term"],
                {"view": "recommendations_by_drug", "term": "clopidogrel", "limit": 10, "offset": 0},
            ),
            "pair": _operation(
                "Resolve one exact CPIC gene-drug pair and its pair-level ratings/links. Does not return phenotype-specific guideline recommendations; use query with a recommendations_by_gene/drug view when those are requested.",
                {"gene": "string", "drug": "string", "limit": "integer", "offset": "integer"},
                ["gene", "drug"],
                {"gene": "CYP2C19", "drug": "clopidogrel", "limit": 10, "offset": 0},
            ),
        },
    },
    "pharmgkb": {
        "hosts": ["api.clinpgx.org"],
        "operations": {
            "annotations": _operation(
                "Query one PharmGKB annotation class through the public ClinPGx API.",
                {
                    "target_type": "string", "term": "string", "kind": "string",
                    "paired_gene": "string", "paired_drug": "string",
                    "limit": "integer", "offset": "integer",
                },
                ["target_type", "term", "kind"],
                {"target_type": "gene", "term": "CYP2D6", "kind": "clinical", "limit": 3, "offset": 0},
            )
        },
    },
}


_ENTREZ_DATABASES = {
    "pubmed", "pmc", "gene", "clinvar", "snp", "nucleotide", "protein", "mesh",
}
_OPENFDA_DATASETS = {
    "drug-event": ("drug/event.json", None),
    "drug-label": ("drug/label.json", None),
    "drug-drugsfda": ("drug/drugsfda.json", None),
    "drug-enforcement": ("drug/enforcement.json", "recall_initiation_date:desc"),
    "drug-shortages": ("drug/shortages.json", "update_date:desc"),
    "device-510k": ("device/510k.json", None),
    "device-pma": ("device/pma.json", None),
    "device-event": ("device/event.json", "date_received:desc"),
}
_OPENFDA_DATASET_PAGES = {
    "drug-event": "https://open.fda.gov/apis/drug/event/",
    "drug-label": "https://open.fda.gov/apis/drug/label/",
    "drug-drugsfda": "https://open.fda.gov/apis/drug/drugsfda/",
    "drug-enforcement": "https://open.fda.gov/apis/drug/enforcement/",
    "drug-shortages": "https://open.fda.gov/apis/drug/drugshortages/",
    "device-510k": "https://open.fda.gov/apis/device/510k/",
    "device-pma": "https://open.fda.gov/apis/device/pma/",
    "device-event": "https://open.fda.gov/apis/device/event/",
}
_CTGOV_SEARCH_FIELDS = (
    "NCTId,BriefTitle,OverallStatus,Phase,StudyType,Condition,InterventionType,InterventionName,"
    "LeadSponsorName,EnrollmentCount,BriefSummary,StartDate,CompletionDate,MinimumAge,MaximumAge,"
    "LastUpdatePostDate,LocationFacility,LocationCity,LocationState,LocationZip,LocationCountry,LocationGeoPoint"
)
_CTGOV_GET_FIELDS = (
    _CTGOV_SEARCH_FIELDS
    + ",OfficialTitle,PrimaryOutcomeMeasure,PrimaryOutcomeDescription,PrimaryOutcomeTimeFrame,"
    "EligibilityCriteria,HealthyVolunteers"
)
_CTGOV_STUDY_TYPES = {"INTERVENTIONAL", "OBSERVATIONAL", "EXPANDED_ACCESS"}
_CTGOV_INTERVENTION_TYPES = {
    "BEHAVIORAL", "BIOLOGICAL", "COMBINATION_PRODUCT", "DEVICE",
    "DIAGNOSTIC_TEST", "DIETARY_SUPPLEMENT", "DRUG", "GENETIC",
    "PROCEDURE", "RADIATION", "OTHER",
}
_FDA_ORPHAN_HEADERS = [
    "Generic Name", "Trade Name", "Date Designated", "Orphan Designation",
    "Orphan Designation Status", "Date Designation Withdrawn or Revoked",
    "FDA Orphan Approval Status", "Approved Labeled Indication", "Marketing Approval Date",
    "Exclusivity End Date", "Exclusivity Protected Indication * (Shown on labeling)",
    "Sponsor Company", "Sponsor Address 1", "Sponsor Address 2", "Sponsor City",
    "Sponsor State", "Sponsor Zip", "Sponsor Country", "CF Grid Key",
]
_FDA_ORPHAN_EXCLUSIVITY_HEADERS = {
    "Exclusivity Protected Indication * (Shown on labeling)",
    "Exclusivity Protected Indication * (Shown for approvals from Jan. 1, 2013, to the present)",
}
_PGX_WARNING = (
    "CPIC/PharmGKB pharmacogenomic evidence is clinical guidance, not an NMPA marketing "
    "approval or a statement of approval status in China."
)
_CPIC_PAIRS_QUERY_ENTRY = "https://www.clinpgx.org/cpic/pairs"
_CPIC_PAIR_WARNING = (
    "CPIC pair ratings (cpiclevel) and ClinPGx evidence levels are not recommendation strength. "
    "For guideline advice, query recommendations_by_gene/drug and verify phenotype, clinical context, "
    "recommendation text, strength and version. Search the original guideline if required content is missing."
)
_ANNOTATION_SOURCE_IDENTITIES = {
    "HCSC": ("Health Canada / Santé Canada", "Canada"),
    "FDA": ("U.S. Food and Drug Administration", "United States"),
    "EMA": ("European Medicines Agency", "European Union"),
    "PMDA": ("Pharmaceuticals and Medical Devices Agency", "Japan"),
    "SWISSMEDIC": ("Swiss Agency for Therapeutic Products", "Switzerland"),
    "CPIC": ("Clinical Pharmacogenetics Implementation Consortium", "International"),
    "DPWG": ("Dutch Pharmacogenetics Working Group", "Netherlands"),
    "RNPGX": ("French National Network of Pharmacogenetics", "France"),
    "AHA": ("American Heart Association", "United States"),
}
_DAILYMED_NAME_TYPES = {"generic": "generic", "g": "generic", "brand": "brand", "b": "brand", "both": "both"}
_DAILYMED_SETID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_RXCUI = re.compile(r"^[0-9]{1,12}$")


def _fail(message, code="invalid_request"):
    raise QueryError(code, message)


def _result(records, total=None, next_cursor=None, warnings=None, provenance=None):
    out = {"records": records, "warnings": list(warnings or [])}
    if total is not None:
        out["total"] = total
    if next_cursor is not None:
        out["next_cursor"] = next_cursor
    if provenance:
        out["upstream_provenance"] = provenance
    return out


def _text(params, name, maximum=4096, required=True):
    value = params.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, str):
        _fail("%s must be a string." % name)
    value = value.strip()
    if not value:
        if required:
            _fail("%s is required." % name)
        return None
    if len(value) > maximum or any(ord(ch) < 32 and ch not in "\t\n" for ch in value):
        _fail("%s is too long or contains control characters." % name)
    return value


def _integer(params, name, default, minimum, maximum):
    value = params.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int):
        _fail("%s must be an integer." % name)
    if value < minimum or value > maximum:
        _fail("%s must be between %s and %s." % (name, minimum, maximum))
    return value


def _records_list(value, field, source):
    if not isinstance(value, dict) or not isinstance(value.get(field), list):
        _fail("%s returned an unexpected %s response." % (source, field), "schema_error")
    return value[field]


def _clean_space(value):
    return " ".join(str(value or "").replace("\xa0", " ").split())


def _pubmed_date_precision(value):
    """Describe only the precision PubMed actually displays for a citation date."""
    value = _clean_space(value)
    if not value:
        return "unknown"
    if re.fullmatch(r"[12][0-9]{3}", value):
        return "year"
    if re.fullmatch(r"[12][0-9]{3}[-/][01][0-9]", value):
        return "month"
    if re.match(r"^[12][0-9]{3}[-/][01][0-9][-/][0-3][0-9](?:\b|T)", value):
        return "day"
    months = r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    if re.search(r"\b(?:%s)\b\s+[0-3]?[0-9]\b" % months, value, re.IGNORECASE):
        return "day"
    if re.search(r"\b(?:%s)\b" % months, value, re.IGNORECASE):
        return "month"
    return "as_reported"


def _truncate(value, limit, warnings, label):
    if not isinstance(value, str):
        return value
    value = value.strip()
    if limit <= 0:
        return None
    if len(value) <= limit:
        return value
    warning = "%s text was truncated to %d characters." % (label, limit)
    if warning not in warnings:
        warnings.append(warning)
    return value[:limit] + "…"


def _author_names(value):
    """Normalize provider-specific author objects without retaining affiliations."""
    if isinstance(value, str):
        # Europe PMC's lite result uses a comma-delimited authorString.
        candidates = value.split(",")
    elif isinstance(value, list):
        candidates = value
    else:
        candidates = []
    names = []
    for item in candidates:
        if isinstance(item, str):
            name = _clean_space(item)
        elif isinstance(item, dict):
            name = _clean_space(
                item.get("name") or item.get("fullName") or item.get("collectiveName")
            )
            if not name:
                given = _clean_space(item.get("firstName") or item.get("foreName"))
                family = _clean_space(item.get("lastName"))
                name = _clean_space(" ".join(part for part in (given, family) if part))
        else:
            name = ""
        if name:
            names.append(name)
    return names


def _bounded_list_fields(row, field, values, maximum, total=None):
    """Attach useful list values; add accounting only when values were omitted."""
    values = values if isinstance(values, list) else []
    selected = values[:maximum]
    total = len(values) if total is None else total
    if selected or total:
        row[field] = selected
    truncated = len(selected) < total
    if truncated:
        row[field + "_total"] = total
        row[field + "_truncated"] = True
    return truncated


def _present_fields(values):
    """Drop absent optional fields while preserving meaningful false and zero values."""
    return {
        key: value for key, value in values.items()
        if value is not None and value != "" and value != [] and value != {}
    }


def _unique_structured_values(values):
    """Deduplicate compact dictionaries/lists without exposing provider wrappers."""
    output = []
    seen = set()
    for value in values if isinstance(values, list) else []:
        key = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if key in seen:
            continue
        seen.add(key)
        output.append(value)
    return output


def _bounded_text_fields(row, field, value, maximum, warnings, label):
    """Attach useful text; add accounting only when content was omitted."""
    text = _provider_text(value)
    if not text:
        return False
    row[field] = _truncate(text, maximum, warnings, label)
    truncated = len(text) > maximum
    if truncated:
        row[field + "_chars_total"] = len(text)
        row[field + "_truncated"] = True
    return truncated


def _synonym_values(raw):
    """Read optional synonym lists without assuming that every source returns them."""
    candidates = []
    for field in ("synonyms", "synonym"):
        value = raw.get(field) if isinstance(raw, dict) else None
        if isinstance(value, list):
            candidates.extend(value)
        elif isinstance(value, str):
            candidates.append(value)
    container = raw.get("synonymList") if isinstance(raw, dict) else None
    if isinstance(container, dict):
        value = container.get("synonym")
        if isinstance(value, list):
            candidates.extend(value)
        elif isinstance(value, str):
            candidates.append(value)
    values = []
    for item in candidates:
        if isinstance(item, str):
            value = _clean_space(item)
        elif isinstance(item, dict):
            value = _clean_space(item.get("name") or item.get("value") or item.get("term"))
        else:
            value = ""
        if value:
            values.append(value)
    return values


def _pubmed_article_ids(value):
    """Return unique identifiers without preserving provider bookkeeping."""
    identifiers = []
    seen = set()
    if not isinstance(value, list):
        return identifiers
    for item in value:
        if not isinstance(item, dict):
            continue
        identifier = _clean_space(item.get("value"))
        id_type = _clean_space(item.get("idtype"))
        key = (id_type.casefold(), identifier.casefold())
        if identifier and id_type and key not in seen:
            seen.add(key)
            identifiers.append({"type": id_type, "value": identifier})
    return identifiers


def _additional_pubmed_article_ids(identifiers, pmid, pmcid, doi):
    """Remove IDs already represented by the primary PMID/PMCID/DOI fields."""
    primary_types = {"pmid", "pubmed", "pmc", "pmcid", "doi"}
    primary_values = {
        _clean_space(value).casefold() for value in (pmid, pmcid, doi) if _clean_space(value)
    }
    additional = []
    seen_values = set()
    for item in identifiers:
        id_type = _clean_space(item.get("type"))
        value = _clean_space(item.get("value"))
        value_key = value.casefold()
        if not id_type or not value:
            continue
        if id_type.casefold() in primary_types or value_key in primary_values:
            continue
        # The same external identifier can appear under provider-specific aliases.
        if value_key in seen_values:
            continue
        seen_values.add(value_key)
        additional.append({"type": id_type, "value": value})
    return additional


def _pubtator_plain_snippet(value):
    """Remove PubTator highlight control tokens while retaining matched prose."""
    text = _provider_text(value)
    text = re.sub(r"@[A-Z][A-Z0-9_-]*_[^\s@]+", " ", text)
    return _clean_space(text.replace("@@@", " "))


def _pubmed_search(params, client):
    query = _text(params, "query")
    limit = _integer(params, "limit", 10, 1, 100)
    offset = _integer(params, "offset", 0, 0, 100000)
    search = client.json(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
        params={"db": "pubmed", "retmode": "json", "term": query, "retstart": offset, "retmax": limit},
    )
    inner = search.get("esearchresult") if isinstance(search, dict) else None
    if not isinstance(inner, dict):
        _fail("PubMed ESearch response omitted esearchresult.", "schema_error")
    if inner.get("error") or inner.get("errorlist"):
        _fail("PubMed ESearch reported a query error.", "source_error")
    try:
        total = int(inner.get("count"))
    except (TypeError, ValueError):
        _fail("PubMed ESearch returned an invalid count.", "schema_error")
    ids = inner.get("idlist")
    if not isinstance(ids, list) or any(not isinstance(i, str) or not i.isdigit() for i in ids):
        _fail("PubMed ESearch returned invalid PMID identifiers.", "schema_error")
    warnings = []
    warning_list = inner.get("warninglist")
    if isinstance(warning_list, dict):
        warnings.extend(_clean_space(v) for v in warning_list.values() if _clean_space(v))
    records = []
    if ids:
        summary = client.json(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
            params={"db": "pubmed", "retmode": "json", "id": ",".join(ids)},
        )
        result = summary.get("result") if isinstance(summary, dict) else None
        uids = result.get("uids") if isinstance(result, dict) else None
        if not isinstance(uids, list):
            _fail("PubMed ESummary response omitted uids.", "schema_error")
        for pmid in ids:
            row = result.get(pmid)
            if not isinstance(row, dict):
                _fail("PubMed ESummary omitted requested PMID %s." % pmid, "schema_error")
            publication_date = _clean_space(row.get("pubdate")) or None
            sort_date = _clean_space(row.get("sortpubdate")) or None
            precision = _pubmed_date_precision(publication_date)
            electronic_date = _clean_space(row.get("epubdate")) or None
            article_ids = _pubmed_article_ids(row.get("articleids"))
            ids_by_type = {
                item["type"].casefold(): item["value"] for item in article_ids
                if item["type"].casefold() in ("doi", "pmc", "pmcid")
            }
            record = _present_fields({
                "pmid": pmid,
                "pmcid": ids_by_type.get("pmc") or ids_by_type.get("pmcid"),
                "doi": ids_by_type.get("doi"),
                "title": _provider_text(row.get("title")) or None,
                "journal": _clean_space(row.get("fulljournalname") or row.get("source")) or None,
                "publication_date": publication_date,
                "publication_date_precision": precision if publication_date else None,
                "electronic_publication_date": electronic_date,
                "electronic_publication_date_precision": (
                    _pubmed_date_precision(electronic_date) if electronic_date else None
                ),
                "volume": row.get("volume"),
                "issue": row.get("issue"),
                "pages": row.get("pages"),
                "source_url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid,
            })
            nested_truncated = _bounded_list_fields(
                record, "authors", _author_names(row.get("authors")), 100
            )
            additional_ids = _additional_pubmed_article_ids(
                article_ids, pmid, record.get("pmcid"), record.get("doi")
            )
            if additional_ids:
                nested_truncated = _bounded_list_fields(
                    record, "article_ids", additional_ids, 100
                ) or nested_truncated
            synonyms = _synonym_values(row)
            if synonyms:
                nested_truncated = _bounded_list_fields(
                    record, "synonyms", synonyms, 100
                ) or nested_truncated
            if nested_truncated:
                record["data_truncated"] = True
            records.append(record)
            if sort_date and precision != "day":
                warning = (
                    "Report publication_date only at publication_date_precision; do not "
                    "invent a month or day from an ordering value."
                )
                if warning not in warnings:
                    warnings.append(warning)
    next_cursor = str(offset + len(ids)) if offset + len(ids) < total else None
    result = _result(records, total, next_cursor, warnings)
    result["truncated"] = any(row.get("data_truncated") for row in records)
    return result


def _eutils_search(params, client):
    database = _text(params, "database", 32).lower()
    if database not in _ENTREZ_DATABASES:
        _fail("database must be one of: %s." % ", ".join(sorted(_ENTREZ_DATABASES)))
    query = _text(params, "query")
    limit = _integer(params, "limit", 10, 1, 1000)
    offset = _integer(params, "offset", 0, 0, 100000)
    response = client.json(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
        params={"db": database, "retmode": "json", "term": query, "retstart": offset, "retmax": limit},
    )
    inner = response.get("esearchresult") if isinstance(response, dict) else None
    if not isinstance(inner, dict):
        _fail("NCBI ESearch response omitted esearchresult.", "schema_error")
    if inner.get("error") or inner.get("errorlist"):
        _fail("NCBI ESearch reported a query error.", "source_error")
    try:
        total = int(inner.get("count"))
    except (TypeError, ValueError):
        _fail("NCBI ESearch returned an invalid count.", "schema_error")
    ids = inner.get("idlist")
    if not isinstance(ids, list) or any(not isinstance(value, str) or not value.strip() for value in ids):
        _fail("NCBI ESearch returned invalid identifiers.", "schema_error")
    records = [{"database": database, "id": value} for value in ids]
    next_cursor = str(offset + len(ids)) if offset + len(ids) < total else None
    warnings = []
    if isinstance(inner.get("warninglist"), dict):
        warnings = [_clean_space(v) for v in inner["warninglist"].values() if _clean_space(v)]
    return _result(records, total, next_cursor, warnings)


def _id_converter(params, client):
    id_type = _text(params, "id_type", 16).lower()
    if id_type not in ("pmid", "pmcid", "doi"):
        _fail("id_type must be pmid, pmcid, or doi.")
    ids = params.get("ids")
    if not isinstance(ids, list) or not 1 <= len(ids) <= 50:
        _fail("ids must contain between 1 and 50 identifiers.")
    normalized = []
    for raw in ids:
        if not isinstance(raw, str):
            _fail("Every identifier must be a string.")
        value = raw.strip()
        if id_type == "pmid" and not re.fullmatch(r"[0-9]{1,32}", value):
            _fail("PMID values must contain only digits.")
        if id_type == "pmcid":
            match = re.fullmatch(r"(?i)PMC([0-9]{1,32})", value)
            if not match:
                _fail("PMCID values must start with PMC and contain only digits.")
            value = "PMC" + match.group(1)
        if id_type == "doi" and not re.fullmatch(r"10\.[0-9]{4,9}/[^\s/?#][^\s?#]{0,240}", value):
            _fail("DOI values must be bounded DOI identifiers without URL query/fragment text.")
        normalized.append(value)
    response = client.json(
        # The canonical route has a trailing slash.  The slashless route emits
        # a 301, which the deliberately no-redirect runtime must reject.
        "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/",
        params={"format": "json", "idtype": id_type, "ids": ",".join(normalized)},
    )
    records = []
    for raw in _records_list(response, "records", "NCBI ID Converter"):
        if not isinstance(raw, dict):
            _fail("NCBI ID Converter returned a non-object record.", "schema_error")
        row = _present_fields(dict(raw))
        requested = _clean_space(row.get("requested-id"))
        canonical_ids = {
            _clean_space(row.get(field)).casefold()
            for field in ("pmid", "pmcid", "doi")
            if _clean_space(row.get(field))
        }
        if requested and requested.casefold() in canonical_ids:
            row.pop("requested-id", None)
        records.append(row)
    # A conversion response is already fully visible; len(records) is not a
    # source-wide search total and must not be repeated as one.
    return _result(records, None)


def _pmcid(value):
    if not isinstance(value, str):
        _fail("pmcid must be a string.")
    match = re.fullmatch(r"(?i)PMC([0-9]{1,32})", value.strip())
    if not match:
        _fail("pmcid must start with PMC and contain only digits.")
    return "PMC" + match.group(1)


def _xml_local(tag):
    return tag.rsplit("}", 1)[-1]


def _s3_object_url(raw):
    parsed = urlsplit(raw)
    if (parsed.scheme != "s3" or parsed.netloc != "pmc-oa-opendata"
            or parsed.fragment or parsed.username or parsed.password):
        _fail("PMC OA metadata named an object outside its public bucket.", "schema_error")
    if parsed.query and not re.fullmatch(r"md5=[0-9a-fA-F]{32}", parsed.query):
        _fail("PMC OA metadata named an unexpected object query.", "schema_error")
    parts = parsed.path.lstrip("/").split("/")
    if not parts or any(not part or part in (".", "..") for part in parts):
        _fail("PMC OA metadata named an unsafe object path.", "schema_error")
    encoded = "/".join(quote(part, safe="") for part in parts)
    url = "https://pmc-oa-opendata.s3.amazonaws.com/" + encoded
    return url + ("?" + parsed.query if parsed.query else "")


def _pmc_oa_metadata(params, client):
    pmcid = _pmcid(params.get("pmcid"))
    listing = client.text(
        "https://pmc-oa-opendata.s3.amazonaws.com",
        params={"list-type": "2", "prefix": pmcid + ".", "delimiter": "/"},
        max_bytes=1024 * 1024,
    )
    try:
        root = ET.fromstring(listing)
    except ET.ParseError as exc:
        _fail("PMC OA returned invalid S3 listing XML.", "schema_error")
    prefixes = []
    pattern = re.compile(r"^(%s)\.([0-9]+)/$" % re.escape(pmcid))
    for node in root.iter():
        if _xml_local(node.tag) != "Prefix" or not node.text:
            continue
        match = pattern.fullmatch(node.text.strip())
        if match:
            prefixes.append((int(match.group(2)), node.text.strip().rstrip("/")))
    if not prefixes:
        return _result([], None)
    version, stem = max(prefixes)
    segment = quote(stem, safe="")
    package_url = "https://pmc-oa-opendata.s3.amazonaws.com/%s/%s.json" % (segment, segment)
    metadata = client.json(package_url, max_bytes=1024 * 1024)
    if not isinstance(metadata, dict):
        _fail("PMC OA returned invalid package metadata.", "schema_error")
    if metadata.get("pmcid") != pmcid or metadata.get("version") != version:
        _fail("PMC OA metadata identity did not match its S3 listing.", "schema_error")
    xml_url = _s3_object_url(metadata.get("xml_url", ""))
    pdf_url = _s3_object_url(metadata["pdf_url"]) if metadata.get("pdf_url") else None
    text_url = _s3_object_url(metadata["text_url"]) if metadata.get("text_url") else None
    media = metadata.get("media_urls")
    if not isinstance(media, list) or len(media) > 256 or any(not isinstance(item, str) for item in media):
        _fail("PMC OA metadata returned invalid media object URLs.", "schema_error")
    media_urls = [_s3_object_url(item) for item in media]
    record = _present_fields({
        "pmcid": pmcid,
        "version": version,
        "package_url": package_url,
        "xml_url": xml_url,
        "pdf_url": pdf_url,
        "text_url": text_url,
        "media_urls": media_urls,
        "license": metadata.get("license_code"),
        "is_retracted": metadata.get("is_retracted"),
    })
    # package_url already carries the package provenance.  Repeating it in a
    # second provenance object and reporting total=1 add no answer information.
    return _result([record], None)


def _pubtator_search(params, client):
    query = _text(params, "query")
    page = _integer(params, "page", 1, 1, 100000)
    limit = _integer(params, "limit", 10, 1, 100)
    response = client.json(
        "https://www.ncbi.nlm.nih.gov/research/pubtator3-api/search/",
        params={"text": query, "page": page, "size": limit},
    )
    raw_records = _records_list(response, "results", "PubTator3")
    warnings = []
    records = []
    for raw in raw_records[:limit]:
        if not isinstance(raw, dict):
            _fail("PubTator3 returned a non-object result.", "schema_error")
        pmid = raw.get("pmid") if raw.get("pmid") is not None else raw.get("_id")
        pmid_text = str(pmid).strip() if pmid is not None else ""
        publication_date = _clean_space(
            raw.get("meta_date_publication") or raw.get("date")
        ) or None
        record = _present_fields({
            "pmid": pmid,
            "pmcid": raw.get("pmcid"),
            "doi": raw.get("doi"),
            "title": _provider_text(raw.get("title")) or None,
            "journal": _clean_space(raw.get("journal")) or None,
            "publication_date": publication_date,
            "publication_date_precision": (
                _pubmed_date_precision(publication_date) if publication_date else None
            ),
            "volume": raw.get("meta_volume") or None,
            "issue": raw.get("meta_issue") or None,
            "pages": raw.get("meta_pages") or None,
            "source_url": (
                "https://www.ncbi.nlm.nih.gov/research/pubtator3/publication/" + pmid_text
                if pmid_text.isdigit() else None
            ),
        })
        nested_truncated = _bounded_list_fields(
            record, "authors", _author_names(raw.get("authors")), 100
        )
        synonyms = _synonym_values(raw)
        if synonyms:
            nested_truncated = _bounded_list_fields(
                record, "synonyms", synonyms, 100
            ) or nested_truncated
        snippet = _pubtator_plain_snippet(raw.get("text_hl"))
        if snippet:
            nested_truncated = _bounded_text_fields(
                record, "snippet", snippet, 12000, warnings, "PubTator3 search snippet"
            ) or nested_truncated
        if nested_truncated:
            record["data_truncated"] = True
        records.append(record)
    total = response.get("count")
    total = total if isinstance(total, int) and not isinstance(total, bool) else None
    total_pages = response.get("total_pages")
    if isinstance(total_pages, int) and page < total_pages:
        next_cursor = str(page + 1)
    elif total is not None and page * limit < total:
        next_cursor = str(page + 1)
    else:
        next_cursor = None
    page_truncated = len(raw_records) > len(records)
    result = _result(records, total, next_cursor, warnings)
    result["truncated"] = page_truncated or any(row.get("data_truncated") for row in records)
    if page_truncated:
        result["record_counts"] = {"records_before_limit": len(raw_records)}
    if page_truncated:
        result["warnings"].append(
            "PubTator3 returned more records than requested; only the requested limit is included."
        )
    return result


def _europe_pmc_record_url(raw):
    source = _clean_space(raw.get("source")).upper() if isinstance(raw, dict) else ""
    identifier = _clean_space(raw.get("id")) if isinstance(raw, dict) else ""
    if not source or not identifier:
        pmid = _clean_space(raw.get("pmid")) if isinstance(raw, dict) else ""
        pmcid = _clean_space(raw.get("pmcid")) if isinstance(raw, dict) else ""
        if pmid:
            source, identifier = "MED", pmid
        elif pmcid:
            source, identifier = "PMC", pmcid
        elif identifier.isdigit():
            source = "MED"
        elif identifier.upper().startswith("PMC"):
            source = "PMC"
    if not source or not identifier:
        return None
    return "https://europepmc.org/article/%s/%s" % (
        quote(source, safe=""), quote(identifier, safe=""),
    )


def _europe_pmc_authors(raw):
    author_list = raw.get("authorList") if isinstance(raw, dict) else None
    authors = author_list.get("author") if isinstance(author_list, dict) else None
    if isinstance(authors, list):
        return _author_names(authors)
    return _author_names(raw.get("authorString") if isinstance(raw, dict) else None)


def _europe_pmc_publication_types(raw):
    value = raw.get("pubTypeList") if isinstance(raw, dict) else None
    if isinstance(value, dict):
        value = value.get("pubType")
    if isinstance(value, list):
        return [_clean_space(item) for item in value if isinstance(item, str) and _clean_space(item)]
    if isinstance(raw.get("pubType"), str):
        return [_clean_space(raw["pubType"])]
    return []


def _europe_pmc_full_text_ids(raw):
    value = raw.get("fullTextIdList") if isinstance(raw, dict) else None
    if isinstance(value, dict):
        value = value.get("fullTextId")
    if not isinstance(value, list):
        return []
    return [_clean_space(item) for item in value if isinstance(item, str) and _clean_space(item)]


def _unique_text_values(values, excluded=None):
    """Deduplicate provider lists while preserving order and excluding primary IDs."""
    excluded = {_clean_space(value).casefold() for value in (excluded or []) if _clean_space(value)}
    output = []
    seen = set()
    for item in values if isinstance(values, list) else []:
        if not isinstance(item, str):
            continue
        value = _clean_space(item)
        key = value.casefold()
        if not value or key in excluded or key in seen:
            continue
        seen.add(key)
        output.append(value)
    return output


def _compact_europe_pmc_record(raw, abstract_limit, warnings):
    journal_info = raw.get("journalInfo") if isinstance(raw.get("journalInfo"), dict) else {}
    journal = journal_info.get("journal") if isinstance(journal_info.get("journal"), dict) else {}
    first_publication_date = _clean_space(raw.get("firstPublicationDate")) or None
    electronic_date = _clean_space(raw.get("electronicPublicationDate")) or None
    print_date = _clean_space(journal_info.get("printPublicationDate")) or None
    journal_date = _clean_space(journal_info.get("dateOfPublication")) or None
    source = _clean_space(raw.get("source")).upper()
    source_id = _clean_space(raw.get("id"))
    pmid = _clean_space(raw.get("pmid")) or None
    pmcid = _clean_space(raw.get("pmcid")) or None
    source_id_duplicates_primary = (
        (source == "MED" and source_id and source_id == pmid)
        or (source == "PMC" and source_id and source_id.casefold() == (pmcid or "").casefold())
    )
    record = _present_fields({
        "source": source if source_id and not source_id_duplicates_primary else None,
        "id": source_id if source_id and not source_id_duplicates_primary else None,
        "pmid": pmid,
        "pmcid": pmcid,
        "doi": raw.get("doi"),
        "title": _provider_text(raw.get("title")) or None,
        "journal": journal.get("title") or raw.get("journalTitle"),
        "journal_abbreviation": journal.get("medlineAbbreviation") or journal.get("isoabbreviation"),
        "journal_issn": journal.get("issn") or raw.get("journalIssn"),
        "volume": journal_info.get("volume") or raw.get("journalVolume"),
        "issue": journal_info.get("issue") or raw.get("issue"),
        "pages": raw.get("pageInfo"),
        "publication_year": raw.get("pubYear"),
        "first_publication_date": first_publication_date,
        "first_publication_date_precision": (
            _pubmed_date_precision(first_publication_date) if first_publication_date else None
        ),
        "electronic_publication_date": electronic_date,
        "electronic_publication_date_precision": (
            _pubmed_date_precision(electronic_date) if electronic_date else None
        ),
        "print_publication_date": print_date,
        "print_publication_date_precision": (
            _pubmed_date_precision(print_date) if print_date else None
        ),
        "journal_publication_date": journal_date,
        "journal_publication_date_precision": (
            _pubmed_date_precision(journal_date) if journal_date else None
        ),
        "publication_status": raw.get("publicationStatus"),
        "language": raw.get("language"),
        "is_open_access": raw.get("isOpenAccess"),
        "in_pmc": raw.get("inPMC"),
        "cited_by_count": raw.get("citedByCount"),
        "source_url": _europe_pmc_record_url(raw),
    })
    # Do not retain the core response's author affiliations or identifier graph.
    nested_truncated = _bounded_list_fields(
        record, "authors", _europe_pmc_authors(raw), 100
    )
    nested_truncated = _bounded_list_fields(
        record, "publication_types", _unique_text_values(_europe_pmc_publication_types(raw)), 100
    ) or nested_truncated
    full_text_ids = _unique_text_values(
        _europe_pmc_full_text_ids(raw), excluded=(record.get("pmcid"), record.get("pmid"))
    )
    if full_text_ids:
        nested_truncated = _bounded_list_fields(
            record, "full_text_ids", full_text_ids, 100
        ) or nested_truncated
    synonyms = _unique_text_values(_synonym_values(raw))
    if synonyms:
        nested_truncated = _bounded_list_fields(
            record, "synonyms", synonyms, 100
        ) or nested_truncated
    abstract = raw.get("abstractText")
    if abstract_limit:
        nested_truncated = _bounded_text_fields(
            record, "abstractText", abstract, abstract_limit, warnings, "Europe PMC abstract"
        ) or nested_truncated
    snippet = raw.get("snippet")
    if snippet is not None:
        nested_truncated = _bounded_text_fields(
            record, "snippet", snippet, 12000, warnings, "Europe PMC search snippet"
        ) or nested_truncated
    if nested_truncated:
        record["data_truncated"] = True
    return record


def _europe_pmc_search(params, client):
    query = _text(params, "query", 2048)
    page = _integer(params, "page", 1, 1, 100000)
    limit = _integer(params, "limit", 10, 1, 100)
    abstract_limit = _integer(params, "abstract_limit", 0, 0, 4000)
    query_params = {"query": query, "format": "json", "page": page, "pageSize": limit}
    if abstract_limit:
        query_params["resultType"] = "core"
    response = client.json(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        params=query_params,
    )
    result_list = response.get("resultList") if isinstance(response, dict) else None
    raw_records = result_list.get("result") if isinstance(result_list, dict) else None
    if not isinstance(raw_records, list):
        _fail("Europe PMC response omitted resultList.result.", "schema_error")
    warnings = []
    cleaned = []
    for raw in raw_records[:limit]:
        if not isinstance(raw, dict):
            _fail("Europe PMC returned a non-object result.", "schema_error")
        cleaned.append(_compact_europe_pmc_record(raw, abstract_limit, warnings))
    hit_count = response.get("hitCount")
    try:
        total = int(hit_count) if hit_count is not None else None
    except (TypeError, ValueError):
        _fail("Europe PMC returned an invalid hitCount.", "schema_error")
    next_cursor = str(page + 1) if total is not None and page * limit < total else None
    page_truncated = len(raw_records) > len(cleaned)
    result = _result(cleaned, total, next_cursor, warnings)
    result["truncated"] = page_truncated or any(row.get("data_truncated") for row in cleaned)
    if page_truncated:
        result["record_counts"] = {"records_before_limit": len(raw_records)}
    return result


def _litsense_search(params, client):
    query = _text(params, "query")
    limit = _integer(params, "limit", 10, 1, 100)
    offset = _integer(params, "offset", 0, 0, 10000)
    response = client.json(
        "https://www.ncbi.nlm.nih.gov/research/litsense2-api/api/sentences/",
        params={"query": query, "rerank": "true"},
    )
    if not isinstance(response, list):
        _fail("LitSense2 returned an unexpected response.", "schema_error")
    warnings = []
    records = []
    for raw in response[offset:offset + limit]:
        if not isinstance(raw, dict):
            _fail("LitSense2 returned a non-object sentence hit.", "schema_error")
        pmid = raw.get("pmid")
        pmcid = _clean_space(raw.get("pmcid")) or None
        pmid_text = _clean_space(pmid)
        if pmid_text.isdigit():
            source_url = "https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid_text
        elif pmcid and re.fullmatch(r"(?i)PMC[0-9]{1,32}", pmcid):
            source_url = "https://pmc.ncbi.nlm.nih.gov/articles/%s/" % pmcid.upper()
        else:
            source_url = None
        # The upstream annotation strings encode character offsets and the
        # reranker score is transport/ranking state.  The ordered passage,
        # section and public article identifiers are the answer-useful facts.
        row = _present_fields({
            "pmid": pmid,
            "pmcid": pmcid,
            "section": _clean_space(raw.get("section")) or None,
            "source_url": source_url,
        })
        _bounded_text_fields(row, "text", raw.get("text"), 12000, warnings, "LitSense2 sentence")
        records.append(row)
    next_cursor = str(offset + len(records)) if offset + len(records) < len(response) else None
    # The endpoint returns a bounded candidate array, not an authoritative
    # corpus-wide hit count.  Preserve local pagination without calling its
    # array length a semantic total.
    result = _result(records, None, next_cursor, warnings)
    result["truncated"] = any(row.get("text_truncated") for row in records)
    return result


def _ctgov_add_location_metadata(studies):
    """Project core registration fields and explicit study-site geography."""
    enriched = []
    for study in studies:
        if not isinstance(study, dict):
            _fail("ClinicalTrials.gov returned a non-object study.", "schema_error")
        protocol = study.get("protocolSection")
        protocol = protocol if isinstance(protocol, dict) else {}
        identification = protocol.get("identificationModule")
        identification = identification if isinstance(identification, dict) else {}
        nct_id = identification.get("nctId")
        nct_id = nct_id.upper() if isinstance(nct_id, str) else None
        if nct_id is not None and not re.fullmatch(r"NCT[0-9]{8}", nct_id):
            _fail("ClinicalTrials.gov returned an invalid NCT identifier.", "schema_error")
        contacts = protocol.get("contactsLocationsModule")
        contacts = contacts if isinstance(contacts, dict) else {}
        raw_locations = contacts.get("locations")
        raw_locations = raw_locations if isinstance(raw_locations, list) else []
        locations = []
        for location in raw_locations:
            if not isinstance(location, dict):
                continue
            locations.append({
                key: location.get(key)
                for key in ("facility", "city", "state", "zip", "country", "geoPoint")
                if location.get(key) is not None
            })
        status = protocol.get("statusModule")
        status = status if isinstance(status, dict) else {}
        design = protocol.get("designModule")
        design = design if isinstance(design, dict) else {}
        sponsor_module = protocol.get("sponsorCollaboratorsModule")
        sponsor_module = sponsor_module if isinstance(sponsor_module, dict) else {}
        conditions_module = protocol.get("conditionsModule")
        conditions_module = conditions_module if isinstance(conditions_module, dict) else {}
        arms_module = protocol.get("armsInterventionsModule")
        arms_module = arms_module if isinstance(arms_module, dict) else {}
        outcomes_module = protocol.get("outcomesModule")
        outcomes_module = outcomes_module if isinstance(outcomes_module, dict) else {}
        descriptions_module = protocol.get("descriptionModule")
        descriptions_module = descriptions_module if isinstance(descriptions_module, dict) else {}
        eligibility_module = protocol.get("eligibilityModule")
        eligibility_module = eligibility_module if isinstance(eligibility_module, dict) else {}

        primary_outcomes = []
        for outcome in outcomes_module.get("primaryOutcomes", []):
            if isinstance(outcome, dict):
                primary_outcomes.append(_pick(outcome, ("measure", "description", "timeFrame")))
        interventions = []
        for intervention in arms_module.get("interventions", []):
            if isinstance(intervention, dict):
                interventions.append(_pick(intervention, ("type", "name", "otherNames")))

        enrollment = design.get("enrollmentInfo")
        enrollment = enrollment if isinstance(enrollment, dict) else {}
        lead_sponsor = sponsor_module.get("leadSponsor")
        lead_sponsor = lead_sponsor if isinstance(lead_sponsor, dict) else {}
        countries = sorted({
            location["country"] for location in locations
            if isinstance(location.get("country"), str) and location["country"].strip()
        })
        row = {
            "nct_id": nct_id,
            "brief_title": identification.get("briefTitle"),
            "official_title": identification.get("officialTitle"),
            "overall_status": status.get("overallStatus"),
            "phases": design.get("phases") if isinstance(design.get("phases"), list) else [],
            "study_type": design.get("studyType"),
            "conditions": conditions_module.get("conditions") if isinstance(conditions_module.get("conditions"), list) else [],
            "interventions": interventions,
            "lead_sponsor": _pick(lead_sponsor, ("name", "class")),
            "enrollment": _pick(enrollment, ("count", "type")),
            "brief_summary": descriptions_module.get("briefSummary"),
            "primary_outcomes": primary_outcomes,
            "start_date": status.get("startDateStruct") or status.get("startDate"),
            "completion_date": status.get("completionDateStruct") or status.get("completionDate"),
            "minimum_age": eligibility_module.get("minimumAge"),
            "maximum_age": eligibility_module.get("maximumAge"),
            "healthy_volunteers": eligibility_module.get("healthyVolunteers"),
            "eligibility_criteria": eligibility_module.get("eligibilityCriteria"),
            "locations": locations,
            "countries": countries,
            "last_update_post_date": status.get("lastUpdatePostDateStruct") or status.get("lastUpdatePostDate"),
            "source_url": "https://clinicaltrials.gov/study/%s" % nct_id if nct_id else None,
        }
        enriched.append(_present_fields(row))
    return enriched


def _ctgov_compact_search_record(record, location_country=None):
    """Return answer-useful list facts without repeated or empty provider fields."""
    row = {
        key: value for key, value in record.items()
        if value is not None and value != "" and value != [] and value != {}
    }
    row.pop("brief_summary", None)
    row.pop("primary_outcomes", None)
    row.pop("eligibility_criteria", None)
    locations = row.pop("locations", [])
    locations = locations if isinstance(locations, list) else []
    if location_country:
        country = location_country.casefold()
        eligible = [
            location for location in locations
            if isinstance(location, dict)
            and isinstance(location.get("country"), str)
            and location["country"].strip().casefold() == country
        ]
    else:
        eligible = locations
    projected_locations = _unique_structured_values([
        _pick(location, ("facility", "city", "state", "country"))
        for location in eligible if isinstance(location, dict)
    ])
    nested_truncated = _bounded_list_fields(
        row, "locations", projected_locations, 100
    )
    interventions = row.pop("interventions", [])
    interventions = interventions if isinstance(interventions, list) else []
    nested_truncated = _bounded_list_fields(
        row, "interventions", _unique_structured_values(interventions), 100
    ) or nested_truncated
    conditions = row.pop("conditions", [])
    conditions = conditions if isinstance(conditions, list) else []
    nested_truncated = _bounded_list_fields(
        row, "conditions", _unique_text_values(conditions), 100
    ) or nested_truncated
    if nested_truncated:
        row["data_truncated"] = True
    return row


def _normalized_match_text(value):
    """Normalize punctuation/case for conservative English term matching."""
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).strip()


def _ctgov_condition_text(record):
    values = []
    for field in ("brief_title", "official_title"):
        if isinstance(record.get(field), str):
            values.append(record[field])
    values.extend(value for value in record.get("conditions", []) if isinstance(value, str))
    return _normalized_match_text(" ".join(values))


def _ctgov_term_match(text, term):
    needle = _normalized_match_text(term)
    return bool(needle and needle in text)


def _ctgov_search(params, client):
    limit = _integer(params, "limit", 10, 1, 100)
    query_params = {"countTotal": "true", "pageSize": limit, "fields": _CTGOV_SEARCH_FIELDS}
    mappings = (
        ("query", "query.term", 4096),
        ("condition", "query.cond", 512),
        ("intervention", "query.intr", 512),
        ("location", "query.locn", 512),
        ("status", "filter.overallStatus", 128),
    )
    present = False
    for local, remote, maximum in mappings:
        value = _text(params, local, maximum, required=False)
        if value:
            query_params[remote] = value
            present = True

    exact_filters = {}
    study_type = _text(params, "study_type", 64, required=False)
    if study_type:
        study_type = study_type.upper()
        if study_type not in _CTGOV_STUDY_TYPES:
            _fail("study_type must be INTERVENTIONAL, OBSERVATIONAL, or EXPANDED_ACCESS.")
        exact_filters["study_type"] = study_type
    intervention_type = _text(params, "intervention_type", 64, required=False)
    if intervention_type:
        intervention_type = intervention_type.upper()
        if intervention_type not in _CTGOV_INTERVENTION_TYPES:
            _fail("intervention_type is not a supported ClinicalTrials.gov intervention type.")
        exact_filters["intervention_type"] = intervention_type
    location_country = _text(params, "location_country", 128, required=False)
    if location_country:
        exact_filters["location_country"] = location_country
    condition_terms_any = params.get("condition_terms_any") or []
    exclude_condition_terms_any = params.get("exclude_condition_terms_any") or []
    if condition_terms_any:
        exact_filters["condition_terms_any"] = condition_terms_any
    if exclude_condition_terms_any:
        exact_filters["exclude_condition_terms_any"] = exclude_condition_terms_any

    # Use documented AREA expressions to narrow the upstream result, then apply
    # an exact post-filter to the returned structured fields.  The second step
    # prevents an observational record that merely mentions a drug from being
    # reported as an interventional drug trial.
    area_terms = []
    if study_type:
        area_terms.append("AREA[StudyType]%s" % study_type)
    if intervention_type:
        area_terms.append("AREA[InterventionType]%s" % intervention_type)
    if location_country:
        area_terms.append("AREA[LocationCountry]%s" % location_country)
    if area_terms:
        existing = query_params.get("query.term")
        query_params["query.term"] = (
            "(%s) AND %s" % (existing, " AND ".join(area_terms))
            if existing else " AND ".join(area_terms)
        )
        present = True
    if not present:
        _fail("At least one of query, condition, intervention, location, or status is required.")
    cursor = _text(params, "cursor", 4096, required=False)
    if cursor:
        query_params["pageToken"] = cursor
    response = client.json("https://clinicaltrials.gov/api/v2/studies", params=query_params)
    records = _ctgov_add_location_metadata(_records_list(response, "studies", "ClinicalTrials.gov"))
    before_postfilter = len(records)
    if study_type:
        records = [row for row in records if row.get("study_type") == study_type]
    if intervention_type:
        records = [
            row for row in records
            if any(item.get("type") == intervention_type for item in row.get("interventions", []))
        ]
    if condition_terms_any:
        records = [
            row for row in records
            if any(
                _ctgov_term_match(_ctgov_condition_text(row), term)
                for term in condition_terms_any
            )
        ]
    if exclude_condition_terms_any:
        records = [
            row for row in records
            if not any(
                _ctgov_term_match(_ctgov_condition_text(row), term)
                for term in exclude_condition_terms_any
            )
        ]
    if location_country:
        target_country = location_country.casefold()
        records = [
            row for row in records
            if any(
                isinstance(item.get("country"), str)
                and item["country"].strip().casefold() == target_country
                for item in row.get("locations", [])
            )
        ]
    records = [_ctgov_compact_search_record(row, location_country) for row in records]
    upstream_total = response.get("totalCount")
    upstream_total = upstream_total if isinstance(upstream_total, int) and not isinstance(upstream_total, bool) else None
    next_cursor = response.get("nextPageToken")
    if next_cursor is not None and not isinstance(next_cursor, str):
        _fail("ClinicalTrials.gov returned an invalid nextPageToken.", "schema_error")
    result = _result(records, upstream_total if not exact_filters else None, next_cursor)
    nested_truncated = any(
        row.get("locations_truncated") or row.get("interventions_truncated")
        or row.get("conditions_truncated") or row.get("data_truncated")
        for row in records
    )
    result["truncated"] = bool(nested_truncated)
    record_counts = {}
    if exact_filters and upstream_total is not None:
        record_counts["upstream_total_after_server_query"] = upstream_total
    if before_postfilter != len(records):
        record_counts["records_before_exact_postfilter"] = before_postfilter
    if record_counts:
        result["record_counts"] = record_counts
    if exact_filters:
        result["filter_summary"] = {
            "exact_filters": exact_filters,
            "global_exact_total_known": False,
        }
    if exact_filters:
        result["warnings"].append(
            "Exact structured post-filters were applied to this page; continue next_cursor to find more matches, and do not call the returned page a complete list."
        )
    if nested_truncated:
        result["warnings"].append(
            "ClinicalTrials.gov search rows are compact list views; use get with the NCT ID for full study details."
        )
    return result


def _ctgov_get(params, client):
    value = _text(params, "nct_id", 32).upper()
    if not re.fullmatch(r"NCT[0-9]{8}", value):
        _fail("nct_id must match NCT followed by exactly eight digits.")
    segment = quote(value, safe="")
    response = client.json(
        "https://clinicaltrials.gov/api/v2/studies/" + segment,
        params={"fields": _CTGOV_GET_FIELDS},
    )
    if not isinstance(response, dict):
        _fail("ClinicalTrials.gov returned a non-object study.", "schema_error")
    return _result(_ctgov_add_location_metadata([response]), None)


def _pick(mapping, fields):
    if not isinstance(mapping, dict):
        return {}
    return _present_fields({field: mapping[field] for field in fields if field in mapping})


def _provider_text(value):
    if isinstance(value, str):
        return _clean_space(re.sub(r"(?is)<[^>]+>", " ", unescape(value)))
    if isinstance(value, list):
        return "\n".join(_provider_text(item) for item in value if isinstance(item, str)).strip()
    return ""


def _bounded_provider_text(value, maximum=12000):
    text = _provider_text(value)
    if not text:
        return {}
    projected = {"text": text[:maximum] + ("…" if len(text) > maximum else "")}
    if len(text) > maximum:
        projected.update(chars_total=len(text), truncated=True)
    return projected


def _provider_integer(value):
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _dailymed_record_url(setid):
    return "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=" + quote(setid, safe="")


def _dailymed_search(params, client):
    drug_name = _text(params, "drug_name", 300)
    name_type = (_text(params, "name_type", 16, required=False) or "both").lower()
    name_type = _DAILYMED_NAME_TYPES.get(name_type)
    if name_type is None:
        _fail("name_type must be generic, brand, or both.")
    page = _integer(params, "page", 1, 1, 100000)
    limit = _integer(params, "limit", 5, 1, 20)
    response = client.json(
        "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json",
        params={"drug_name": drug_name, "name_type": name_type, "pagesize": limit, "page": page},
    )
    rows = _records_list(response, "data", "DailyMed")
    records = []
    for row in rows:
        if not isinstance(row, dict):
            _fail("DailyMed returned a malformed label row.", "schema_error")
        setid = _clean_space(row.get("setid"))
        if not setid or not _DAILYMED_SETID.fullmatch(setid):
            _fail("DailyMed returned an invalid SET ID.", "schema_error")
        title = _clean_space(row.get("title"))
        records.append(_present_fields({
            "setid": setid,
            "title": title,
            "spl_version": row.get("spl_version"),
            "published_date": _clean_space(row.get("published_date")),
            "record_links": [{
                "title": "DailyMed: " + (title or setid),
                "url": _dailymed_record_url(setid),
                "scope": "record",
                "record_id": setid,
            }],
        }))
    metadata = response.get("metadata") if isinstance(response, dict) else None
    metadata = metadata if isinstance(metadata, dict) else {}
    total = _provider_integer(metadata.get("total_elements"))
    next_page = _provider_integer(metadata.get("next_page"))
    result = _result(records, total, str(next_page) if next_page is not None else None)
    source_updated_at = _clean_space(metadata.get("db_published_date"))
    if source_updated_at:
        try:
            result["source_updated_at"] = datetime.strptime(
                re.sub(r"\s+[A-Z]{2,5}$", "", source_updated_at),
                "%b %d, %Y %I:%M:%S%p",
            ).date().isoformat()
        except ValueError:
            result["source_updated_at"] = source_updated_at
    result["source_links"] = [{
        "title": "DailyMed drug label search",
        "url": "https://dailymed.nlm.nih.gov/dailymed/",
        "scope": "dataset",
    }]
    return result


def _xml_node_text(node):
    return _clean_space(" ".join(node.itertext())) if node is not None else ""


def _dailymed_get(params, client):
    setid = _text(params, "setid", 64).lower()
    if not _DAILYMED_SETID.fullmatch(setid):
        _fail("setid must be a DailyMed UUID.")
    body = client.bytes(
        "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/%s.xml" % setid,
        max_bytes=16 * 1024 * 1024,
    )
    try:
        root = ET.fromstring(body)
    except (ET.ParseError, TypeError, ValueError):
        _fail("DailyMed returned invalid SPL XML.", "schema_error")
    namespace = {"v3": "urn:hl7-org:v3"}
    returned_setid_node = root.find("v3:setId", namespace)
    returned_setid = returned_setid_node.get("root") if returned_setid_node is not None else None
    if not returned_setid or returned_setid.lower() != setid:
        _fail("DailyMed returned a different or missing SET ID.", "schema_error")
    effective_node = root.find("v3:effectiveTime", namespace)
    effective_time = effective_node.get("value") if effective_node is not None else None
    if isinstance(effective_time, str) and re.fullmatch(r"[0-9]{8}", effective_time):
        effective_time = "%s-%s-%s" % (effective_time[:4], effective_time[4:6], effective_time[6:])
    version_node = root.find("v3:versionNumber", namespace)
    code_node = root.find("v3:code", namespace)
    labeler_node = root.find(".//v3:author/v3:assignedEntity/v3:representedOrganization/v3:name", namespace)
    sections = []
    any_text_truncated = False
    for component in root.findall("./v3:component/v3:structuredBody/v3:component", namespace):
        section = component.find("v3:section", namespace)
        if section is None:
            continue
        title = _xml_node_text(section.find("v3:title", namespace))
        section_code = section.find("v3:code", namespace)
        text = _xml_node_text(section.find("v3:text", namespace))
        if not text:
            continue
        preview = _bounded_provider_text(text, 12000)
        item = _present_fields({
            "title": title,
            "code": section_code.get("code") if section_code is not None else None,
            "display_name": section_code.get("displayName") if section_code is not None else None,
            **preview,
        })
        any_text_truncated = any_text_truncated or bool(preview.get("truncated"))
        sections.append(item)
    title = _xml_node_text(root.find("v3:title", namespace))
    record = _present_fields({
        "setid": setid,
        "title": title,
        "document_type": code_node.get("displayName") if code_node is not None else None,
        "effective_time": effective_time,
        "spl_version": version_node.get("value") if version_node is not None else None,
        "labeler": _xml_node_text(labeler_node),
        "record_links": [{
            "title": "DailyMed: " + (title or setid),
            "url": _dailymed_record_url(setid),
            "scope": "record",
            "record_id": setid,
        }],
    })
    list_truncated = _bounded_list_fields(record, "sections", sections, 30, total=len(sections))
    result = _result([record], 1)
    result["truncated"] = any_text_truncated or list_truncated
    return result


def _rxnorm_source_updated_at(client):
    response = client.json("https://rxnav.nlm.nih.gov/REST/version.json")
    version = response.get("version") if isinstance(response, dict) else None
    if not isinstance(version, str):
        return None
    try:
        return datetime.strptime(version.strip(), "%d-%b-%Y").date().isoformat()
    except ValueError:
        return None


def _rxnorm_record_url(rxcui):
    return (
        "https://mor.nlm.nih.gov/RxNav/search?searchBy=RXCUI&searchTerm="
        + quote(rxcui, safe="")
    )


def _rxnorm_properties_url(rxcui):
    return "https://rxnav.nlm.nih.gov/REST/rxcui/%s/properties.json" % quote(rxcui, safe="")


def _rxnorm_search(params, client):
    name = _text(params, "name", 300)
    limit = _integer(params, "limit", 5, 1, 20)
    response = client.json(
        "https://rxnav.nlm.nih.gov/REST/rxcui.json",
        params={"name": name, "search": 2},
    )
    group = response.get("idGroup") if isinstance(response, dict) else None
    identifiers = group.get("rxnormId", []) if isinstance(group, dict) else []
    if identifiers is None:
        identifiers = []
    if not isinstance(identifiers, list) or any(not isinstance(value, str) or not _RXCUI.fullmatch(value) for value in identifiers):
        _fail("RxNorm returned malformed concept identifiers.", "schema_error")
    selected = identifiers[:min(limit, 5)]
    records = []
    for value in selected:
        detail = client.json(_rxnorm_properties_url(value))
        properties = detail.get("properties") if isinstance(detail, dict) else None
        if not isinstance(properties, dict) or _clean_space(properties.get("rxcui")) != value:
            _fail("RxNorm returned malformed or mismatched concept properties.", "schema_error")
        title = _clean_space(properties.get("name"))
        records.append(_present_fields({
            "rxcui": value,
            "name": title,
            "synonym": _clean_space(properties.get("synonym")),
            "term_type": _clean_space(properties.get("tty")),
            "match_scope": "exact_or_normalized",
            "record_links": [{
                "title": "RxNorm: " + (title or value),
                "url": _rxnorm_record_url(value),
                "scope": "record",
                "record_id": value,
            }],
        }))
    result = _result(records, len(identifiers))
    if len(selected) < len(identifiers):
        result["truncated"] = True
        result["warnings"].append(
            "RxNorm name resolution returned additional concepts; refine the drug name to disambiguate."
        )
    result["source_updated_at"] = _rxnorm_source_updated_at(client)
    result["source_links"] = [{
        "title": "RxNorm API documentation",
        "url": "https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html",
        "scope": "dataset",
    }]
    return result


def _rxnorm_products(params, client):
    name = _text(params, "name", 300)
    limit = _integer(params, "limit", 5, 1, 20)
    response = client.json(
        "https://rxnav.nlm.nih.gov/REST/drugs.json",
        params={"name": name, "expand": "psn"},
    )
    group = response.get("drugGroup") if isinstance(response, dict) else None
    concept_groups = group.get("conceptGroup", []) if isinstance(group, dict) else []
    if concept_groups is None:
        concept_groups = []
    if not isinstance(concept_groups, list):
        _fail("RxNorm returned malformed product groups.", "schema_error")
    all_records = []
    for concept_group in concept_groups:
        if not isinstance(concept_group, dict):
            _fail("RxNorm returned a malformed product group.", "schema_error")
        tty = _clean_space(concept_group.get("tty"))
        concepts = concept_group.get("conceptProperties", [])
        if concepts is None:
            concepts = []
        if not isinstance(concepts, list):
            _fail("RxNorm returned malformed product concepts.", "schema_error")
        for concept in concepts:
            if not isinstance(concept, dict):
                _fail("RxNorm returned a malformed product concept.", "schema_error")
            rxcui = _clean_space(concept.get("rxcui"))
            if not rxcui or not _RXCUI.fullmatch(rxcui):
                _fail("RxNorm returned an invalid product RxCUI.", "schema_error")
            all_records.append(_present_fields({
                "rxcui": rxcui,
                "name": _clean_space(concept.get("name")),
                "prescribable_name": _clean_space(concept.get("psn")),
                "synonym": _clean_space(concept.get("synonym")),
                "term_type": tty or _clean_space(concept.get("tty")),
                "record_links": [{
                    "title": "RxNorm: " + (_clean_space(concept.get("name")) or rxcui),
                    "url": _rxnorm_record_url(rxcui),
                    "scope": "record",
                    "record_id": rxcui,
                }],
            }))
    result = _result(all_records[:limit], len(all_records))
    if len(all_records) > limit:
        result["truncated"] = True
        result["warnings"].append(
            "RxNorm returned additional product concepts; refine the drug name or query a returned RxCUI."
        )
    result["source_updated_at"] = _rxnorm_source_updated_at(client)
    result["source_links"] = [{
        "title": "RxNorm API documentation",
        "url": "https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html",
        "scope": "dataset",
    }]
    return result


def _rxnorm_get(params, client):
    rxcui = _text(params, "rxcui", 16)
    if not _RXCUI.fullmatch(rxcui):
        _fail("rxcui must contain only digits.")
    properties_response = client.json(_rxnorm_properties_url(rxcui))
    properties = properties_response.get("properties") if isinstance(properties_response, dict) else None
    if properties in (None, {}):
        result = _result([], 0)
        result["source_updated_at"] = _rxnorm_source_updated_at(client)
        return result
    if not isinstance(properties, dict) or _clean_space(properties.get("rxcui")) != rxcui:
        _fail("RxNorm returned malformed or mismatched concept properties.", "schema_error")
    ndc_response = client.json(
        "https://rxnav.nlm.nih.gov/REST/rxcui/%s/ndcs.json" % quote(rxcui, safe="")
    )
    ndc_group = ndc_response.get("ndcGroup") if isinstance(ndc_response, dict) else None
    ndc_list = ndc_group.get("ndcList") if isinstance(ndc_group, dict) else None
    ndcs = ndc_list.get("ndc", []) if isinstance(ndc_list, dict) else []
    if ndcs is None:
        ndcs = []
    if not isinstance(ndcs, list) or any(not isinstance(value, str) for value in ndcs):
        _fail("RxNorm returned malformed NDC values.", "schema_error")
    record = _present_fields({
        "rxcui": rxcui,
        "name": _clean_space(properties.get("name")),
        "synonym": _clean_space(properties.get("synonym")),
        "term_type": _clean_space(properties.get("tty")),
        "record_links": [{
            "title": "RxNorm: " + (_clean_space(properties.get("name")) or rxcui),
            "url": _rxnorm_record_url(rxcui),
            "scope": "record",
            "record_id": rxcui,
        }],
    })
    truncated = _bounded_list_fields(record, "ndcs", ndcs, 100, total=len(ndcs))
    result = _result([record], 1)
    result["truncated"] = truncated
    result["source_updated_at"] = _rxnorm_source_updated_at(client)
    return result


def _compact_openfda_record(dataset, raw):
    if not isinstance(raw, dict):
        _fail("openFDA returned a non-object result.", "schema_error")
    common = {"source_dataset": dataset}
    truncated = False
    if dataset == "drug-label":
        common.update(_pick(raw, ("set_id", "id", "effective_time", "version")))
        label_identity = _pick(raw.get("openfda"), (
            "application_number", "brand_name", "generic_name", "manufacturer_name",
            "product_ndc", "product_type", "route", "substance_name", "rxcui",
            "pharm_class_epc", "unii",
        ))
        if label_identity:
            common["openfda"] = label_identity
        sections = {}
        for field in (
            "indications_and_usage", "boxed_warning", "contraindications",
            "warnings_and_cautions", "dosage_and_administration", "adverse_reactions",
            "drug_interactions", "use_in_specific_populations",
        ):
            if raw.get(field) is None:
                continue
            preview = _bounded_provider_text(raw[field])
            if not preview:
                continue
            sections[field] = preview
            truncated = truncated or preview.get("truncated", False)
        common["sections"] = sections
    elif dataset == "drug-event":
        common.update(_pick(raw, (
            "safetyreportid", "safetyreportversion", "receivedate", "receiptdate",
            "serious", "seriousnessdeath", "seriousnesslifethreatening",
            "seriousnesshospitalization", "seriousnessdisabling",
            "seriousnesscongenitalanomali", "seriousnessother", "occurcountry",
            "primarysourcecountry", "companynumb",
        )))
        primary_source = _pick(raw.get("primarysource"), ("qualification", "reportercountry"))
        if primary_source:
            common["primarysource"] = primary_source
        patient = raw.get("patient") if isinstance(raw.get("patient"), dict) else {}
        reactions = patient.get("reaction") if isinstance(patient.get("reaction"), list) else []
        drugs = patient.get("drug") if isinstance(patient.get("drug"), list) else []
        common["patient"] = _pick(patient, (
            "patientonsetage", "patientonsetageunit", "patientsex", "patientweight",
        ))
        compact_reactions = [
            _pick(row, ("reactionmeddrapt", "reactionoutcome"))
            for row in reactions if isinstance(row, dict)
        ]
        truncated = _bounded_list_fields(
            common["patient"], "reactions", compact_reactions, 100, total=len(reactions)
        )
        compact_drugs = []
        for drug in drugs:
            if not isinstance(drug, dict):
                continue
            item = _pick(drug, ("medicinalproduct", "drugcharacterization", "drugindication", "actiondrug"))
            drug_identity = _pick(drug.get("openfda"), (
                "generic_name", "brand_name", "manufacturer_name", "application_number",
                "route", "substance_name", "product_ndc",
            ))
            if drug_identity:
                item["openfda"] = drug_identity
            compact_drugs.append(item)
        truncated = _bounded_list_fields(
            common["patient"], "drugs", compact_drugs, 100, total=len(drugs)
        ) or truncated
    elif dataset == "drug-drugsfda":
        common.update(_pick(raw, ("application_number", "sponsor_name")))
        drug_identity = _pick(raw.get("openfda"), ("brand_name", "generic_name", "manufacturer_name"))
        if drug_identity:
            common["openfda"] = drug_identity
        products = raw.get("products") if isinstance(raw.get("products"), list) else []
        submissions = raw.get("submissions") if isinstance(raw.get("submissions"), list) else []
        compact_products = [
            _pick(row, ("brand_name", "dosage_form", "route", "marketing_status", "active_ingredients"))
            for row in products if isinstance(row, dict)
        ]
        compact_submissions = [
            _pick(row, ("submission_type", "submission_number", "submission_status", "submission_status_date"))
            for row in submissions if isinstance(row, dict)
        ]
        truncated = _bounded_list_fields(
            common, "products", compact_products, 100, total=len(products)
        )
        truncated = _bounded_list_fields(
            common, "submissions", compact_submissions, 100, total=len(submissions)
        ) or truncated
    elif dataset == "drug-enforcement":
        common.update(_pick(raw, (
            "recall_number", "event_id", "classification", "status", "recalling_firm",
            "city", "state", "country", "postal_code", "voluntary_mandated",
            "initial_firm_notification", "recall_initiation_date", "termination_date",
            "product_quantity",
        )))
        for field in ("product_description", "reason_for_recall", "distribution_pattern", "code_info"):
            if raw.get(field) is not None:
                preview = _bounded_provider_text(raw[field], 12000)
                if not preview:
                    continue
                common[field] = preview
                truncated = truncated or preview.get("truncated", False)
    elif dataset == "drug-shortages":
        common.update(_pick(raw, (
            "status", "availability", "company_name", "generic_name", "related_info",
            "update_date", "initial_posting_date", "package_ndc",
        )))
    elif dataset == "device-510k":
        common.update(_pick(raw, (
            "k_number", "device_name", "applicant", "decision_date", "decision_description",
            "advisory_committee_description", "product_code", "state", "country_code",
        )))
    elif dataset == "device-pma":
        common.update(_pick(raw, (
            "pma_number", "trade_name", "generic_name", "applicant", "decision_date",
            "decision_description", "advisory_committee_description", "product_code",
            "supplement_number", "state", "zip", "street_1", "street_2", "city",
        )))
    elif dataset == "device-event":
        common.update(_pick(raw, (
            "mdr_report_key", "report_number", "event_type", "date_of_event", "date_received",
            "manufacturer_name", "manufacturer_g1_country", "reporter_country_code",
        )))
        devices = raw.get("device") if isinstance(raw.get("device"), list) else []
        texts = raw.get("mdr_text") if isinstance(raw.get("mdr_text"), list) else []
        compact_devices = [
            _pick(row, ("brand_name", "generic_name", "manufacturer_d_name", "device_report_product_code"))
            for row in devices if isinstance(row, dict)
        ]
        compact_texts = []
        for row in texts:
            if not isinstance(row, dict):
                continue
            preview = _bounded_provider_text(row.get("text"), 12000)
            if not preview:
                continue
            compact_texts.append({"text_type_code": row.get("text_type_code"), **preview})
            truncated = truncated or preview.get("truncated", False)
        truncated = _bounded_list_fields(
            common, "devices", compact_devices, 100, total=len(devices)
        ) or truncated
        truncated = _bounded_list_fields(
            common, "event_texts", compact_texts, 100, total=len(texts)
        ) or truncated
    if truncated:
        common["data_truncated"] = True
    common = {
        key: value for key, value in common.items()
        if value is not None and value != "" and value != [] and value != {}
    }
    return common


def _openfda_search(params, client):
    dataset = _text(params, "dataset", 64).lower()
    if dataset not in _OPENFDA_DATASETS:
        _fail("dataset must be one of: %s." % ", ".join(sorted(_OPENFDA_DATASETS)))
    query = _text(params, "query", 1024)
    limit = _integer(params, "limit", 10, 1, 50)
    offset = _integer(params, "offset", 0, 0, 25000)
    path, sort = _OPENFDA_DATASETS[dataset]
    query_params = {"search": query, "limit": limit, "skip": offset}
    if sort:
        query_params["sort"] = sort
    response = client.json("https://api.fda.gov/" + path, params=query_params)
    raw_records = _records_list(response, "results", "openFDA")
    records = [_compact_openfda_record(dataset, row) for row in raw_records]
    meta = response.get("meta")
    result_meta = meta.get("results") if isinstance(meta, dict) else None
    total = result_meta.get("total") if isinstance(result_meta, dict) else None
    total = total if isinstance(total, int) and not isinstance(total, bool) else None
    next_cursor = str(offset + len(records)) if total is not None and offset + len(records) < total else None
    result = _result(records, total, next_cursor)
    result["source_links"] = [{
        "title": "openFDA %s dataset documentation" % dataset,
        "url": _OPENFDA_DATASET_PAGES[dataset],
        "scope": "dataset",
    }]
    if isinstance(meta, dict) and isinstance(meta.get("last_updated"), str):
        result["source_updated_at"] = meta["last_updated"].strip()
    result["truncated"] = any(row.get("data_truncated") for row in records)
    return result


def _openfda_exact_term(value):
    """Quote one validated public drug term for an openFDA exact-field query."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _openfda_component_status(result):
    return "obtained" if result.get("records") else "no_results"


def _openfda_bundle_record(record, drug_name):
    """Project only fields useful to a paired label/event answer."""
    if record.get("source_dataset") == "drug-label":
        sections = record.get("sections") if isinstance(record.get("sections"), dict) else {}
        selected_sections = {
            name: sections[name] for name in (
                "indications_and_usage", "boxed_warning", "warnings_and_cautions",
            ) if name in sections
        }
        identity = _pick(record.get("openfda"), (
            "application_number", "brand_name", "generic_name", "manufacturer_name",
        ))
        return _present_fields({
            "source_dataset": "drug-label",
            **_pick(record, ("set_id", "id", "effective_time", "version")),
            "openfda": identity,
            "sections": selected_sections,
            "data_truncated": record.get("data_truncated"),
        })

    patient = record.get("patient") if isinstance(record.get("patient"), dict) else {}
    target = drug_name.casefold()
    matched_drugs = []
    for drug in patient.get("drugs", []) if isinstance(patient.get("drugs"), list) else []:
        if not isinstance(drug, dict):
            continue
        identity = drug.get("openfda") if isinstance(drug.get("openfda"), dict) else {}
        names = []
        for field in ("generic_name", "brand_name"):
            value = identity.get(field)
            if isinstance(value, list):
                names.extend(item for item in value if isinstance(item, str))
        if target not in {name.casefold() for name in names} and target not in str(
                drug.get("medicinalproduct") or "").casefold():
            continue
        matched_drugs.append(_present_fields({
            **_pick(drug, ("medicinalproduct", "drugcharacterization", "drugindication", "actiondrug")),
            "openfda": _pick(identity, ("generic_name", "brand_name", "application_number")),
        }))
    projected_patient = _present_fields({
        **_pick(patient, ("patientonsetage", "patientonsetageunit", "patientsex", "patientweight")),
        "reactions": patient.get("reactions"),
        "matched_drugs": matched_drugs,
    })
    return _present_fields({
        "source_dataset": "drug-event",
        **_pick(record, (
            "safetyreportid", "safetyreportversion", "receivedate", "receiptdate",
            "serious", "seriousnessdeath", "seriousnesslifethreatening",
            "seriousnesshospitalization", "seriousnessdisabling",
            "seriousnesscongenitalanomali", "seriousnessother", "occurcountry",
            "primarysourcecountry", "companynumb",
        )),
        "patient": projected_patient,
        "data_truncated": record.get("data_truncated"),
    })


def _openfda_drug_label_and_events(params, client):
    """Fetch label and event result classes together without merging their meanings."""
    drug_name = _text(params, "drug_name", 256)
    limit = _integer(params, "limit", 3, 1, 20)
    label_offset = _integer(params, "label_offset", 0, 0, 25000)
    event_offset = _integer(params, "event_offset", 0, 0, 25000)
    term = _openfda_exact_term(drug_name.upper())
    specs = (
        ("drug-label", 'openfda.generic_name.exact:"%s"' % term, label_offset),
        ("drug-event", 'patient.drug.openfda.generic_name.exact:"%s"' % term, event_offset),
    )
    components = {}
    failures = []
    for dataset, query, offset in specs:
        try:
            components[dataset] = _openfda_search({
                "dataset": dataset, "query": query, "limit": limit, "offset": offset,
            }, client)
        except QueryError as exc:
            if exc.code == "http_error" and exc.http_status == 404:
                components[dataset] = _result([], 0)
            else:
                failures.append((dataset, exc))
    if len(failures) == len(specs):
        raise failures[0][1]

    records = []
    component_status = {}
    record_counts = {}
    page_cursors = {}
    source_links = []
    source_times = {}
    warnings = []
    truncated = False
    for dataset, _, _ in specs:
        result = components.get(dataset)
        if result is None:
            failure = next(exc for name, exc in failures if name == dataset)
            component_status[dataset] = "failed"
            record_counts[dataset + "_returned"] = 0
            warnings.append("%s query failed with %s; the other record class is still returned." % (
                dataset, failure.code,
            ))
            continue
        dataset_records = [
            _openfda_bundle_record(record, drug_name)
            for record in result.get("records", [])
        ]
        records.extend(dataset_records)
        component_status[dataset] = _openfda_component_status(result)
        record_counts[dataset + "_total"] = result.get("total")
        record_counts[dataset + "_returned"] = len(dataset_records)
        if result.get("next_cursor"):
            page_cursors[dataset] = result["next_cursor"]
        source_links.extend(result.get("source_links", []))
        if result.get("source_updated_at"):
            source_times[dataset] = result["source_updated_at"]
        warnings.extend(result.get("warnings", []))
        truncated = truncated or bool(result.get("truncated"))

    result = _result(records, None, warnings=warnings)
    result["component_status"] = component_status
    result["record_counts"] = record_counts
    result["source_links"] = source_links
    result["truncated"] = truncated
    if page_cursors:
        result["page_cursors"] = page_cursors
    if source_times:
        result["source_times"] = source_times
    return result


class _Tables(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.depth = 0
        self.tables = []
        self.rows = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.rows = []
                self.tables.append(self.rows)
        elif self.depth == 1 and tag == "tr":
            self.row = []
            self.rows.append(self.row)
        elif self.depth == 1 and tag in ("th", "td") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self.depth == 1 and tag in ("th", "td") and self.cell is not None:
            self.row.append(_clean_space("".join(self.cell)))
            self.cell = None
        elif self.depth == 1 and tag == "tr":
            self.row = None
        elif tag == "table" and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth == 1 and self.cell is not None:
            self.cell.append(data)


def _iso_date(value):
    value = _clean_space(value)
    if not value:
        return None
    try:
        return datetime.strptime(value, "%m/%d/%Y").date().isoformat()
    except ValueError:
        _fail("FDA orphan designation response contained an invalid date.", "schema_error")


def _fda_orphan_search(params, client):
    candidate = _text(params, "drug_name", 256)
    form = [
        ("Product_name", candidate), ("sponsor_name", ""), ("Designation", ""),
        ("Designation_Start_Date", ""), ("Designation_End_Date", ""),
        ("Search_param", "DESDATE"), ("Output_Format", "Excel"),
        ("Sort_order", "GENERIC_NAME"), ("RecordsPerPage", "25"),
        ("newSearch", "Run Search"),
    ]
    raw_body = client.bytes(
        "https://www.accessdata.fda.gov/scripts/opdlisting/oopd/OOPD_Results.cfm",
        method="POST",
        data=urlencode(form),
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html"},
        max_bytes=2 * 1024 * 1024,
    )
    if not isinstance(raw_body, bytes):
        _fail("FDA orphan designation response was not bytes.", "schema_error")
    warnings = []
    try:
        body = raw_body.decode("utf-8")
    except UnicodeDecodeError:
        # The live legacy CFML route currently emits Windows-1252 bytes while
        # declaring no dependable charset.  Decode that single-byte encoding
        # explicitly instead of silently replacing regulatory text.
        body = raw_body.decode("cp1252")
        warnings.append("FDA orphan designation HTML was decoded as Windows-1252.")
    parser = _Tables()
    parser.feed(body)
    def matching_header(header):
        return (
            isinstance(header, list)
            and len(header) == len(_FDA_ORPHAN_HEADERS)
            and header[:10] == _FDA_ORPHAN_HEADERS[:10]
            and header[10] in _FDA_ORPHAN_EXCLUSIVITY_HEADERS
            and header[11:] == _FDA_ORPHAN_HEADERS[11:]
        )

    matching_tables = [table for table in parser.tables if table and matching_header(table[0])]
    if len(matching_tables) != 1:
        _fail("FDA orphan designation response had an unexpected table shape.", "schema_error")
    exact = candidate.casefold()
    records = []
    for row in matching_tables[0][1:]:
        if len(row) != len(_FDA_ORPHAN_HEADERS):
            continue
        generic, trade = _clean_space(row[0]), _clean_space(row[1])
        if generic.casefold() != exact and trade.casefold() != exact:
            continue
        record_id = _clean_space(row[18])
        if not record_id.isdigit() or not generic or not _clean_space(row[3]):
            _fail("FDA orphan designation response omitted a required row field.", "schema_error")
        designation_date = _iso_date(row[2])
        if designation_date is None:
            _fail("FDA orphan designation response omitted the designation date.", "schema_error")
        designation_status = _clean_space(row[4]) or None
        approval_text = _clean_space(row[6]) or None
        marketing_date = _iso_date(row[8])
        positive = bool(marketing_date) or bool(designation_status and any(
            _clean_space(part).casefold() == "approved" for part in designation_status.split("/")
        ))
        negative = bool(approval_text and approval_text.casefold() == "not fda approved for orphan indication")
        if positive and negative:
            _fail("FDA orphan designation response contained contradictory approval facts.", "schema_error")
        approval = "approved" if positive else "not_approved" if negative else "unknown"
        records.append(_present_fields({
            "record_id": record_id,
            "generic_name": generic,
            "trade_name": trade or None,
            "designation_date": designation_date,
            "designation": _clean_space(row[3]),
            "designation_status": designation_status,
            "designation_withdrawn_or_revoked_date": _iso_date(row[5]),
            "orphan_approval": approval,
            "orphan_approval_status_text": approval_text,
            "approved_labeled_indication": _clean_space(row[7]) or None,
            "marketing_approval_date": marketing_date,
            "exclusivity_end_date": _iso_date(row[9]),
            "exclusivity_protected_indication": _clean_space(row[10]) or None,
            "sponsor": _clean_space(row[11]) or None,
            "source_url": "https://www.accessdata.fda.gov/scripts/opdlisting/oopd/detailedIndex.cfm?cfgridkey=" + record_id,
        }))
    warnings.append(
        "FDA orphan designation is not equivalent to FDA marketing approval; use orphan_approval fields explicitly."
    )
    warnings.append(
        "The legacy FDA result page is limited to 25 source rows; a source-wide exact-match total was not available."
    )
    return _result(records, None, warnings=warnings)


def _medlineplus_search(params, client):
    query = _text(params, "query", 1024)
    limit = _integer(params, "limit", 3, 1, 50)
    summary_limit = _integer(params, "summary_limit", 0, 0, 2000)
    body = client.text(
        "https://wsearch.nlm.nih.gov/ws/query",
        params={"db": "healthTopics", "term": query, "retmax": limit},
        max_bytes=4 * 1024 * 1024,
    )
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        _fail("MedlinePlus returned invalid XML.", "schema_error")
    if _xml_local(root.tag) != "nlmSearchResult":
        _fail("MedlinePlus returned an unexpected XML document.", "schema_error")
    total = None
    for child in list(root):
        if _xml_local(child.tag) != "count":
            continue
        count_text = _clean_space(child.text)
        if not count_text.isdigit():
            _fail("MedlinePlus returned an invalid result count.", "schema_error")
        total = int(count_text)
        break
    warnings = []
    records = []
    for document in root.iter():
        if _xml_local(document.tag) != "document":
            continue
        url = (document.attrib.get("url") or "").strip()
        title = ""
        summary = ""
        for child in list(document):
            if _xml_local(child.tag) != "content":
                continue
            name = child.attrib.get("name", "")
            value = _clean_space(unescape(re.sub(r"(?is)<[^>]+>", "", "".join(child.itertext()))))
            if name == "title" and not title:
                title = value
            elif name in ("FullSummary", "snippet") and not summary:
                summary = value
        if not url or not title:
            continue
        record = {"title": title, "source_url": url}
        if summary_limit:
            _bounded_text_fields(
                record, "summary_excerpt", summary, summary_limit, warnings, "MedlinePlus summary"
            )
        records.append(record)
    result = _result(records, total, warnings=warnings)
    result["truncated"] = any(row.get("summary_excerpt_truncated") for row in records)
    return result


def _recent_nih_fiscal_years():
    today = datetime.now(timezone.utc).date()
    current = today.year + 1 if today.month >= 10 else today.year
    return list(range(current - 4, current + 1))


def _compact_nih_project(raw):
    """Project public grant facts without organization/profile transport IDs."""
    if not isinstance(raw, dict):
        _fail("NIH RePORTER returned a non-object project.", "schema_error")
    organization_raw = raw.get("organization")
    organization_raw = organization_raw if isinstance(organization_raw, dict) else {}
    organization = _present_fields({
        "name": _clean_space(organization_raw.get("org_name")) or None,
        "department": _clean_space(organization_raw.get("dept_type")) or None,
        "city": _clean_space(
            organization_raw.get("city") or organization_raw.get("org_city")
        ) or None,
        "state": _clean_space(
            organization_raw.get("state") or organization_raw.get("org_state_name")
            or organization_raw.get("org_state")
        ) or None,
        "country": _clean_space(
            organization_raw.get("country") or organization_raw.get("org_country")
        ) or None,
        "postal_code": _clean_space(organization_raw.get("org_zipcode")) or None,
    })
    investigators = []
    raw_investigators = raw.get("principal_investigators")
    if isinstance(raw_investigators, list):
        for investigator in raw_investigators:
            if not isinstance(investigator, dict):
                continue
            name = _clean_space(investigator.get("full_name"))
            if not name:
                name = _clean_space(" ".join(
                    str(investigator.get(field) or "")
                    for field in ("first_name", "middle_name", "last_name")
                ))
            projected = _present_fields({
                "name": name or None,
                "title": _clean_space(investigator.get("title")) or None,
                "is_contact_pi": investigator.get("is_contact_pi")
                if isinstance(investigator.get("is_contact_pi"), bool) else None,
            })
            if projected:
                investigators.append(projected)
    investigators = _unique_structured_values(investigators)
    record = _present_fields({
        "project_num": raw.get("project_num"),
        "core_project_num": raw.get("core_project_num"),
        "project_title": _provider_text(raw.get("project_title")) or None,
        "fiscal_year": raw.get("fiscal_year"),
        "award_amount": raw.get("award_amount"),
        "organization": organization,
        "principal_investigators": investigators,
        "source_url": raw.get("project_detail_url"),
    })
    # ContactPiName is a second rendering of the structured contact PI.  Keep
    # it only as a fallback when the structured investigator list is absent.
    if not investigators:
        contact_name = _clean_space(raw.get("contact_pi_name"))
        if contact_name:
            record["contact_pi_name"] = contact_name
    return record


def _nih_reporter_search(params, client):
    query = _text(params, "query", 1024)
    limit = _integer(params, "limit", 10, 1, 50)
    offset = _integer(params, "offset", 0, 0, 15000)
    years = params.get("fiscal_years")
    if years is None:
        years = _recent_nih_fiscal_years()
    if not isinstance(years, list) or not 1 <= len(years) <= 10:
        _fail("fiscal_years must contain between 1 and 10 years.")
    if any(isinstance(year, bool) or not isinstance(year, int) or not 1985 <= year <= 2200 for year in years):
        _fail("fiscal_years must contain valid integer years.")
    escaped = query.replace("\\", "\\\\").replace('"', '\\"')
    body = {
        "criteria": {
            "advanced_text_search": {
                "operator": "and", "search_field": "projecttitle,abstracttext",
                "search_text": '"%s"' % escaped,
            },
            "fiscal_years": years,
        },
        "include_fields": [
            "ProjectTitle", "PrincipalInvestigators", "ContactPiName", "Organization",
            "FiscalYear", "AwardAmount", "ProjectNum", "CoreProjectNum", "ProjectDetailUrl",
        ],
        "offset": offset,
        "limit": limit,
        "sort_field": "award_amount",
        "sort_order": "desc",
    }
    response = client.json(
        "https://api.reporter.nih.gov/v2/projects/search", method="POST", json_body=body
    )
    records = [
        _compact_nih_project(raw)
        for raw in _records_list(response, "results", "NIH RePORTER")
    ]
    meta = response.get("meta")
    total = meta.get("total") if isinstance(meta, dict) else None
    total = total if isinstance(total, int) and not isinstance(total, bool) else None
    next_cursor = str(offset + len(records)) if total is not None and offset + len(records) < total else None
    return _result(records, total, next_cursor)


def _figshare_search(params, client):
    query = _text(params, "query", 1024)
    limit = _integer(params, "limit", 10, 1, 100)
    response = client.json(
        "https://api.figshare.com/v2/articles/search",
        method="POST",
        json_body={"search_for": query, "page_size": limit},
        ttl=0,
    )
    if not isinstance(response, list):
        _fail("Figshare returned an unexpected article-search response.", "schema_error")
    records = []
    for row in response:
        if not isinstance(row, dict) or not isinstance(row.get("id"), int):
            _fail("Figshare returned an article without a numeric id.", "schema_error")
        records.append({
            "article_id": row["id"],
            "title": row.get("title"),
            "doi": row.get("doi"),
            "public_url": row.get("url_public_html"),
        })
    return _result(records, None)


def _gene(value):
    value = value.strip().upper()
    if not value or len(value) > 64 or not re.fullmatch(r"[A-Z0-9_-]+", value):
        _fail("term must be a valid bounded gene symbol for this view.")
    return value


def _drug(value):
    value = value.replace("*", "").replace("%", "").strip()
    if not value or len(value) > 256:
        _fail("term must be a bounded drug name.")
    return value


def _cpic_query(params, client):
    view = _text(params, "view", 64).lower()
    term = _text(params, "term", 256)
    limit = _integer(params, "limit", 20, 1, 200)
    offset = _integer(params, "offset", 0, 0, 100000)
    query_params = {"select": "*", "limit": limit, "offset": offset}
    if view == "pairs_by_gene":
        path, gene = "pair_view", _gene(term)
        query_params.update({"genesymbol": "eq." + gene, "order": "cpiclevel.asc,drugname.asc"})
    elif view == "pairs_by_drug":
        path, drug = "pair_view", _drug(term)
        query_params.update({"drugname": "ilike.*%s*" % drug, "order": "cpiclevel.asc,genesymbol.asc"})
    elif view == "recommendations_by_gene":
        path, gene = "recommendation_view", _gene(term)
        query_params.update({"lookupkey->>" + gene: "not.is.null", "order": "drugname.asc,recommendationid.asc"})
    elif view == "recommendations_by_drug":
        path, drug = "recommendation_view", _drug(term)
        query_params.update({"drugname": "ilike.*%s*" % drug, "order": "drugname.asc,recommendationid.asc"})
    elif view == "frequencies_by_gene":
        path, gene = "population_frequency_view", _gene(term)
        # The live PostgREST view exposes the allele identifier as ``name``.
        query_params.update({"genesymbol": "eq." + gene, "order": "genesymbol.asc,name.asc"})
    elif view == "guidelines_by_gene":
        path, gene = "guideline_summary_view", _gene(term)
        query_params.update({"genes": 'cs.[{"symbol":"%s"}]' % gene, "order": "guideline_name.asc"})
    else:
        _fail("view must be one of pairs_by_gene, pairs_by_drug, recommendations_by_gene, recommendations_by_drug, frequencies_by_gene, guidelines_by_gene.")
    raw_records = client.json("https://api.cpicpgx.org/v1/" + path, params=query_params)
    if not isinstance(raw_records, list):
        _fail("CPIC returned an unexpected response.", "schema_error")
    records = []
    for raw in raw_records:
        if not isinstance(raw, dict):
            _fail("CPIC returned a non-object record.", "schema_error")
        row = _present_fields(dict(raw))
        guideline_url = row.pop("guidelineurl", None)
        guideline_url_alias = row.pop("guideline_url", None)
        guideline_url = guideline_url or guideline_url_alias
        if isinstance(guideline_url, str) and guideline_url.startswith(("https://", "http://")):
            row["source_url"] = guideline_url
        records.append(row)
    next_cursor = str(offset + len(records)) if len(records) == limit else None
    warnings = [_PGX_WARNING]
    if view in ("pairs_by_gene", "pairs_by_drug"):
        warnings.append(_CPIC_PAIR_WARNING)
    return _result(records, None, next_cursor, warnings)


def _cpic_pair(params, client):
    gene = _gene(_text(params, "gene", 64))
    drug = _drug(_text(params, "drug", 256))
    limit = _integer(params, "limit", 20, 1, 200)
    offset = _integer(params, "offset", 0, 0, 100000)
    query_params = {
        "select": "*", "limit": limit, "offset": offset,
        "genesymbol": "eq." + gene,
        "drugname": "ilike.*%s*" % drug,
        "order": "cpiclevel.asc,drugname.asc",
    }
    payload = client.json("https://api.cpicpgx.org/v1/pair_view", params=query_params)
    if not isinstance(payload, list):
        _fail("CPIC returned an unexpected pair response.", "schema_error")
    records = []
    missing_direct_url = False
    for raw in payload:
        if not isinstance(raw, dict):
            _fail("CPIC returned a non-object pair record.", "schema_error")
        if str(raw.get("genesymbol", "")).strip().upper() != gene:
            continue
        if str(raw.get("drugname", "")).strip().casefold() != drug.casefold():
            continue
        row = _present_fields(dict(raw))
        guideline_url = row.pop("guidelineurl", None)
        guideline_url_alias = row.pop("guideline_url", None)
        guideline_url = guideline_url or guideline_url_alias
        if isinstance(guideline_url, str) and guideline_url.startswith(("https://", "http://")):
            row["source_url"] = guideline_url
        else:
            missing_direct_url = True
            row["record_links"] = [{
                "title": "ClinPGx CPIC pairs query entry",
                "url": _CPIC_PAIRS_QUERY_ENTRY,
                "scope": "query_entry",
            }]
        records.append(row)
    warnings = [_PGX_WARNING, _CPIC_PAIR_WARNING]
    if missing_direct_url:
        warnings.append(
            "One or more CPIC pair rows did not provide a direct guideline URL; the citation is the official pairs query entry, not a record page."
        )
    return _result(
        records, None,
        str(offset + len(payload)) if len(payload) == limit else None,
        warnings,
    )


def _annotation_row(row, fallback_kind):
    if not isinstance(row, dict):
        return None
    identifier = row.get("accessionId") or row.get("id")
    if not isinstance(identifier, (str, int)) or not str(identifier).strip():
        return None
    kind = row.get("objCls") or fallback_kind
    location = row.get("location")
    title = row.get("name") or row.get("accessionId")
    if not title and isinstance(location, dict):
        title = location.get("displayName")
    level_obj = row.get("levelOfEvidence")
    level = level_obj.get("term") if isinstance(level_obj, dict) else None
    genes = []
    for gene in row.get("relatedGenes", []) if isinstance(row.get("relatedGenes"), list) else []:
        if isinstance(gene, dict) and gene.get("symbol"):
            genes.append(str(gene["symbol"]).strip().upper())
    if isinstance(location, dict):
        for gene in location.get("genes", []) if isinstance(location.get("genes"), list) else []:
            if isinstance(gene, dict) and gene.get("symbol"):
                genes.append(str(gene["symbol"]).strip().upper())
    genes = sorted(set(gene for gene in genes if gene))
    drugs = sorted({
        str(item.get("name")).strip()
        for item in row.get("relatedChemicals", []) if isinstance(row.get("relatedChemicals"), list)
        if isinstance(item, dict) and item.get("name")
    }, key=str.casefold)
    url = None
    xrefs = row.get("crossReferences")
    if isinstance(xrefs, list):
        for xref in xrefs:
            if isinstance(xref, dict):
                candidate = xref.get("_url") or xref.get("resourceId")
                if isinstance(candidate, str) and candidate.startswith(("https://", "http://")):
                    url = candidate
                    break
    if url is None:
        path = {
            "Clinical Annotation": "summaryAnnotation",
            "Guideline Annotation": "guidelineAnnotation",
            "Label Annotation": "labelAnnotation",
        }.get(fallback_kind)
        if path:
            url = "https://www.clinpgx.org/%s/%s" % (path, quote(str(identifier), safe=""))
    identifier = str(identifier)
    annotation_source = row.get("source")
    source_identity = None
    if isinstance(annotation_source, str):
        source_identity = _ANNOTATION_SOURCE_IDENTITIES.get(annotation_source.strip().upper())
    projected = {
        "kind": kind, "id": identifier,
        "title": title or str(identifier), "level": level, "genes": genes,
        "drugs": drugs, "annotation_source": annotation_source, "source_url": url,
    }
    if source_identity:
        projected["annotation_source_full_name"] = source_identity[0]
        projected["annotation_source_jurisdiction"] = source_identity[1]
    return _present_fields(projected)


def _clinpgx_reference_id(client, kind, value):
    if kind == "gene":
        response = client.json(
            "https://api.clinpgx.org/v1/data/gene",
            params={"symbol": value, "view": "min"},
        )
        rows = _records_list(response, "data", "ClinPGx gene")
        matches = [
            row for row in rows
            if isinstance(row, dict) and str(row.get("symbol", "")).strip().upper() == value.upper()
        ]
    else:
        response = client.json(
            "https://api.clinpgx.org/v1/data/chemical",
            params={"name": value, "view": "min"},
        )
        rows = _records_list(response, "data", "ClinPGx chemical")
        matches = [
            row for row in rows
            if isinstance(row, dict) and str(row.get("name", "")).strip().casefold() == value.casefold()
        ]
    identifiers = sorted({str(row.get("id")).strip() for row in matches if row.get("id")})
    if len(identifiers) > 1:
        _fail("ClinPGx reference lookup was ambiguous; use an exact standardized name.", "schema_error")
    return identifiers[0] if identifiers else None


def _pharmgkb_annotations(params, client):
    target_type = _text(params, "target_type", 16).lower()
    kind = _text(params, "kind", 16).lower()
    term = _text(params, "term", 256)
    limit = _integer(params, "limit", 20, 1, 100)
    offset = _integer(params, "offset", 0, 0, 100000)
    paired_gene_value = _text(params, "paired_gene", 64, required=False)
    paired_gene = _gene(paired_gene_value) if paired_gene_value else None
    paired_drug_value = _text(params, "paired_drug", 256, required=False)
    paired_drug = _drug(paired_drug_value) if paired_drug_value else None
    if bool(paired_gene) != bool(paired_drug):
        _fail("paired_gene and paired_drug must be provided together for an exact pair query.")
    endpoint_map = {
        "clinical": ("summaryAnnotation", "Clinical Annotation"),
        "guideline": ("guidelineAnnotation", "Guideline Annotation"),
        "label": ("label", "Label Annotation"),
    }
    if kind not in endpoint_map:
        _fail("kind must be clinical, guideline, or label.")
    endpoint, fallback = endpoint_map[kind]
    if target_type == "gene":
        value = _gene(term)
        requested_gene, requested_drug = value, None
    elif target_type == "drug":
        value = _drug(term)
        requested_gene, requested_drug = None, value
    else:
        _fail("target_type must be gene or drug.")
    requested_gene = paired_gene or requested_gene
    requested_drug = paired_drug or requested_drug
    query_params = {"view": "max"}
    if kind == "guideline":
        if requested_gene:
            gene_id = _clinpgx_reference_id(client, "gene", requested_gene)
            if gene_id is None:
                return _result([], None, warnings=[_PGX_WARNING, "No exact ClinPGx gene reference matched the requested symbol."])
            query_params["relatedGenes.accessionId"] = gene_id
        if requested_drug:
            drug_id = _clinpgx_reference_id(client, "drug", requested_drug)
            if drug_id is None:
                return _result([], None, warnings=[_PGX_WARNING, "No exact ClinPGx chemical reference matched the requested name."])
            query_params["relatedChemicals.accessionId"] = drug_id
    else:
        if requested_gene:
            query_params["location.genes.symbol" if kind == "clinical" else "relatedGenes.symbol"] = requested_gene
        if requested_drug:
            query_params["relatedChemicals.name"] = requested_drug
    response = client.json(
        "https://api.clinpgx.org/v1/data/" + endpoint,
        params=query_params,
    )
    raw_records = _records_list(response, "data", "ClinPGx/PharmGKB")
    normalized = [mapped for mapped in (_annotation_row(row, fallback) for row in raw_records) if mapped]
    if paired_gene:
        normalized = [row for row in normalized if paired_gene in row.get("genes", [])]
    if paired_drug:
        normalized = [
            row for row in normalized
            if any(drug.casefold() == paired_drug.casefold() for drug in row.get("drugs", []))
        ]
    records = normalized[offset:offset + limit]
    next_cursor = str(offset + len(records)) if offset + len(records) < len(normalized) else None
    result = _result(records, len(normalized), next_cursor, [
        _PGX_WARNING,
        "The legacy PharmGKB API moved to the public ClinPGx host; records remain attributed to PharmGKB.",
    ])
    return result


_RUNNERS = {
    ("pubmed", "search"): _pubmed_search,
    ("ncbi-e-utilities", "search"): _eutils_search,
    ("ncbi-id-converter", "convert"): _id_converter,
    ("pmc-oa", "metadata"): _pmc_oa_metadata,
    ("pubtator3", "search"): _pubtator_search,
    ("europe-pmc", "search"): _europe_pmc_search,
    ("litsense2", "search_sentences"): _litsense_search,
    ("clinicaltrials-gov", "search"): _ctgov_search,
    ("clinicaltrials-gov", "get"): _ctgov_get,
    ("dailymed", "search"): _dailymed_search,
    ("dailymed", "get"): _dailymed_get,
    ("rxnorm", "search"): _rxnorm_search,
    ("rxnorm", "products"): _rxnorm_products,
    ("rxnorm", "get"): _rxnorm_get,
    ("openfda", "search"): _openfda_search,
    ("openfda", "drug_label_and_events"): _openfda_drug_label_and_events,
    ("fda-orphan-designations", "search"): _fda_orphan_search,
    ("medlineplus", "search"): _medlineplus_search,
    ("nih-reporter", "search_projects"): _nih_reporter_search,
    ("figshare", "search_articles"): _figshare_search,
    ("cpic", "query"): _cpic_query,
    ("cpic", "pair"): _cpic_pair,
    ("pharmgkb", "annotations"): _pharmgkb_annotations,
}


def run(source, operation, params, client):
    """Execute one allowlisted operation through the caller's bounded client."""
    runner = _RUNNERS.get((source, operation))
    if runner is None:
        _fail("Unsupported evidence source/operation: %s/%s." % (source, operation))
    if not isinstance(params, dict):
        _fail("params must be an object.")
    result = runner(params, client)
    if not isinstance(result.get("records"), list):
        _fail("Adapter returned an invalid records envelope.", "schema_error")
    return result
