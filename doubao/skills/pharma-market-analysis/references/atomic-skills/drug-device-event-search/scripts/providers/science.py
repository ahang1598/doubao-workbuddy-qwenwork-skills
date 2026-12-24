"""Anonymous scientific-data HTTP adapters.

Only the injected ``client`` performs network I/O. The adapters avoid
credentials, local indexes, MCP, and provider fallbacks.
"""

import json
import re
from urllib.parse import quote
from xml.etree import ElementTree


def _op(description, params, required, example):
    return {
        "description": description,
        "params": params,
        "required": required,
        "example": example,
    }


def _source(host, operations):
    return {"hosts": [host], "operations": operations}


SOURCES = {
    "mygene-info": _source("mygene.info", {
        "search": _op("Search human genes in MyGene.info.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "BRAF", "limit": 5}),
        "get": _op("Resolve one human gene by exact symbol.", {"symbol": "string"}, ["symbol"], {"symbol": "BRAF"}),
    }),
    "mydisease-info": _source("mydisease.info", {
        "search": _op("Search disease names and identifiers in MyDisease.info.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "melanoma", "limit": 5}),
        "get": _op("Get one MyDisease.info disease record.", {"id": "string"}, ["id"], {"id": "MONDO:0005105"}),
    }),
    "myvariant-info": _source("myvariant.info", {
        "search": _op("Search MyVariant.info with its documented query syntax.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "dbnsfp.genename:BRAF", "limit": 5}),
        "get": _op("Get an annotated variant from MyVariant.info.", {"id": "string", "assembly": "string"}, ["id"], {"id": "rs113488022"}),
    }),
    "mychem-info": _source("mychem.info", {
        "search": _op("Search drug and chemical records in MyChem.info.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "pembrolizumab", "limit": 5}),
    }),
    "uniprot": _source("rest.uniprot.org", {
        "search": _op("Search UniProtKB records.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "gene:BRAF AND organism_id:9606", "limit": 5}),
        "get": _op("Get one UniProtKB JSON record.", {"accession": "string"}, ["accession"], {"accession": "P15056"}),
    }),
    "chembl": _source("www.ebi.ac.uk", {
        "drug_targets": _op("Get ChEMBL mechanisms and targets for a molecule.", {"chembl_id": "string", "limit": "integer"}, ["chembl_id"], {"chembl_id": "CHEMBL25", "limit": 10}),
        "target": _op("Get a ChEMBL target summary.", {"target_chembl_id": "string"}, ["target_chembl_id"], {"target_chembl_id": "CHEMBL3390820"}),
    }),
    "reactome": _source("reactome.org", {
        "search": _op("Search human Reactome pathways.", {"query": "string", "limit": "integer"}, ["query"], {"query": "apoptosis", "limit": 5}),
        "get": _op("Get a Reactome pathway by stable ID.", {"id": "string"}, ["id"], {"id": "R-HSA-5673001"}),
        "participants": _op("List Reactome pathway participants.", {"id": "string", "limit": "integer"}, ["id"], {"id": "R-HSA-5673001", "limit": 10}),
    }),
    "string": _source("string-db.org", {
        "interactions": _op("Get STRING protein interactions for human identifiers.", {"identifiers": "array", "species": "integer", "limit": "integer"}, ["identifiers"], {"identifiers": ["BRAF"], "species": 9606, "limit": 10}),
    }),
    "enrichr": _source("maayanlab.cloud", {
        "enrich": _op("Submit a gene list and query one Enrichr library.", {"genes": "array", "library": "string", "limit": "integer"}, ["genes", "library"], {"genes": ["BRAF", "MAP2K1", "MAPK1"], "library": "GO_Biological_Process_2025", "limit": 10}),
    }),
    "gprofiler": _source("biit.cs.ut.ee", {
        "enrich": _op("Run g:Profiler enrichment for human genes.", {"genes": "array", "limit": "integer"}, ["genes"], {"genes": ["BRAF", "MAP2K1", "MAPK1"], "limit": 10}),
    }),
    "quickgo": _source("www.ebi.ac.uk", {
        "annotations": _op("Get QuickGO annotations for a gene product.", {"gene_product_id": "string", "limit": "integer", "cursor": "string"}, ["gene_product_id"], {"gene_product_id": "UniProtKB:P15056", "limit": 10}),
        "terms": _op("Resolve GO terms with QuickGO.", {"go_ids": "array"}, ["go_ids"], {"go_ids": ["GO:0006915"]}),
    }),
    "ols4": _source("www.ebi.ac.uk", {
        "search": _op("Search selected biomedical ontologies in OLS4.", {"query": "string", "limit": "integer", "cursor": "string"}, ["query"], {"query": "melanoma", "limit": 10}),
    }),
    "hpo-jax-api": _source("ontology.jax.org", {
        "search": _op("Search Human Phenotype Ontology terms.", {"query": "string", "limit": "integer"}, ["query"], {"query": "seizure", "limit": 10}),
        "get": _op("Get one HPO term.", {"id": "string"}, ["id"], {"id": "HP:0001250"}),
    }),
    "monarch-initiative": _source("api-v3.monarchinitiative.org", {
        "disease_genes": _op("Get Monarch gene associations for a disease.", {"disease_id": "string", "limit": "integer"}, ["disease_id"], {"disease_id": "MONDO:0005105", "limit": 10}),
        "disease_phenotypes": _op("Get Monarch phenotype associations for a disease.", {"disease_id": "string", "limit": "integer"}, ["disease_id"], {"disease_id": "MONDO:0005105", "limit": 10}),
        "disease_models": _op("Get Monarch genotype-model associations for a disease.", {"disease_id": "string", "limit": "integer"}, ["disease_id"], {"disease_id": "MONDO:0005105", "limit": 10}),
        "phenotype_diseases": _op("Rank diseases by a set of HPO terms using Monarch semantic similarity.", {"hpo_ids": "array", "limit": "integer"}, ["hpo_ids"], {"hpo_ids": ["HP:0001250", "HP:0001263"], "limit": 10}),
    }),
    "interpro": _source("www.ebi.ac.uk", {
        "domains": _op("Get InterPro domains for a UniProt accession.", {"accession": "string", "limit": "integer", "cursor": "string"}, ["accession"], {"accession": "P15056", "limit": 10}),
    }),
    "complexportal": _source("www.ebi.ac.uk", {
        "complexes": _op("Find human ComplexPortal complexes containing a protein.", {"accession": "string", "limit": "integer"}, ["accession"], {"accession": "P15056", "limit": 10}),
    }),
    "opentargets": _source("api.platform.opentargets.org", {
        "disease_targets": _op("Get Open Targets genes associated with a disease ID.", {"disease_id": "string", "limit": "integer"}, ["disease_id"], {"disease_id": "MONDO_0007254", "limit": 10}),
        "drug": _op("Get one Open Targets drug and preserve its useful mechanism and indication sections; limit is accepted for request compatibility.", {"chembl_id": "string", "limit": "integer"}, ["chembl_id"], {"chembl_id": "CHEMBL25", "limit": 10}),
        "target_druggability": _op("Get Open Targets tractability and safety context.", {"ensembl_id": "string"}, ["ensembl_id"], {"ensembl_id": "ENSG00000157764"}),
    }),
    "dgidb": _source("dgidb.org", {
        "gene_interactions": _op("Get DGIdb drug interactions for a gene.", {"gene": "string", "limit": "integer"}, ["gene"], {"gene": "BRAF", "limit": 10}),
    }),
    "civic": _source("civicdb.org", {
        "context": _op("Get accepted CIViC evidence and assertions by one supported name filter.", {"filter_type": "string", "query": "string", "limit": "integer"}, ["filter_type", "query"], {"filter_type": "molecular_profile", "query": "BRAF V600E", "limit": 10}),
        "variant_lookup": _op("Resolve an exact CIViC variant name within one exact gene.", {"gene": "string", "variant": "string", "limit": "integer"}, ["gene", "variant"], {"gene": "BRAF", "variant": "V600E", "limit": 10}),
        "variant_context": _op("Resolve one exact CIViC variant and return separate accepted evidence-item and assertion pages for its single-variant molecular profile.", {"gene": "string", "variant": "string", "limit": "integer"}, ["gene", "variant"], {"gene": "BRAF", "variant": "V600E", "limit": 5}),
        "evidence_by_molecular_profile": _op("Get one page of accepted CIViC evidence items for an exact molecular profile ID.", {"molecular_profile_id": "integer", "limit": "integer", "cursor": "string"}, ["molecular_profile_id"], {"molecular_profile_id": 12, "limit": 10}),
        "assertions_by_molecular_profile": _op("Get one page of accepted CIViC assertions for an exact molecular profile ID.", {"molecular_profile_id": "integer", "limit": "integer", "cursor": "string"}, ["molecular_profile_id"], {"molecular_profile_id": 12, "limit": 10}),
    }),
    "cbioportal": _source("www.cbioportal.org", {
        "gene_lookup": _op("Resolve a cBioPortal gene record.", {"gene": "string"}, ["gene"], {"gene": "BRAF"}),
        "study": _op("Get cBioPortal study metadata.", {"study_id": "string"}, ["study_id"], {"study_id": "msk_impact_2017"}),
        "mutations": _op("Get one page of mutations for an explicit molecular profile and sample list.", {"molecular_profile_id": "string", "sample_list_id": "string", "entrez_gene_id": "integer", "limit": "integer", "cursor": "string"}, ["molecular_profile_id", "sample_list_id", "entrez_gene_id"], {"molecular_profile_id": "msk_impact_2017_mutations", "sample_list_id": "msk_impact_2017_all", "entrez_gene_id": 673, "limit": 20}),
    }),
    "cancerhotspots": _source("www.cancerhotspots.org", {
        "by_gene": _op("Get Cancer Hotspots recurrence rows by gene.", {"gene": "string"}, ["gene"], {"gene": "BRAF"}),
    }),
    "dbsnp": _source("api.ncbi.nlm.nih.gov", {
        "get": _op("Get a compact NCBI RefSNP record.", {"rsid": "string"}, ["rsid"], {"rsid": "rs113488022"}),
    }),
    "gnomad": _source("gnomad.broadinstitute.org", {
        "gene_constraint": _op("Get gnomAD v4 constraint metrics for a gene.", {"symbol": "string"}, ["symbol"], {"symbol": "BRAF"}),
        "variant_population": _op("Get gnomAD v4 population counts for a GRCh38 variant ID.", {"variant_id": "string"}, ["variant_id"], {"variant_id": "7-140753336-A-T"}),
    }),
    "gtex": _source("gtexportal.org", {
        "gene_search": _op("Resolve an Ensembl gene to a versioned GTEx GENCODE ID.", {"ensembl_id": "string"}, ["ensembl_id"], {"ensembl_id": "ENSG00000157764"}),
        "median_expression": _op("Get GTEx v8 median tissue expression for a versioned GENCODE ID.", {"gencode_id": "string", "limit": "integer"}, ["gencode_id"], {"gencode_id": "ENSG00000157764.12", "limit": 15}),
    }),
    "gwas-catalog": _source("www.ebi.ac.uk", {
        "by_rsid": _op("Get GWAS Catalog associations for an rsID.", {"rsid": "string", "limit": "integer"}, ["rsid"], {"rsid": "rs7903146", "limit": 10}),
        "search": _op("Search GWAS Catalog v2 associations by exactly one gene or trait.", {"gene": "string", "trait": "string", "limit": "integer", "cursor": "string"}, [], {"gene": "BRAF", "limit": 10}),
    }),
    "human-protein-atlas": _source("www.proteinatlas.org", {
        "gene": _op("Get compact Human Protein Atlas XML-derived gene data.", {"ensembl_id": "string"}, ["ensembl_id"], {"ensembl_id": "ENSG00000157764"}),
    }),
    "mutalyzer": _source("mutalyzer.nl", {
        "normalize": _op("Normalize an HGVS description with Mutalyzer.", {"description": "string"}, ["description"], {"description": "NM_000546.6:c.215C>G"}),
    }),
    "variantvalidator": _source("rest.variantvalidator.org", {
        "normalize": _op("Normalize an HGVS description against GRCh38 with VariantValidator.", {"description": "string"}, ["description"], {"description": "NM_000546.6:c.215C>G"}),
    }),
    "clingen": _source("search.clinicalgenome.org", {
        "gene_lookup": _op("Resolve a gene symbol in ClinGen Search.", {"symbol": "string"}, ["symbol"], {"symbol": "BRAF"}),
    }),
    "clingen_cspec": _source("cspec.clinicalgenome.org", {
        "manifest": _op("List low-detail ClinGen CSpec interpretation versions for a gene.", {"gene": "string"}, ["gene"], {"gene": "ATM"}),
    }),
    "clingen_car": _source("reg.genome.network", {
        "normalize": _op("Project a versioned RefSeq HGVS value through ClinGen Allele Registry.", {"hgvs": "string"}, ["hgvs"], {"hgvs": "NM_000546.6:c.215C>G"}),
        "get": _op("Get a projected ClinGen Allele Registry CAID record.", {"caid": "string"}, ["caid"], {"caid": "CA000072"}),
    }),
    "clingen_erepo": _source("erepo.clinicalgenome.org", {
        "by_caid": _op("Get bounded ClinGen ERepo classification summaries for a CAID.", {"caid": "string"}, ["caid"], {"caid": "CA000559"}),
        "by_gene": _op("Search ClinGen ERepo variant interpretations by gene.", {"gene": "string", "limit": "integer", "cursor": "string"}, ["gene"], {"gene": "PTEN", "limit": 10}),
    }),
    "clingen_ldh": _source("ldh.genome.network", {
        "medium": _op("Get the bounded ClinGen LDH medium-detail graph for a CAID.", {"caid": "string"}, ["caid"], {"caid": "CA000072"}),
    }),
    "clinvar": _source("eutils.ncbi.nlm.nih.gov", {
        "get": _op("Get a current ClinVar VCV archive by numeric Variation ID.", {"variation_id": "integer"}, ["variation_id"], {"variation_id": 12377}),
    }),
}


MYGENE_SEARCH_FIELDS = "symbol,name,entrezgene,alias,type_of_gene,ensembl.gene,genomic_pos.chr,genomic_pos.start,genomic_pos.end,MIM,uniprot.Swiss-Prot,HGNC"
MYGENE_GET_FIELDS = "symbol,name,summary,alias,type_of_gene,ensembl.gene,entrezgene,genomic_pos.chr,genomic_pos.start,genomic_pos.end,genomic_pos.strand,MIM,uniprot.Swiss-Prot,uniprot.TrEMBL,HGNC"
MYDISEASE_SEARCH_FIELDS = "_id,mondo.name,mondo.synonym,disease_ontology.name,disease_ontology.synonyms,hpo.inheritance.hpo_id,hpo.inheritance.hpo_name,hpo.phenotype_related_to_disease.hpo_id"
MYDISEASE_GET_FIELDS = "_id,mondo.name,mondo.definition,mondo.parents,mondo.synonym,mondo.xrefs,disease_ontology.name,disease_ontology.doid,disease_ontology.def,disease_ontology.parents,disease_ontology.synonyms,disease_ontology.xrefs,hpo.phenotype_related_to_disease.hpo_id,hpo.phenotype_related_to_disease.evidence,hpo.phenotype_related_to_disease.hp_freq,hpo.inheritance.hpo_id"
MYVARIANT_SEARCH_FIELDS = "_id,dbnsfp.genename,dbnsfp.hgvsp,dbnsfp.hgvsc,dbnsfp.revel.score,clinvar.gene.symbol,clinvar.rcv.clinical_significance,clinvar.rcv.review_status,clinvar.rcv.preferred_name,clinvar.variant_id,snpeff.ann.feature_id,snpeff.ann.genename,snpeff.ann.hgvs_c,snpeff.ann.hgvs_p,dbsnp.rsid,gnomad_exome.af.af,gnomad.exomes.af.af,gnomad.genomes.af.af,cadd.consequence"
MYVARIANT_GET_FIELDS = MYVARIANT_SEARCH_FIELDS + ",cadd.phred,clinvar.rcv.accession,clinvar.rcv.version,clinvar.rcv.conditions,clinvar.rcv.last_evaluated,exac.af,exac_nontcga.af,cosmic.cosmic_id,civic.id,civic.name,civic.deprecated,civic.feature.id,civic.feature.name,civic.alleleRegistryId,civic.clinvarIds,civic.hgvsDescriptions,civic.maneSelectTranscript"
MYCHEM_FIELDS = "drugbank.id,drugbank.name,drugbank.synonyms,chembl.molecule_chembl_id,chembl.molecule_type,chembl.pref_name,chembl.drug_mechanisms.action_type,chembl.drug_mechanisms.target_name,chembl.drug_mechanisms.mechanism_of_action,chembl.atc_classifications,gtopdb.name,gtopdb.interaction_targets.symbol,unii.unii,unii.display_name,chebi.name,openfda.generic_name,openfda.brand_name,ndc.nonproprietaryname,ndc.pharm_classes"
CAR_FIELDS = "none @id communityStandardTitle genomicAlleles transcriptAlleles.MANE externalRecords.dbSNP externalRecords.ClinVarVariations"
OLS_ONTOLOGIES = "hgnc,mesh,mondo,doid,hp,go,chebi,dron,ncit,ordo,wikipathways,so"


def _result(records, total=None, next_cursor=None, warnings=None, provenance=None, truncated=False):
    value = {
        "records": list(records),
        "total": total if isinstance(total, int) and not isinstance(total, bool) else None,
        "next_cursor": next_cursor,
        "warnings": list(warnings or []),
        "truncated": bool(truncated),
    }
    if provenance:
        value["upstream_provenance"] = list(provenance)
    return value


def _query(p, name, maximum=1024):
    value = str(p.get(name, "")).strip()
    if not value or len(value) > maximum or any(ord(ch) < 32 for ch in value):
        raise ValueError("%s is missing or invalid" % name)
    return value


def _id(p, name, pattern=r"[A-Za-z0-9][A-Za-z0-9_.:-]*", maximum=256):
    value = _query(p, name, maximum)
    if not re.fullmatch(pattern, value):
        raise ValueError("%s has an invalid identifier shape" % name)
    return value


def _symbol(p, name="symbol"):
    return _id(p, name, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", 128)


def _limit(p, default=10, maximum=25):
    value = p.get("limit", default)
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError("limit must be between 1 and %d" % maximum)
    return value


def _cursor(p, maximum=10000):
    value = p.get("cursor")
    if value in (None, ""):
        return 0
    if not isinstance(value, str) or not value.isascii() or not value.isdigit():
        raise ValueError("cursor must be a non-negative decimal string")
    number = int(value)
    if number > maximum:
        raise ValueError("cursor exceeds the supported result window")
    return number


def _array(p, name, maximum=1000, item_maximum=128):
    values = p.get(name)
    if not isinstance(values, list) or not values or len(values) > maximum:
        raise ValueError("%s must be a non-empty bounded array" % name)
    out = []
    for item in values:
        if not isinstance(item, str):
            raise ValueError("%s values must be strings" % name)
        item = item.strip()
        if not item or len(item) > item_maximum or any(ord(ch) < 32 for ch in item):
            raise ValueError("%s contains an invalid value" % name)
        out.append(item)
    return out


def _ensembl(p, name="ensembl_id", versioned=False):
    value = _query(p, name, 64).upper()
    pattern = r"ENSG[0-9]+(?:\.[0-9]+)?" if versioned else r"ENSG[0-9]+(?:\.[0-9]+)?"
    if not re.fullmatch(pattern, value):
        raise ValueError("%s must be an Ensembl gene ID" % name)
    return value if versioned else value.split(".", 1)[0]


def _rsid(p):
    value = _query(p, "rsid", 32).lower()
    if not re.fullmatch(r"rs[1-9][0-9]*", value):
        raise ValueError("rsid must look like rs113488022")
    return value


def _caid(p):
    return _id(p, "caid", r"CA[0-9]+", 32)


def _hpo(value):
    normalized = value.strip().upper().replace("_", ":")
    if not re.fullmatch(r"HP:[0-9]+", normalized):
        raise ValueError("HPO ID must look like HP:0001250")
    return normalized


def _paged(records, total, cursor, limit):
    more = (total is not None and cursor + len(records) < total) or (total is None and len(records) == limit)
    return _result(records, total, str(cursor + len(records)) if more else None)


def _dict_rows(payload, key):
    if not isinstance(payload, dict) or key not in payload or not isinstance(payload[key], list):
        raise ValueError("provider response is missing required %s array" % key)
    return payload[key]


def _require_dict(payload, label="response"):
    if not isinstance(payload, dict):
        raise ValueError("provider returned an invalid %s object" % label)
    return payload


def _require_list(payload, label="response"):
    if not isinstance(payload, list):
        raise ValueError("provider returned an invalid %s array" % label)
    return payload


def _brief(row, keys):
    if not isinstance(row, dict):
        return row
    return {key: row[key] for key in keys if key in row}


def _strip_service_metadata(value):
    """Remove BioThings transport metadata without reducing biomedical fields."""
    if isinstance(value, list):
        return [_strip_service_metadata(item) for item in value]
    if not isinstance(value, dict):
        return value
    return {
        key: _strip_service_metadata(item)
        for key, item in value.items()
        if key not in ("_score", "_license", "_version")
    }


def _biothings(client, url, p, fields, extra=None):
    query = _query(p, "query")
    limit = _limit(p, 10, 50)
    offset = _cursor(p, 9999)
    if offset + limit > 10000:
        raise ValueError("cursor plus limit must not exceed 10000")
    params = {"q": query, "size": limit, "from": offset, "fields": fields}
    if extra:
        params.update(extra)
    payload = client.json(url, params=params)
    if not isinstance(payload, dict):
        raise ValueError("provider returned an unexpected search envelope")
    rows = [_strip_service_metadata(row) for row in _dict_rows(payload, "hits")]
    total = payload.get("total")
    return _paged(rows, total if isinstance(total, int) else None, offset, limit)


def _gene_record_links(row):
    links = []
    entrez = row.get("entrezgene") if isinstance(row, dict) else None
    if isinstance(entrez, int) or (isinstance(entrez, str) and entrez.isdigit()):
        links.append({
            "title": "NCBI Gene %s" % entrez, "namespace": "NCBI Gene",
            "record_id": str(entrez), "scope": "record",
            "url": "https://www.ncbi.nlm.nih.gov/gene/%s" % quote(str(entrez), safe=""),
        })
    ensembl = row.get("ensembl") if isinstance(row, dict) else None
    ensembl_ids = []
    if isinstance(ensembl, dict):
        value = ensembl.get("gene")
        ensembl_ids = value if isinstance(value, list) else [value]
    elif isinstance(ensembl, list):
        ensembl_ids = [item.get("gene") for item in ensembl if isinstance(item, dict)]
    for identifier in sorted({str(item).split(".", 1)[0] for item in ensembl_ids if item}):
        if re.fullmatch(r"ENSG[0-9]+", identifier):
            links.append({
                "title": "Ensembl gene %s" % identifier, "namespace": "Ensembl",
                "record_id": identifier, "scope": "record",
                "url": "https://www.ensembl.org/Homo_sapiens/Gene/Summary?g=%s" % quote(identifier, safe=""),
            })
    hgnc = row.get("HGNC") if isinstance(row, dict) else None
    if isinstance(hgnc, (str, int)) and str(hgnc).strip():
        identifier = str(hgnc).strip().upper()
        if not identifier.startswith("HGNC:"):
            identifier = "HGNC:" + identifier
        if re.fullmatch(r"HGNC:[0-9]+", identifier):
            links.append({
                "title": "HGNC gene symbol report %s" % identifier, "namespace": "HGNC",
                "record_id": identifier, "scope": "record",
                "url": "https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/%s" % identifier,
            })
    uniprot = row.get("uniprot") if isinstance(row, dict) else None
    accessions = []
    if isinstance(uniprot, dict):
        reviewed = uniprot.get("Swiss-Prot")
        accessions = reviewed if isinstance(reviewed, list) else [reviewed]
    for accession in sorted({str(item).strip() for item in accessions if item}):
        if re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,31}", accession):
            links.append({
                "title": "UniProtKB %s" % accession, "namespace": "UniProtKB",
                "record_id": accession, "scope": "record",
                "url": "https://www.uniprot.org/uniprotkb/%s" % quote(accession, safe=""),
            })
    return links


def _mygene_project(row, detail=False):
    if not isinstance(row, dict):
        return row, False
    projected = _brief(row, (
        "_id", "symbol", "name", "entrezgene", "type_of_gene", "HGNC", "MIM",
    ))
    projected = {
        key: value for key, value in projected.items()
        if value not in (None, "", [], {})
    }
    if (
        projected.get("_id") is not None
        and projected.get("entrezgene") is not None
        and str(projected["_id"]) == str(projected["entrezgene"])
    ):
        projected.pop("_id")
    summarized = False

    aliases = _text_values(row.get("alias"))
    aliases, alias_total = _unique_bounded(aliases, 100)
    if aliases:
        projected["aliases"] = aliases
    if alias_total > len(aliases):
        projected.update(aliases_total=alias_total, aliases_truncated=True)
        summarized = True

    ensembl = row.get("ensembl")
    ensembl_rows = ensembl if isinstance(ensembl, list) else [ensembl]
    ensembl_genes = []
    for item in ensembl_rows:
        if isinstance(item, dict):
            ensembl_genes.extend(_text_values(item.get("gene")))
    ensembl_genes, ensembl_total = _unique_bounded(
        ensembl_genes, 100
    )
    if ensembl_genes:
        projected["ensembl_gene_ids"] = ensembl_genes
    if ensembl_total > len(ensembl_genes):
        projected.update(ensembl_gene_ids_total=ensembl_total,
                         ensembl_gene_ids_truncated=True)
        summarized = True

    positions = row.get("genomic_pos")
    position_rows = positions if isinstance(positions, list) else [positions]
    compact_positions = [
        _brief(item, ("chr", "start", "end", "strand"))
        for item in position_rows if isinstance(item, dict)
    ]
    unique_positions = []
    seen_positions = set()
    for item in compact_positions:
        if not item:
            continue
        key = json.dumps(item, ensure_ascii=False, sort_keys=True)
        if key not in seen_positions:
            seen_positions.add(key)
            unique_positions.append(item)
    compact_positions = unique_positions[:100]
    if compact_positions:
        projected["genomic_positions"] = compact_positions
    if len(unique_positions) > len(compact_positions):
        projected.update(genomic_positions_total=len(unique_positions),
                         genomic_positions_truncated=True)
        summarized = True

    uniprot = row.get("uniprot")
    reviewed = uniprot.get("Swiss-Prot") if isinstance(uniprot, dict) else None
    reviewed_values, reviewed_total = _unique_bounded(
        _text_values(reviewed), 100
    )
    if reviewed_values:
        projected["uniprot_swiss_prot"] = reviewed_values
    if reviewed_total > len(reviewed_values):
        projected.update(uniprot_swiss_prot_total=reviewed_total,
                         uniprot_swiss_prot_truncated=True)
        summarized = True

    if detail:
        unreviewed = uniprot.get("TrEMBL") if isinstance(uniprot, dict) else None
        unreviewed_values, unreviewed_total = _unique_bounded(
            _text_values(unreviewed), 100
        )
        if unreviewed_values:
            projected["uniprot_trembl"] = unreviewed_values
        if unreviewed_total > len(unreviewed_values):
            projected.update(uniprot_trembl_total=unreviewed_total,
                             uniprot_trembl_truncated=True)
            summarized = True
        summary = row.get("summary")
        if isinstance(summary, str) and summary.strip():
            summary = summary.strip()
            projected["summary"] = summary[:12000]
            if len(summary) > 12000:
                projected.update(summary_chars_total=len(summary), summary_truncated=True)
                summarized = True
    links = _gene_record_links(row)
    if links:
        projected["record_links"] = links
    return projected, summarized


def _mygene_search(p, client):
    result = _biothings(client, "https://mygene.info/v3/query", p, MYGENE_SEARCH_FIELDS, {"species": "human"})
    rows = [_mygene_project(row) for row in result["records"]]
    result["records"] = [row for row, _ in rows]
    if any(summarized for _, summarized in rows):
        result["truncated"] = True
        result["warnings"].append("MyGene aliases or alternate gene positions were summarized; omitted values are unknown.")
    return result


def _mygene_get(p, client):
    symbol = _symbol(p)
    escaped = re.sub(r'([+\-!(){}\[\]^"~*?:\\/])', r'\\\1', symbol)
    payload = client.json("https://mygene.info/v3/query", params={
        "q": 'symbol:"%s"' % escaped,
        "species": "human",
        "fields": MYGENE_GET_FIELDS,
        "size": 1,
    })
    rows = _dict_rows(payload, "hits")
    projected = [_mygene_project(row, detail=True) for row in rows[:1]]
    summarized = any(flag for _, flag in projected)
    warnings = (["MyGene aliases, alternate identifiers, positions or summary text exceeded safety limits; omitted values are unknown."]
                if summarized else [])
    return _result([row for row, _ in projected],
                   payload.get("total") if isinstance(payload, dict) else None,
                   warnings=warnings, truncated=summarized)


def _mydisease_search(p, client):
    query = _query(p, "query", 512)
    escaped = re.sub(r'([+\-!(){}\[\]^"~*?:\\/])', r'\\\1', query)
    scoped = "(disease_ontology.name:%s OR disease_ontology.synonyms:%s OR mondo.name:%s OR mondo.synonym:%s)" % ((escaped,) * 4)
    copied = dict(p)
    copied["query"] = scoped
    result = _biothings(client, "https://mydisease.info/v1/query", copied, MYDISEASE_SEARCH_FIELDS)
    for row in result["records"]:
        if not isinstance(row, dict):
            continue
        record_id = row.get("_id")
        if isinstance(record_id, str) and record_id.strip():
            row["record_links"] = [{
                "title": "MyDisease.info %s" % record_id,
                "scope": "record", "record_id": record_id,
                "url": "https://mydisease.info/v1/disease/%s" % quote(record_id, safe=""),
            }]
    return result


def _mydisease_get(p, client):
    disease_id = _id(p, "id")
    payload = client.json(
        "https://mydisease.info/v1/disease/%s" % quote(disease_id, safe=""),
        params={"fields": MYDISEASE_GET_FIELDS},
    )
    row = _strip_service_metadata(_require_dict(payload))
    row["record_links"] = [{
        "title": "MyDisease.info %s" % disease_id,
        "scope": "record", "record_id": disease_id,
        "url": "https://mydisease.info/v1/disease/%s" % quote(disease_id, safe=""),
    }]
    return _result([row])


def _unique_projected(values, maximum=100):
    """Deduplicate projected JSON values and apply only a pathological-size guard."""
    unique = []
    seen = set()
    for value in values:
        marker = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if marker in seen:
            continue
        seen.add(marker)
        unique.append(value)
    return unique[:maximum], len(unique)


def _myvariant_identifier_map(item):
    """Merge condition identifiers into one non-repeating namespace map."""
    collected = {}

    def add(namespace, value):
        if not isinstance(namespace, str) or isinstance(value, bool):
            return
        namespace = namespace.strip().lower()
        values = value if isinstance(value, list) else [value]
        for identifier in values:
            if not isinstance(identifier, (str, int)):
                continue
            identifier = str(identifier).strip()
            if identifier and identifier not in collected.setdefault(namespace, []):
                collected[namespace].append(identifier)

    for namespace in ("medgen", "omim", "orphanet"):
        add(namespace, item.get(namespace))
    identifiers = item.get("identifiers")
    if isinstance(identifiers, dict):
        for namespace, values in identifiers.items():
            add(namespace, values)
    elif isinstance(identifiers, list):
        for identifier in identifiers:
            if not isinstance(identifier, dict):
                continue
            namespace = identifier.get("db") or identifier.get("database")
            value = identifier.get("id") or identifier.get("identifier")
            add(namespace, value)

    flattened = [
        (namespace, identifier)
        for namespace, identifiers in sorted(collected.items())
        for identifier in identifiers
    ]
    selected = flattened[:100]
    output = {}
    for namespace, identifier in selected:
        output.setdefault(namespace, []).append(identifier)
    return output, len(flattened)


def _myvariant_conditions(value):
    """Project condition identity, retaining all normal-sized useful entries."""
    rows = value if isinstance(value, list) else [value]
    projected = []
    nested_truncated = False
    for item in rows:
        if isinstance(item, str):
            text = item.strip()
            if text:
                projected.append(text)
            continue
        if not isinstance(item, dict):
            continue
        condition = {}
        names = []
        for key in ("preferred_name", "name"):
            name = item.get(key)
            if isinstance(name, str) and name.strip() and name.strip() not in names:
                names.append(name.strip())
        if names:
            condition["name"] = names[0]
        if len(names) > 1:
            condition["alternate_names"] = names[1:]
        identifiers, identifier_total = _myvariant_identifier_map(item)
        if identifiers:
            condition["identifiers"] = identifiers
        if identifier_total > sum(len(values) for values in identifiers.values()):
            condition["identifiers_total"] = identifier_total
            condition["identifiers_truncated"] = True
            nested_truncated = True
        if condition:
            projected.append(condition)
    selected, total = _unique_projected(projected, 100)
    return selected, total, nested_truncated or total > len(selected)


def _myvariant_clinvar(value):
    if not isinstance(value, dict):
        return None, False
    raw_gene = value.get("gene")
    gene_rows = raw_gene if isinstance(raw_gene, list) else ([raw_gene] if isinstance(raw_gene, dict) else [])
    genes, gene_total = _unique_projected([
        _brief(gene, ("symbol", "id")) for gene in gene_rows if isinstance(gene, dict)
    ], 100)
    raw_rcv = value.get("rcv")
    rcv_rows = raw_rcv if isinstance(raw_rcv, list) else ([raw_rcv] if isinstance(raw_rcv, dict) else [])
    projected_rcv = []
    nested_truncated = False
    for item in rcv_rows:
        if not isinstance(item, dict):
            continue
        compact = _brief(item, (
            "accession", "version", "clinical_significance", "review_status",
            "preferred_name", "last_evaluated",
        ))
        # A version already embedded in the accession must not be repeated.
        accession, version = compact.get("accession"), compact.get("version")
        if accession is not None and version is not None \
                and str(accession).endswith("." + str(version)):
            compact.pop("version", None)
        conditions, condition_total, conditions_truncated = _myvariant_conditions(item.get("conditions"))
        if conditions:
            compact["conditions"] = conditions
        if condition_total > len(conditions):
            compact["conditions_total"] = condition_total
            compact["conditions_truncated"] = True
        nested_truncated = nested_truncated or conditions_truncated
        if compact:
            projected_rcv.append(compact)
    rcv, rcv_total = _unique_projected(projected_rcv, 100)
    projected = {}
    if value.get("variant_id") not in (None, ""):
        projected["variant_id"] = value.get("variant_id")
    if genes:
        projected["gene"] = genes[0] if len(genes) == 1 else genes
    if gene_total > len(genes):
        projected["gene_total"] = gene_total
        projected["gene_truncated"] = True
        nested_truncated = True
    if rcv:
        projected["rcv"] = rcv
    if rcv_total > len(rcv):
        projected["rcv_total"] = rcv_total
        projected["rcv_truncated"] = True
        nested_truncated = True
    return projected, nested_truncated


def _myvariant_bounded_field(target, name, value):
    """Set one selected BioThings field; list metadata appears only on truncation."""
    if isinstance(value, list):
        selected, total = _unique_projected([
            item for item in value if item not in (None, "", [], {})
        ], 100)
        if selected:
            target[name] = selected
        if total > len(selected):
            target[name + "_total"] = total
            target[name + "_truncated"] = True
            return True
        return False
    if value not in (None, "", [], {}):
        target[name] = value
    return False


def _myvariant_annotation_core(raw):
    """Keep requested annotation facts without fixed small-list truncation."""
    row = _brief(raw, ("_id",))
    nested_truncated = False
    dbsnp = raw.get("dbsnp")
    if isinstance(dbsnp, dict):
        rsid = dbsnp.get("rsid")
        if rsid not in (None, "") and str(rsid).casefold() != str(row.get("_id", "")).casefold():
            row["dbsnp"] = {"rsid": rsid}
    dbnsfp = raw.get("dbnsfp")
    if isinstance(dbnsfp, dict):
        projected = {}
        for field in ("genename", "hgvsp", "hgvsc"):
            nested_truncated = _myvariant_bounded_field(
                projected, field, dbnsfp.get(field)
            ) or nested_truncated
        revel = dbnsfp.get("revel")
        if isinstance(revel, dict):
            projected_revel = {}
            nested_truncated = _myvariant_bounded_field(
                projected_revel, "score", revel.get("score")
            ) or nested_truncated
            if projected_revel:
                projected["revel"] = projected_revel
        if projected:
            row["dbnsfp"] = projected
    snpeff = raw.get("snpeff")
    if isinstance(snpeff, dict):
        ann = snpeff.get("ann")
        ann_rows = ann if isinstance(ann, list) else ([ann] if isinstance(ann, dict) else [])
        projected_ann, ann_total = _unique_projected([
            _brief(item, ("feature_id", "genename", "hgvs_c", "hgvs_p"))
            for item in ann_rows if isinstance(item, dict)
        ], 100)
        if projected_ann:
            row["snpeff"] = {"ann": projected_ann}
            if ann_total > len(projected_ann):
                row["snpeff"].update(ann_total=ann_total, ann_truncated=True)
                nested_truncated = True
    for namespace in ("gnomad_exome", "exac", "exac_nontcga"):
        value = raw.get(namespace)
        if not isinstance(value, dict):
            continue
        af = value.get("af")
        row[namespace] = {"af": _brief(af, ("af",)) if isinstance(af, dict) else af}
    gnomad = raw.get("gnomad")
    if isinstance(gnomad, dict):
        projected_gnomad = {}
        for dataset in ("exomes", "genomes"):
            value = gnomad.get(dataset)
            if not isinstance(value, dict):
                continue
            af = value.get("af")
            projected_gnomad[dataset] = {
                "af": _brief(af, ("af",)) if isinstance(af, dict) else af,
            }
        if projected_gnomad:
            row["gnomad"] = projected_gnomad
    cadd = raw.get("cadd")
    if isinstance(cadd, dict):
        row["cadd"] = _brief(cadd, ("consequence", "phred"))
    return row, nested_truncated


def _myvariant_project(raw, variant_id, assembly=None):
    """Return one compact MyVariant record and whether a safety cap was reached."""
    row, nested_truncated = _myvariant_annotation_core(raw)
    warnings = []
    if assembly is not None:
        row["requested_assembly"] = assembly
        row["reference_genome"] = {"hg19": "GRCh37", "hg38": "GRCh38"}[assembly]
    clinvar, clinvar_truncated = _myvariant_clinvar(raw.get("clinvar"))
    if clinvar:
        row["clinvar"] = clinvar
    nested_truncated = nested_truncated or clinvar_truncated

    civic = raw.get("civic")
    if isinstance(civic, dict):
        feature = civic.get("feature") if isinstance(civic.get("feature"), dict) else {}
        civic_id = civic.get("id")
        civic_values = {
            "civic_variant_id": civic_id,
            "variant_name": civic.get("name"),
            "gene": feature.get("name"),
            "feature_id": feature.get("id"),
            "deprecated": civic.get("deprecated"),
            "clingen_allele_registry_caid": civic.get("alleleRegistryId"),
            "mane_select_transcript": civic.get("maneSelectTranscript"),
        }
        projected_civic = {
            name: value for name, value in civic_values.items()
            if value not in (None, "", [], {})
        }
        direct_clinvar_id = clinvar.get("variant_id") if isinstance(clinvar, dict) else None
        raw_clinvar_ids = civic.get("clinvarIds")
        raw_clinvar_ids = raw_clinvar_ids if isinstance(raw_clinvar_ids, list) else [raw_clinvar_ids]
        clinvar_ids = [
            value for value in raw_clinvar_ids
            if value not in (None, "") and str(value) != str(direct_clinvar_id)
        ]
        selected_ids, ids_total = _unique_projected(clinvar_ids, 100)
        if selected_ids:
            projected_civic["additional_clinvar_variation_ids"] = selected_ids
        if ids_total > len(selected_ids):
            projected_civic.update(additional_clinvar_variation_ids_total=ids_total,
                                   additional_clinvar_variation_ids_truncated=True)
            nested_truncated = True
        raw_hgvs = civic.get("hgvsDescriptions")
        raw_hgvs = raw_hgvs if isinstance(raw_hgvs, list) else [raw_hgvs]
        hgvs_values = [
            value.strip() for value in raw_hgvs
            if isinstance(value, str) and value.strip()
        ]
        selected_hgvs, hgvs_total = _unique_projected(hgvs_values, 100)
        if selected_hgvs:
            projected_civic["hgvs_descriptions"] = selected_hgvs
        if hgvs_total > len(selected_hgvs):
            projected_civic.update(hgvs_descriptions_total=hgvs_total,
                                   hgvs_descriptions_truncated=True)
            nested_truncated = True
        if projected_civic:
            row["civic"] = projected_civic
            warnings.append("CIViC fields were supplied indirectly by MyVariant.info; verify direct CIViC records for CIViC-specific claims.")

    cosmic = raw.get("cosmic")
    if isinstance(cosmic, dict) and cosmic.get("cosmic_id") not in (None, ""):
        cosmic_values = cosmic.get("cosmic_id")
        cosmic_values = cosmic_values if isinstance(cosmic_values, list) else [cosmic_values]
        cosmic_values, cosmic_total = _unique_projected([
            value for value in cosmic_values if isinstance(value, (str, int))
        ], 100)
        row["cosmic"] = {"cosmic_ids": cosmic_values}
        if cosmic_total > len(cosmic_values):
            row["cosmic"].update(cosmic_ids_total=cosmic_total, cosmic_ids_truncated=True)
            nested_truncated = True

    record_id = row.get("_id") or variant_id
    record_links = [{
        "title": "MyVariant.info %s" % record_id,
        "scope": "record",
        "record_id": str(record_id),
        "url": "https://myvariant.info/v1/variant/%s" % quote(str(record_id), safe=""),
    }]
    clinvar_id = clinvar.get("variant_id") if isinstance(clinvar, dict) else None
    if isinstance(clinvar_id, int) or (isinstance(clinvar_id, str) and clinvar_id.isdigit()):
        record_links.append({
            "title": "ClinVar variation %s" % clinvar_id,
            "scope": "record", "record_id": str(clinvar_id),
            "url": "https://www.ncbi.nlm.nih.gov/clinvar/variation/%s/" % clinvar_id,
        })
    civic_id = row.get("civic", {}).get("civic_variant_id") if isinstance(row.get("civic"), dict) else None
    if isinstance(civic_id, int) or (isinstance(civic_id, str) and civic_id.isdigit()):
        record_links.append({
            "title": "CIViC variant %s" % civic_id,
            "scope": "record", "record_id": str(civic_id),
            "url": "https://civicdb.org/variants/%s/summary" % civic_id,
        })
    row["record_links"] = record_links
    return row, nested_truncated, warnings


def _myvariant_search(p, client):
    result = _biothings(client, "https://myvariant.info/v1/query", p, MYVARIANT_SEARCH_FIELDS)
    projected = []
    nested_truncated = False
    warnings = []
    for raw in result["records"]:
        if not isinstance(raw, dict):
            continue
        row, row_truncated, row_warnings = _myvariant_project(raw, raw.get("_id") or "record")
        projected.append(row)
        nested_truncated = nested_truncated or row_truncated
        warnings.extend(row_warnings)
    result["records"] = projected
    if nested_truncated:
        result["truncated"] = True
        warnings.append("One or more MyVariant annotation lists exceeded 100 unique values; omitted values are unknown.")
    result["warnings"] = sorted(set(result.get("warnings", []) + warnings))
    return result


def _myvariant_get(p, client):
    variant_id = _query(p, "id", 512)
    if any(ord(ch) < 32 for ch in variant_id):
        raise ValueError("id contains control characters")
    params = {"fields": MYVARIANT_GET_FIELDS}
    assembly = None
    if "assembly" in p and p.get("assembly") is not None:
        assembly = _query(p, "assembly", 16)
        if assembly not in ("hg19", "hg38"):
            raise ValueError("assembly must be hg19 or hg38")
        params["assembly"] = assembly
    payload = client.json("https://myvariant.info/v1/variant/%s" % quote(variant_id, safe=""), params=params)
    if not isinstance(payload, (dict, list)):
        raise ValueError("MyVariant.info returned neither an object nor an array")
    rows = payload if isinstance(payload, list) else [payload]
    projected = []
    warnings = []
    nested_truncated = False
    for raw in rows:
        if not isinstance(raw, dict):
            projected.append(raw)
            continue
        row, row_truncated, row_warnings = _myvariant_project(raw, variant_id, assembly)
        projected.append(row)
        warnings.extend(row_warnings)
        if row_truncated:
            nested_truncated = True
            warnings.append("One or more MyVariant annotation lists exceeded 100 unique values; omitted values are unknown.")
    if assembly is None:
        warnings.append("No assembly was explicitly requested; reference genome is unverified and must not be inferred from indirect cross-references or accession/identifier suffixes.")
    else:
        warnings.append("Reference-genome metadata reflects only the explicit assembly request; do not override it using indirect cross-references or accession/identifier suffixes.")
    return _result(projected, warnings=sorted(set(warnings)), truncated=nested_truncated)


def _mychem_search(p, client):
    result = _biothings(client, "https://mychem.info/v1/query", p, MYCHEM_FIELDS)
    projected = []
    summarized = False
    for row in result["records"]:
        compact, row_summarized = _mychem_project(row)
        projected.append(compact)
        summarized = summarized or row_summarized
    result["records"] = projected
    if summarized:
        result["truncated"] = True
        result["warnings"].append(
            "MyChem names, identifiers, mechanisms, targets, ATC codes or NDC facts "
            "exceeded safety limits; omitted values are unknown."
        )
    return result


def _objects(value):
    """Normalize an optional BioThings object-or-array without flattening scalars."""
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _text_values(value):
    """Yield bounded scalar text from common BioThings scalar-or-array fields."""
    values = value if isinstance(value, list) else [value]
    output = []
    for item in values:
        if isinstance(item, bool) or not isinstance(item, (str, int, float)):
            continue
        text = str(item).strip()
        if text and len(text) <= 1000:
            output.append(text)
    return output


def _unique_bounded(values, maximum):
    unique = []
    seen = set()
    for value in values:
        key = value.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(value)
    return unique[:maximum], len(unique)


def _mychem_project(row):
    """Project a search hit to de-duplicated, answer-useful drug facts."""
    if not isinstance(row, dict):
        return row, False
    record = {}
    if row.get("_id") not in (None, ""):
        record["_id"] = row.get("_id")
    names = []
    synonyms = []
    # ``_id`` already identifies the MyChem record and binds its citation.
    # Do not repeat the same value inside the cross-database identifier map.
    identifiers = {}
    mechanisms = []
    target_symbols = []
    atc_codes = []
    ndc_products = []
    ndc_nested_truncated = False

    for block in _objects(row.get("drugbank")):
        names.extend(_text_values(block.get("name")))
        synonyms.extend(_text_values(block.get("synonyms")))
        identifiers.setdefault("drugbank", []).extend(_text_values(block.get("id")))
    for block in _objects(row.get("chembl")):
        names.extend(_text_values(block.get("pref_name")))
        identifiers.setdefault("chembl", []).extend(
            _text_values(block.get("molecule_chembl_id"))
        )
        molecule_types = _text_values(block.get("molecule_type"))
        if molecule_types and "molecule_type" not in record:
            record["molecule_type"] = molecule_types[0]
        atc_codes.extend(_text_values(block.get("atc_classifications")))
        for item in _objects(block.get("drug_mechanisms")):
            compact = _brief(item, (
                "action_type", "target_name", "mechanism_of_action",
            ))
            if compact:
                mechanisms.append(compact)
    for block in _objects(row.get("gtopdb")):
        names.extend(_text_values(block.get("name")))
        for item in _objects(block.get("interaction_targets")):
            target_symbols.extend(_text_values(item.get("symbol")))
    for block in _objects(row.get("unii")):
        names.extend(_text_values(block.get("display_name")))
        identifiers.setdefault("unii", []).extend(_text_values(block.get("unii")))
    for block in _objects(row.get("chebi")):
        names.extend(_text_values(block.get("name")))
    for block in _objects(row.get("openfda")):
        names.extend(_text_values(block.get("generic_name")))
        names.extend(_text_values(block.get("brand_name")))
    for block in _objects(row.get("ndc")):
        raw_product_names = _text_values(block.get("nonproprietaryname"))
        raw_product_classes = _text_values(block.get("pharm_classes"))
        product_names, _ = _unique_bounded(raw_product_names, len(raw_product_names))
        product_classes, _ = _unique_bounded(raw_product_classes, len(raw_product_classes))
        product = {}
        if product_names:
            product["nonproprietary_names"] = product_names
        if product_classes:
            product["pharmacologic_classes"] = product_classes
        if product:
            ndc_products.append(product)
    names, names_total = _unique_bounded(names, 100)
    preferred_keys = {value.casefold() for value in names}
    synonyms, synonyms_total = _unique_bounded(
        [value for value in synonyms if value.casefold() not in preferred_keys], 100
    )
    atc_codes, atc_total = _unique_bounded(atc_codes, 100)
    target_symbols, targets_total = _unique_bounded(target_symbols, 100)
    # Product rows frequently repeat an identical class set for many NDC
    # presentations.  Group those names under that exact class set so the
    # product-level relationship is preserved without repeating the classes.
    ndc_groups = {}
    for product in ndc_products:
        class_key = json.dumps(
            product.get("pharmacologic_classes", []), ensure_ascii=False,
            sort_keys=True, separators=(",", ":"),
        )
        group = ndc_groups.setdefault(class_key, {
            "nonproprietary_names": [],
            "pharmacologic_classes": product.get("pharmacologic_classes", []),
        })
        group["nonproprietary_names"].extend(product.get("nonproprietary_names", []))
    ndc_products = []
    for group in ndc_groups.values():
        grouped_names, grouped_names_total = _unique_bounded(
            group.pop("nonproprietary_names"), 100
        )
        grouped_classes, grouped_classes_total = _unique_bounded(
            group.pop("pharmacologic_classes", []), 100
        )
        if grouped_names:
            group["nonproprietary_names"] = grouped_names
        if grouped_classes:
            group["pharmacologic_classes"] = grouped_classes
        if grouped_names_total > len(grouped_names):
            group.update(nonproprietary_names_total=grouped_names_total,
                         nonproprietary_names_truncated=True)
            ndc_nested_truncated = True
        if grouped_classes_total > len(grouped_classes):
            group.update(pharmacologic_classes_total=grouped_classes_total,
                         pharmacologic_classes_truncated=True)
            ndc_nested_truncated = True
        group = {key:value for key, value in group.items() if value not in (None, "", [], {})}
        if group:
            ndc_products.append(group)
    ndc_products, ndc_products_total = _unique_projected(ndc_products, 100)
    unique_mechanisms = []
    seen_mechanisms = set()
    for item in mechanisms:
        key = json.dumps(item, ensure_ascii=False, sort_keys=True)
        if key not in seen_mechanisms:
            seen_mechanisms.add(key)
            unique_mechanisms.append(item)
    mechanisms_total = len(unique_mechanisms)
    mechanisms = unique_mechanisms[:100]

    identifier_truncation = {}
    for key in ("drugbank", "chembl", "unii"):
        if key in identifiers:
            identifiers[key], identifier_total = _unique_bounded(identifiers[key], 100)
            if identifier_total > len(identifiers[key]):
                identifier_truncation[key] = {
                    "total": identifier_total,
                }
            if not identifiers[key]:
                del identifiers[key]
    if identifiers:
        record["identifiers"] = identifiers
    if identifier_truncation:
        record["identifier_truncation"] = identifier_truncation

    # The visible array already gives its returned count.  Emit only the source
    # total and a truncation flag when values were actually omitted.
    summarized = False

    def add_values(name, values, total):
        nonlocal summarized
        if values:
            record[name] = values
        if total > len(values):
            record[name + "_total"] = total
            record[name + "_truncated"] = True
            summarized = True

    add_values("preferred_names", names, names_total)
    add_values("synonyms", synonyms, synonyms_total)
    add_values("mechanisms", mechanisms, mechanisms_total)
    add_values("target_symbols", target_symbols, targets_total)
    add_values("atc_codes", atc_codes, atc_total)
    add_values("us_ndc_products", ndc_products, ndc_products_total)
    if ndc_products:
        record["us_ndc_scope"] = (
            "United States NDC product-level names and classes; combination-product "
            "attributes must not be treated as properties of this ingredient alone."
        )
    if ndc_nested_truncated:
        summarized = True
    if identifier_truncation:
        summarized = True
    links = []
    record_id = record.get("_id")
    if isinstance(record_id, str) and record_id.strip():
        links.append({
            "title": "MyChem.info %s" % record_id, "scope": "record",
            "record_id": record_id,
            "url": "https://mychem.info/v1/chem/%s" % quote(record_id, safe=""),
        })
    if links:
        record["record_links"] = links
    return record, summarized


def _uniprot_xref_property(xref, key):
    properties = xref.get("properties") if isinstance(xref, dict) else None
    if not isinstance(properties, list):
        return None
    for item in properties:
        if not isinstance(item, dict):
            continue
        if str(item.get("key", "")).strip().lower() == key.lower():
            value = item.get("value")
            return str(value).strip() if value is not None else None
    return None


def _uniprot_cross_references(xrefs, sequence_length):
    """Keep compact structure rows plus exact counts from the untruncated set."""
    relevant = [
        x for x in xrefs
        if isinstance(x, dict) and x.get("database") in ("PDB", "AlphaFoldDB")
    ]
    compact_rows = []
    seen = set()
    for xref in relevant:
        key = (xref.get("database"), xref.get("id"))
        if not all(isinstance(value, str) and value.strip() for value in key) or key in seen:
            continue
        seen.add(key)
        compact = _brief(xref, ("database", "id"))
        for source_key, target_key in (
            ("Method", "method"), ("Resolution", "resolution"), ("Chains", "chains")
        ):
            value = _uniprot_xref_property(xref, source_key)
            if value:
                compact[target_key] = value
        compact_rows.append(compact)
    counts = {}
    for row in compact_rows:
        database = row.get("database")
        bucket = counts.setdefault(database, {"total": 0})
        bucket["total"] += 1
        if database == "PDB":
            method = row.get("method") or "unspecified"
            by_method = bucket.setdefault("by_method", {})
            by_method[method] = by_method.get(method, 0) + 1
    for bucket in counts.values():
        if isinstance(bucket.get("by_method"), dict):
            bucket["by_method"] = dict(sorted(bucket["by_method"].items()))

    selected = compact_rows[:100]
    if len(compact_rows) > len(selected):
        # Keep both structure-source types visible when the shared safety cap is
        # reached; this replaces at most one item and does not create a sample-
        # only view for normal-sized records.
        for database in ("PDB", "AlphaFoldDB"):
            if any(item.get("database") == database for item in compact_rows) \
                    and not any(item.get("database") == database for item in selected):
                replacement = next(item for item in compact_rows if item.get("database") == database)
                selected[-1] = replacement
    return selected, len(compact_rows), counts


def _uniprot_name_values(value):
    """Extract displayed names from UniProt's value/evidence wrapper objects."""
    values = value if isinstance(value, list) else [value]
    output = []
    for item in values:
        text = item.get("value") if isinstance(item, dict) else item
        if isinstance(text, str) and text.strip():
            output.append(text.strip())
    return output


def _uniprot_description(row):
    description = row.get("proteinDescription")
    if not isinstance(description, dict):
        return {}, False
    projected = {}
    preferred = description.get("recommendedName")
    preferred = preferred if isinstance(preferred, dict) else {}
    full_names = _uniprot_name_values(preferred.get("fullName"))
    if full_names:
        projected["protein_name"] = full_names[0]

    name_groups = {
        "protein_short_names": _uniprot_name_values(preferred.get("shortNames")),
        "ec_numbers": _uniprot_name_values(preferred.get("ecNumbers")),
        "alternative_protein_names": [],
        "submitted_protein_names": [],
        "allergen_names": _uniprot_name_values(description.get("allergenName")),
        "biotech_names": _uniprot_name_values(description.get("biotechName")),
        "cd_antigen_names": _uniprot_name_values(description.get("cdAntigenNames")),
        "international_nonproprietary_names": _uniprot_name_values(description.get("innNames")),
    }
    for item in description.get("alternativeNames", []) if isinstance(description.get("alternativeNames"), list) else []:
        if not isinstance(item, dict):
            continue
        name_groups["alternative_protein_names"].extend(_uniprot_name_values(item.get("fullName")))
        name_groups["protein_short_names"].extend(_uniprot_name_values(item.get("shortNames")))
        name_groups["ec_numbers"].extend(_uniprot_name_values(item.get("ecNumbers")))
    for item in description.get("submissionNames", []) if isinstance(description.get("submissionNames"), list) else []:
        if not isinstance(item, dict):
            continue
        name_groups["submitted_protein_names"].extend(_uniprot_name_values(item.get("fullName")))
        name_groups["protein_short_names"].extend(_uniprot_name_values(item.get("shortNames")))
        name_groups["ec_numbers"].extend(_uniprot_name_values(item.get("ecNumbers")))

    truncated = False
    for name, values in name_groups.items():
        selected, total = _unique_bounded(values, 100)
        if selected:
            projected[name] = selected
        if total > len(selected):
            projected[name + "_total"] = total
            projected[name + "_truncated"] = True
            truncated = True
    flag = description.get("flag")
    if isinstance(flag, str) and flag.strip():
        projected["protein_description_flag"] = flag.strip()
    return projected, truncated


def _uniprot_gene_names(row):
    groups = {
        "gene_symbols": [],
        "gene_synonyms": [],
        "ordered_locus_names": [],
        "orf_names": [],
    }
    for gene in row.get("genes", []) if isinstance(row.get("genes"), list) else []:
        if not isinstance(gene, dict):
            continue
        groups["gene_symbols"].extend(_uniprot_name_values(gene.get("geneName")))
        groups["gene_synonyms"].extend(_uniprot_name_values(gene.get("synonyms")))
        groups["ordered_locus_names"].extend(_uniprot_name_values(gene.get("orderedLocusNames")))
        groups["orf_names"].extend(_uniprot_name_values(gene.get("orfNames")))
    projected = {}
    truncated = False
    for name, values in groups.items():
        selected, total = _unique_bounded(values, 100)
        if selected:
            projected[name] = selected
        if total > len(selected):
            projected[name + "_total"] = total
            projected[name + "_truncated"] = True
            truncated = True
    return projected, truncated


def _uniprot_row(row):
    if not isinstance(row, dict):
        return row, False
    record = _brief(row, ("primaryAccession", "uniProtkbId", "entryType"))
    record_truncated = False
    accession = row.get("primaryAccession")
    record_url = None
    if isinstance(accession, str) and accession.strip():
        record_url = "https://www.uniprot.org/uniprotkb/%s" % quote(accession.strip(), safe="")
    description, description_truncated = _uniprot_description(row)
    record.update(description)
    gene_names, genes_truncated = _uniprot_gene_names(row)
    record.update(gene_names)
    record_truncated = description_truncated or genes_truncated
    organism = row.get("organism")
    if isinstance(organism, dict):
        organism = _brief(organism, ("scientificName", "commonName", "taxonId"))
        if organism:
            record["organism"] = organism
    sequence = row.get("sequence")
    if isinstance(sequence, dict):
        sequence = _brief(sequence, ("length", "molWeight", "crc64", "md5"))
        if sequence:
            record["sequence"] = sequence
    function_texts = []
    for comment in row.get("comments", []) if isinstance(row.get("comments"), list) else []:
        if not isinstance(comment, dict) or comment.get("commentType") != "FUNCTION":
            continue
        for text in comment.get("texts", []) if isinstance(comment.get("texts"), list) else []:
            value = text.get("value") if isinstance(text, dict) else None
            if isinstance(value, str) and value.strip():
                function_texts.append(value.strip())
    if function_texts:
        selected_functions, function_total = _unique_bounded(function_texts, 100)
        record["function_summary"] = selected_functions
        if function_total > len(selected_functions):
            record["function_summary_total"] = function_total
            record["function_summary_truncated"] = True
            record_truncated = True
    links = []
    if record_url:
        links.append({
            "title": "UniProtKB %s" % accession.strip(), "scope": "record",
            "record_id": accession.strip(), "url": record_url,
        })
    xrefs = row.get("uniProtKBCrossReferences")
    if isinstance(xrefs, list):
        sequence_length = sequence.get("length") if isinstance(sequence, dict) else None
        selected, xref_total, xref_counts = _uniprot_cross_references(xrefs, sequence_length)
        if selected:
            record["uniProtKBCrossReferences"] = selected
            record["structure_cross_reference_counts"] = xref_counts
            record["structure_interpretation_caveat"] = (
                "A UniProt cross-reference or deposited chain span is not direct verification "
                "of an experimental structure or proof that every residue was resolved. "
                "Do not infer a domain name/function from the residue range. For those claims, "
                "verify the original structure title, entity annotations or publication."
            )
        if xref_total > len(selected):
            record["structure_cross_references_truncated"] = True
            record_truncated = True
    if links:
        record["record_links"] = links
    return record, record_truncated


def _uniprot_search(p, client):
    query = _query(p, "query")
    limit = _limit(p)
    offset = _cursor(p, 100000)
    payload = client.json("https://rest.uniprot.org/uniprotkb/search", params={
        "query": query,
        "format": "json",
        "size": limit,
        "offset": offset,
        "fields": "accession,id,protein_name,gene_names,organism_name,length,cc_function,xref_pdb,xref_alphafolddb",
    }, headers={"Accept": "application/json"})
    projected = [_uniprot_row(row) for row in _dict_rows(payload, "results")]
    rows = [row for row, _ in projected]
    result = _paged(rows, None, offset, limit)
    if any(truncated for _, truncated in projected):
        result["truncated"] = True
        result["warnings"].append("One or more UniProt lists exceeded 100 unique values; omitted values are unknown.")
    return result


def _uniprot_get(p, client):
    accession = _id(p, "accession", r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", 32)
    payload = client.json("https://rest.uniprot.org/uniprotkb/%s.json" % quote(accession, safe=""), headers={"Accept": "application/json"})
    record, truncated = _uniprot_row(_require_dict(payload, "UniProt record"))
    warnings = ["One or more UniProt lists exceeded 100 unique values; omitted values are unknown."] if truncated else []
    return _result([record], warnings=warnings, truncated=truncated)


def _chembl_drug_targets(p, client):
    chembl_id = _id(p, "chembl_id", r"CHEMBL[0-9]+", 32).upper()
    limit = _limit(p)
    payload = client.json("https://www.ebi.ac.uk/chembl/api/data/mechanism.json", params={"molecule_chembl_id": chembl_id, "limit": limit})
    rows = [_brief(row, ("molecule_chembl_id", "target_chembl_id", "target_pref_name", "action_type", "mechanism_of_action", "mechanism_comment")) for row in _dict_rows(payload, "mechanisms")]
    meta = payload.get("page_meta", {}) if isinstance(payload, dict) else {}
    total = meta.get("total_count") if isinstance(meta, dict) else None
    truncated = isinstance(total, int) and total > len(rows)
    return _result(rows, total if isinstance(total, int) else None,
                   warnings=["ChEMBL mechanism queries are capped at 25 rows and this adapter does not expose page offsets."] if truncated else [],
                   truncated=truncated)


def _chembl_target(p, client):
    target = _id(p, "target_chembl_id", r"CHEMBL[0-9]+", 32).upper()
    payload = client.json("https://www.ebi.ac.uk/chembl/api/data/target/%s.json" % quote(target, safe=""))
    raw = _require_dict(payload, "ChEMBL target")
    record = _brief(raw, ("target_chembl_id", "pref_name", "target_type", "organism", "tax_id"))
    components = []
    for item in raw.get("target_components", []) if isinstance(raw.get("target_components"), list) else []:
        if not isinstance(item, dict):
            continue
        component = _brief(item, (
            "accession", "component_description", "component_id", "component_type", "relationship",
        ))
        synonyms = item.get("target_component_synonyms")
        synonyms = synonyms if isinstance(synonyms, list) else []
        xrefs = item.get("target_component_xrefs")
        xrefs = xrefs if isinstance(xrefs, list) else []
        gene_symbols = []
        other_synonyms = []
        for synonym in synonyms:
            if (isinstance(synonym, dict) and synonym.get("syn_type") == "GENE_SYMBOL"
                    and isinstance(synonym.get("component_synonym"), str)):
                gene_symbols.append(synonym["component_synonym"])
            elif isinstance(synonym, dict):
                compact = _brief(synonym, ("component_synonym", "syn_type"))
                if compact and compact not in other_synonyms:
                    other_synonyms.append(compact)
        if gene_symbols:
            component["gene_symbols"] = sorted(set(gene_symbols))
        if other_synonyms:
            component["synonyms"] = other_synonyms[:100]
        if len(other_synonyms) > 100:
            component.update(synonyms_total=len(other_synonyms), synonyms_truncated=True)
        projected_xrefs = []
        for xref in xrefs:
            if not isinstance(xref, dict):
                continue
            compact = _brief(xref, ("xref_id", "xref_name", "xref_src_db"))
            if compact and compact not in projected_xrefs:
                projected_xrefs.append(compact)
        if projected_xrefs:
            component["xrefs"] = projected_xrefs[:100]
        if len(projected_xrefs) > 100:
            component.update(xrefs_total=len(projected_xrefs), xrefs_truncated=True)
        components.append(component)
    components_total = len(components)
    components = components[:100]
    record["target_components"] = components
    components_truncated = len(components) < components_total
    if components_truncated:
        record.update(target_components_total=components_total, target_components_truncated=True)
    record["source_url"] = "https://www.ebi.ac.uk/chembl/explore/target/%s" % quote(target, safe="")
    nested_truncated = components_truncated or any(
        row.get("synonyms_truncated") or row.get("xrefs_truncated") for row in components
    )
    warnings = (["ChEMBL target components or nested identifiers exceeded the safety limit; omitted values are unknown."]
                if nested_truncated else [])
    return _result([record], warnings=warnings, truncated=nested_truncated)


def _reactome_id(p):
    return _id(p, "id", r"R-[A-Z]{3}-[0-9]+", 40)


def _reactome_search(p, client):
    query = _query(p, "query")
    limit = _limit(p)
    payload = client.json("https://reactome.org/ContentService/search/query", params={"query": query, "species": "Homo sapiens", "pageSize": limit})
    records = []
    for group in _dict_rows(payload, "results"):
        group = _require_dict(group, "Reactome result group")
        entries = _dict_rows(group, "entries")
        for row in entries:
            if not isinstance(row, dict):
                continue
            record = _brief(row, ("stId", "id", "name", "type", "species"))
            stable_id = record.get("stId")
            if isinstance(stable_id, str):
                record["source_url"] = "https://reactome.org/content/detail/%s" % quote(stable_id, safe="")
            records.append(record)
            if len(records) >= limit:
                break
        if len(records) >= limit:
            break
    total = payload.get("totalResults") if isinstance(payload, dict) else None
    truncated = isinstance(total, int) and total > len(records)
    warnings = ["Reactome search returns only its first result page; no resumable cursor is exposed by this request plan."] if truncated else []
    return _result(records, total if isinstance(total, int) else None, warnings=warnings, truncated=truncated)


def _reactome_get(p, client):
    stable_id = _reactome_id(p)
    payload = client.json("https://reactome.org/ContentService/data/query/%s" % quote(stable_id, safe=""))
    keys = ("stId", "displayName", "speciesName", "summation", "isInDisease", "disease")
    record = _brief(_require_dict(payload, "Reactome pathway"), keys)
    record["source_url"] = "https://reactome.org/content/detail/%s" % quote(stable_id, safe="")
    return _result([record])


def _reactome_participants(p, client):
    stable_id = _reactome_id(p)
    limit = _limit(p, 10, 200)
    payload = client.json("https://reactome.org/ContentService/data/participants/%s" % quote(stable_id, safe=""))
    rows = _require_list(payload, "Reactome participants")
    records = []
    pathway_url = "https://reactome.org/content/detail/%s" % quote(stable_id, safe="")
    for row in rows[:limit]:
        record = _brief(row, ("stId", "displayName", "schemaClass", "speciesName"))
        record.update(pathway_id=stable_id, pathway_source_url=pathway_url)
        records.append(record)
    warnings = ["Reactome participants were truncated locally and have no resumable cursor."] if len(rows) > limit else []
    result = _result(records, len(rows), warnings=warnings, truncated=len(rows) > limit)
    result["source_links"] = [{"title": "Reactome pathway %s" % stable_id, "url": pathway_url, "scope": "record", "record_id": stable_id}]
    return result


def _string_interactions(p, client):
    identifiers = _array(p, "identifiers", 25)
    for value in identifiers:
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
            raise ValueError("STRING identifiers contain an invalid value")
    species = p.get("species", 9606)
    if isinstance(species, bool) or not isinstance(species, int) or not 1 <= species <= 999999:
        raise ValueError("species must be a positive NCBI taxonomy integer")
    limit = _limit(p)
    payload = client.json("https://string-db.org/api/json/network", params={"identifiers": "\r".join(identifiers), "species": species, "limit": limit})
    rows = _require_list(payload, "STRING network")
    keys = ("stringId_A", "stringId_B", "preferredName_A", "preferredName_B", "score", "nscore", "fscore", "pscore", "ascore", "escore", "dscore", "tscore")
    return _result([_brief(row, keys) for row in rows], len(rows))


def _enrichr(p, client):
    genes = _array(p, "genes", 1000)
    library = _id(p, "library", r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", 128)
    limit = _limit(p, 10, 50)
    boundary = "biomedical-adapter-boundary"
    gene_text = "\n".join(genes)
    body = (
        "--%s\r\nContent-Disposition: form-data; name=\"list\"\r\n\r\n%s\r\n"
        "--%s\r\nContent-Disposition: form-data; name=\"description\"\r\n\r\ndoubao-biomedical-data-query\r\n"
        "--%s--\r\n" % (boundary, gene_text, boundary, boundary)
    )
    added = client.json("https://maayanlab.cloud/Enrichr/addList", method="POST", data=body, headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary}, ttl=0)
    list_id = added.get("userListId") if isinstance(added, dict) else None
    if isinstance(list_id, bool) or not isinstance(list_id, int):
        raise ValueError("Enrichr did not return userListId")
    payload = client.json("https://maayanlab.cloud/Enrichr/enrich", params={"userListId": list_id, "backgroundType": library}, ttl=0)
    payload = _require_dict(payload, "Enrichr enrichment")
    if library not in payload or not isinstance(payload[library], list):
        raise ValueError("Enrichr response is missing the requested library array")
    rows = payload[library]
    keys = ("rank", "term", "p_value", "z_score", "combined_score", "overlapping_genes", "adjusted_p_value")
    records = []
    for row in rows[:limit]:
        if isinstance(row, list):
            records.append({key: value for key, value in zip(keys, row)})
        elif isinstance(row, dict):
            records.append(_brief(row, keys))
    truncated = len(rows) > limit
    warnings = ["Enrichr results were truncated locally and the upload-scoped result cannot be resumed."] if truncated else []
    return _result(records, len(rows), warnings=warnings, truncated=truncated)


def _gprofiler(p, client):
    genes = _array(p, "genes", 1000)
    limit = _limit(p, 10, 50)
    payload = client.json("https://biit.cs.ut.ee/gprofiler/api/gost/profile/", method="POST", json_body={"organism": "hsapiens", "query": genes})
    rows = _dict_rows(payload, "result")
    records = [_brief(row, ("native", "name", "source", "p_value", "term_size", "query_size", "intersection_size", "effective_domain_size", "intersection")) for row in rows[:limit]]
    failed = (((payload.get("meta") or {}).get("genes_metadata") or {}).get("failed") or []) if isinstance(payload, dict) else []
    if not isinstance(failed, list):
        raise ValueError("g:Profiler unresolved-gene collection is not an array")
    unresolved = [str(value) for value in failed if str(value).strip()]
    unresolved_limit = 1000
    unresolved_truncated = len(unresolved) > unresolved_limit
    warnings = (["g:Profiler could not resolve one or more submitted genes; see filter_summary.unresolved_genes."]
                if unresolved else [])
    rows_truncated = len(rows) > limit
    if rows_truncated:
        warnings.append("g:Profiler results were truncated locally and have no resumable cursor.")
    if unresolved_truncated:
        warnings.append("g:Profiler unresolved genes exceeded the safety limit; omitted values are unknown.")
    result = _result(records, len(rows), warnings=warnings,
                     truncated=rows_truncated or unresolved_truncated)
    if unresolved:
        result["filter_summary"] = {"unresolved_genes": unresolved[:unresolved_limit]}
        if unresolved_truncated:
            result["filter_summary"].update(
                unresolved_genes_total=len(unresolved), unresolved_genes_truncated=True)
    return result


def _quickgo_annotations(p, client):
    product = _id(p, "gene_product_id", r"[A-Za-z][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+", 128)
    limit = _limit(p)
    page = _cursor(p, 100000) + 1
    payload = client.json("https://www.ebi.ac.uk/QuickGO/services/annotation/search", params={"geneProductId": product, "limit": limit, "page": page}, headers={"Accept": "application/json"})
    payload = _require_dict(payload, "QuickGO annotation envelope")
    rows = _dict_rows(payload, "results")
    page_info = _require_dict(payload.get("pageInfo"), "QuickGO pageInfo")
    number_of_hits = payload.get("numberOfHits")
    total_pages = page_info.get("total")
    if (isinstance(number_of_hits, bool) or not isinstance(number_of_hits, int)
            or number_of_hits < 0):
        raise ValueError("QuickGO response has no valid numberOfHits")
    if (isinstance(total_pages, bool) or not isinstance(total_pages, int)
            or total_pages < 0):
        raise ValueError("QuickGO response has no valid total page count")
    records = []
    source_url = "https://www.ebi.ac.uk/QuickGO/annotations?geneProductId=%s" % quote(product, safe="")
    for row in rows:
        if not isinstance(row, dict):
            continue
        record = _brief(row, (
            "id", "geneProductId", "symbol", "qualifier", "goId", "goName",
            "goEvidence", "evidenceCode", "goAspect", "reference", "taxonId",
            "taxonName", "assignedBy", "date",
        ))
        record["source_url"] = source_url
        records.append(record)
    return _result(records, number_of_hits, str(page) if page < total_pages else None)


def _quickgo_terms(p, client):
    ids = sorted(set(value.strip().upper() for value in _array(p, "go_ids", 25, 20)))
    if any(not re.fullmatch(r"GO:[0-9]+", value) for value in ids):
        raise ValueError("GO IDs must look like GO:0006915")
    encoded = quote(",".join(ids), safe="")
    payload = client.json("https://www.ebi.ac.uk/QuickGO/services/ontology/go/terms/%s" % encoded, headers={"Accept": "application/json"})
    rows = _dict_rows(payload, "results")
    records = []
    summarized = False
    text_limit = 12000
    list_limit = 100

    def unique_projection(values, keys):
        projected = []
        seen = set()
        for item in values:
            if not isinstance(item, dict):
                continue
            compact = _brief(item, keys)
            compact = {key:value for key, value in compact.items() if value not in (None, "", [], {})}
            if not compact:
                continue
            marker = json.dumps(compact, ensure_ascii=False, sort_keys=True)
            if marker in seen:
                continue
            seen.add(marker)
            projected.append(compact)
        return projected

    for row in rows:
        if not isinstance(row, dict):
            continue
        record = _brief(row, ("id", "name", "aspect", "isObsolete", "usage"))
        definition = row.get("definition")
        if isinstance(definition, dict):
            projected_definition = {}
            definition_text = definition.get("text")
            if isinstance(definition_text, str) and definition_text.strip():
                definition_text = definition_text.strip()
                projected_definition["text"] = definition_text[:text_limit]
                if len(definition_text) > text_limit:
                    projected_definition["text_chars_total"] = len(definition_text)
                    projected_definition["text_truncated"] = True
            xrefs = definition.get("xrefs") if isinstance(definition.get("xrefs"), list) else []
            projected_xrefs = unique_projection(xrefs, ("dbCode", "dbId"))
            if projected_xrefs:
                projected_definition["xrefs"] = projected_xrefs[:list_limit]
                if len(projected_xrefs) > list_limit:
                    projected_definition["xrefs_total"] = len(projected_xrefs)
                    projected_definition["xrefs_truncated"] = True
            if projected_definition:
                record["definition"] = projected_definition
        comment = row.get("comment")
        if isinstance(comment, str) and comment.strip():
            comment = comment.strip()
            record["comment"] = comment[:text_limit]
            if len(comment) > text_limit:
                record["comment_chars_total"] = len(comment)
                record["comment_truncated"] = True
        synonyms = row.get("synonyms") if isinstance(row.get("synonyms"), list) else []
        projected_synonyms = unique_projection(synonyms, ("name", "type"))
        if projected_synonyms:
            record["synonyms"] = projected_synonyms[:list_limit]
            if len(projected_synonyms) > list_limit:
                record["synonyms_total"] = len(projected_synonyms)
                record["synonyms_truncated"] = True
        children = row.get("children") if isinstance(row.get("children"), list) else []
        projected_children = unique_projection(children, ("id", "relation"))
        if projected_children:
            record["children"] = projected_children[:list_limit]
            if len(projected_children) > list_limit:
                record["children_total"] = len(projected_children)
                record["children_truncated"] = True
        go_id = record.get("id")
        if isinstance(go_id, str):
            record["source_url"] = "https://www.ebi.ac.uk/QuickGO/term/%s" % quote(go_id, safe="")
        row_summarized = bool(
            (record.get("definition") or {}).get("xrefs_truncated")
            or (record.get("definition") or {}).get("text_truncated")
            or record.get("comment_truncated")
            or record.get("synonyms_truncated")
            or record.get("children_truncated")
        )
        summarized = summarized or row_summarized
        records.append(record)
    warnings = (["QuickGO term relations or text were summarized; omitted values are unknown."]
                if summarized else [])
    return _result(records, len(records), warnings=warnings, truncated=summarized)


def _ols_search(p, client):
    query = _query(p, "query")
    limit = _limit(p, 10, 50)
    offset = _cursor(p, 10000)
    payload = client.json("https://www.ebi.ac.uk/ols4/api/search", params={"q": query, "rows": limit, "start": offset, "groupField": "iri", "ontology": OLS_ONTOLOGIES})
    response = payload.get("response", {}) if isinstance(payload, dict) else {}
    rows = response.get("docs", []) if isinstance(response, dict) else []
    rows = rows if isinstance(rows, list) else []
    # ``ontology_prefix``/``short_form`` duplicate ``ontology_name``/``obo_id``
    # for normal OLS hits.  Keep one canonical label and identifier pair.
    keys = ("ontology_name", "obo_id", "label", "type")
    records = []
    summarized = False
    for row in rows:
        if not isinstance(row, dict):
            continue
        record = _brief(row, keys)
        record = {
            key: value for key, value in record.items()
            if value not in (None, "", [], {})
        }
        raw_descriptions = (row.get("description")
                            if isinstance(row.get("description"), list)
                            else [row.get("description")])
        descriptions = []
        seen_descriptions = set()
        for value in raw_descriptions:
            if not isinstance(value, str) or not value.strip():
                continue
            text = value.strip()
            key = text.casefold()
            if key not in seen_descriptions:
                seen_descriptions.add(key)
                descriptions.append(text)
        description_total = len(descriptions)
        projected_descriptions = []
        description_chars_budget = 12000
        description_text_truncated = False
        for description in descriptions:
            if description_chars_budget <= 0:
                description_text_truncated = True
                break
            retained = description[:description_chars_budget]
            projected_descriptions.append(retained)
            description_chars_budget -= len(retained)
            if len(retained) < len(description):
                description_text_truncated = True
                break
        if projected_descriptions:
            record["descriptions"] = projected_descriptions
        descriptions_truncated = (
            len(projected_descriptions) < description_total
            or description_text_truncated
        )
        if descriptions_truncated:
            record["descriptions_total"] = description_total
            record["descriptions_truncated"] = True
            if description_text_truncated:
                record["description_chars_total"] = sum(len(item) for item in descriptions)
        synonyms, synonyms_total = _unique_bounded(
            _text_values(row.get("exact_synonyms")), 100
        )
        if synonyms:
            record["exact_synonyms"] = synonyms
        synonyms_truncated = len(synonyms) < synonyms_total
        if synonyms_truncated:
            record["exact_synonyms_total"] = synonyms_total
            record["exact_synonyms_truncated"] = True
        iri = row.get("iri")
        if isinstance(iri, str) and iri.startswith(("http://", "https://")):
            record["record_links"] = [{
                "title": "OLS %s" % (record.get("obo_id") or record.get("label") or "record"),
                "scope": "record",
                "record_id": record.get("obo_id"),
                "url": iri,
            }]
        row_summarized = descriptions_truncated or synonyms_truncated
        summarized = summarized or row_summarized
        records.append(record)
    total = response.get("numFound") if isinstance(response, dict) else None
    result = _paged(records, total if isinstance(total, int) else None, offset, limit)
    if summarized:
        result["truncated"] = True
        result["warnings"].append("OLS descriptions or exact synonyms exceeded safety limits; omitted values are unknown.")
    return result


def _hpo_search(p, client):
    limit = _limit(p, 10, 20)
    payload = client.json("https://ontology.jax.org/api/hp/search", params={"q": _query(p, "query")})
    rows = _dict_rows(payload, "terms")
    truncated = len(rows) > limit
    warnings = ["HPO results were truncated locally and the endpoint exposes no resumable cursor."] if truncated else []
    return _result([_brief(row, ("id", "name")) for row in rows[:limit]], len(rows), warnings=warnings, truncated=truncated)


def _hpo_get(p, client):
    term_id = _hpo(_query(p, "id", 20))
    payload = client.json("https://ontology.jax.org/api/hp/terms/%s" % quote(term_id, safe=""))
    return _result([_brief(_require_dict(payload, "HPO term"), ("id", "name"))])


def _monarch_disease(p, client, mode):
    disease_id = _id(p, "disease_id", r"[A-Za-z][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+", 128)
    limit = _limit(p, 10, 200)
    params = {"limit": limit}
    if mode == "phenotypes":
        params.update({"subject": disease_id, "object_category": "biolink:PhenotypicFeature"})
    else:
        params.update({"object": disease_id, "subject_category": "biolink:Gene" if mode == "genes" else "biolink:Genotype"})
    payload = client.json("https://api-v3.monarchinitiative.org/v3/api/association", params=params)
    rows = _dict_rows(payload, "items")
    total = payload.get("total") if isinstance(payload, dict) else None
    keys = ("subject", "subject_label", "subject_taxon_label", "predicate", "object", "object_label", "primary_knowledge_source", "provided_by", "evidence_count", "qualifiers_label", "frequency_qualifier_label", "onset_qualifier_label", "sex_qualifier_label", "stage_qualifier_label")
    truncated = isinstance(total, int) and total > len(rows)
    warnings = ["Monarch association results are capped by this request and the source plan exposes no offset."] if truncated else []
    return _result([_brief(row, keys) for row in rows], total if isinstance(total, int) else None,
                   warnings=warnings, truncated=truncated)


def _monarch_genes(p, client):
    return _monarch_disease(p, client, "genes")


def _monarch_phenotypes(p, client):
    return _monarch_disease(p, client, "phenotypes")


def _monarch_models(p, client):
    return _monarch_disease(p, client, "models")


def _monarch_phenotype_diseases(p, client):
    hpo_ids = sorted(set(_hpo(v) for v in _array(p, "hpo_ids", 20, 20)))
    limit = _limit(p, 10, 50)
    termset = ",".join(hpo_ids)
    payload = client.json("https://api-v3.monarchinitiative.org/v3/api/semsim/search/%s/Human%%20Diseases" % quote(termset, safe=""), params={"limit": limit})
    rows = _require_list(payload, "Monarch semantic similarity") if isinstance(payload, list) else _dict_rows(payload, "items")
    records = []
    for row in rows[:limit]:
        if not isinstance(row, dict):
            continue
        subject = row.get("subject", {})
        records.append({"id": subject.get("id"), "name": subject.get("name"), "score": row.get("score")})
    truncated = len(rows) > limit
    return _result(records, len(rows),
                   warnings=["Monarch semantic-similarity results are capped and not resumable."] if truncated else [],
                   truncated=truncated)


def _interpro_domains(p, client):
    accession = _id(p, "accession", r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", 32)
    limit = _limit(p)
    page = _cursor(p, 10000) + 1
    payload = client.json("https://www.ebi.ac.uk/interpro/api/entry/interpro/protein/uniprot/%s/" % quote(accession, safe=""), params={"page_size": limit, "page": page})
    rows = _dict_rows(payload, "results")
    records = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        metadata = row.get("metadata", {}) if isinstance(row.get("metadata"), dict) else {}
        ranges = []
        for protein in row.get("proteins", []) if isinstance(row.get("proteins"), list) else []:
            for location in protein.get("entry_protein_locations", []) if isinstance(protein, dict) else []:
                for fragment in location.get("fragments", []) if isinstance(location, dict) else []:
                    if isinstance(fragment, dict):
                        ranges.append(_brief(fragment, ("start", "end", "dc-status")))
        records.append({"accession": metadata.get("accession"), "name": metadata.get("name"), "type": metadata.get("type"), "ranges": ranges})
    total = payload.get("count") if isinstance(payload, dict) else None
    next_cursor = str(page) if payload.get("next") else None
    return _result(records, total if isinstance(total, int) else None, next_cursor)


def _complexportal(p, client):
    accession = _id(p, "accession", r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", 32)
    limit = _limit(p)
    payload = client.json("https://www.ebi.ac.uk/intact/complex-ws/search/%s" % quote(accession, safe=""), params={"number": 100, "filters": 'species_f:("Homo sapiens")'})
    rows = _dict_rows(payload, "elements")
    exact_matches = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        interactors = row.get("interactors", [])
        if not isinstance(interactors, list):
            raise ValueError("ComplexPortal interactors collection is not an array")
        if not any(isinstance(x, dict) and str(x.get("identifier", "")).upper() == accession.upper() and str(x.get("interactorType", "")).lower() == "protein" for x in interactors):
            continue
        projected_interactors = []
        for interactor in interactors:
            if not isinstance(interactor, dict):
                continue
            projected_interactors.append(_brief(interactor, (
                "identifier", "name", "description", "stochiometry",
                "stoichiometry", "interactorType", "biologicalRole",
            )))
        record = _brief(row, ("complexAC", "complexName", "description", "predictedComplex"))
        record["interactors"] = projected_interactors
        exact_matches.append(record)
    total = len(exact_matches)
    records = exact_matches[:limit]
    truncated = total > limit
    warnings = ["ComplexPortal matches were truncated locally and cannot be resumed."] if truncated else []
    return _result(records, total, warnings=warnings, truncated=truncated)


OT_DISEASE_TARGETS = """query DiseaseGenes($efoId: String!, $size: Int!) { disease(efoId: $efoId) { id name associatedTargets(page: {index: 0, size: $size}) { count rows { score datatypeScores { id score } datasourceScores { id score } target { id approvedSymbol approvedName } } } } }"""
OT_DRUG = """query DrugSections($chemblId: String!) { drug(chemblId: $chemblId) { id name indications { rows { maxClinicalStage disease { name } } } mechanismsOfAction { rows { targets { approvedSymbol approvedName } } } } }"""
OT_DRUGGABILITY = """query TargetDruggabilityContext($ensemblId: String!) { target(ensemblId: $ensemblId) { tractability { label modality value } safetyLiabilities { event datasource effects { direction dosing } biosamples { tissueLabel cellLabel cellFormat } } } }"""


def _graphql(client, url, query, variables):
    payload = client.json(url, method="POST", json_body={"query": query, "variables": variables})
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        raise ValueError("GraphQL response did not contain a data object")
    return data


def _opentargets_disease(p, client):
    disease = _id(p, "disease_id", r"[A-Za-z][A-Za-z0-9_:-]+", 128).replace(":", "_")
    limit = _limit(p)
    data = _graphql(client, "https://api.platform.opentargets.org/api/v4/graphql", OT_DISEASE_TARGETS, {"efoId": disease, "size": limit})
    node = data.get("disease")
    if node is None:
        return _result([], 0)
    node = _require_dict(node, "Open Targets disease")
    associated = _require_dict(node.get("associatedTargets"), "Open Targets associatedTargets")
    raw_rows = _dict_rows(associated, "rows")
    rows = []
    nested_truncated = False

    def compact_scores(values):
        projected = []
        seen = set()
        if not isinstance(values, list):
            return projected, 0
        for item in values:
            if not isinstance(item, dict):
                continue
            compact = _brief(item, ("id", "score"))
            compact = {key:value for key, value in compact.items() if value not in (None, "", [], {})}
            if not compact:
                continue
            marker = json.dumps(compact, ensure_ascii=False, sort_keys=True)
            if marker in seen:
                continue
            seen.add(marker)
            projected.append(compact)
        return projected[:100], len(projected)

    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        target = raw.get("target") if isinstance(raw.get("target"), dict) else {}
        target_id = target.get("id")
        datatype_scores, datatype_total = compact_scores(raw.get("datatypeScores"))
        datasource_scores, datasource_total = compact_scores(raw.get("datasourceScores"))
        row = {
            "target_id": target_id,
            "target_symbol": target.get("approvedSymbol"),
            "target_name": target.get("approvedName"),
            "association_score": raw.get("score"),
            "datatype_scores": datatype_scores,
            "datasource_scores": datasource_scores,
        }
        row = {key:value for key, value in row.items() if value not in (None, [], "")}
        if datatype_total > len(datatype_scores):
            row.update(datatype_scores_total=datatype_total, datatype_scores_truncated=True)
            nested_truncated = True
        if datasource_total > len(datasource_scores):
            row.update(datasource_scores_total=datasource_total, datasource_scores_truncated=True)
            nested_truncated = True
        if isinstance(target_id, str) and target_id:
            row["record_links"] = [{
                "title": "Open Targets %s" % (row.get("target_symbol") or target_id),
                "scope": "record", "record_id": target_id,
                "url": "https://platform.opentargets.org/target/%s" % quote(target_id, safe=""),
            }]
        rows.append(row)
    count = associated.get("count")
    total = count if isinstance(count, int) and not isinstance(count, bool) and count >= 0 else None
    page_truncated = total is not None and total > len(raw_rows)
    warnings = []
    if page_truncated:
        warnings.append("Open Targets associated-target rows are capped at the requested size and the query has no resumable cursor.")
    if nested_truncated:
        warnings.append("Open Targets per-target score lists exceeded the safety limit; omitted scores are unknown.")
    return _result(rows, total, warnings=warnings, truncated=page_truncated or nested_truncated)


def _opentargets_drug(p, client):
    chembl = _id(p, "chembl_id", r"CHEMBL[0-9]+", 32).upper()
    # ``limit`` remains accepted so existing callers do not fail validation,
    # but an exact drug lookup must not use a search-page preference to discard
    # useful sections already returned for that one record.
    _limit(p)
    data = _graphql(client, "https://api.platform.opentargets.org/api/v4/graphql", OT_DRUG, {"chemblId": chembl})
    drug = data.get("drug")
    if not isinstance(drug, dict):
        return _result([], 0)
    out = _brief(drug, ("id", "name"))
    raw_indications = _dict_rows(_require_dict(drug.get("indications"), "Open Targets indications"), "rows")
    raw_mechanisms = _dict_rows(_require_dict(drug.get("mechanismsOfAction"), "Open Targets mechanismsOfAction"), "rows")
    # A high guard protects pathological responses; normal records, including
    # hundreds of distinct indications, pass through in full after de-duplication.
    indications, indications_total = _unique_projected(raw_indications, 1000)
    mechanisms, mechanisms_total = _unique_projected(raw_mechanisms, 1000)
    if indications:
        out["indications"] = indications
    if mechanisms:
        out["mechanismsOfAction"] = mechanisms
    truncated = indications_total > len(indications) or mechanisms_total > len(mechanisms)
    if indications_total > len(indications):
        out.update(indications_total=indications_total, indications_truncated=True)
    if mechanisms_total > len(mechanisms):
        out.update(mechanismsOfAction_total=mechanisms_total, mechanismsOfAction_truncated=True)
    out["record_links"] = [{
        "title": "Open Targets drug %s" % (out.get("name") or chembl),
        "scope": "record", "record_id": chembl,
        "url": "https://platform.opentargets.org/drug/%s" % quote(chembl, safe=""),
    }]
    warnings = ["Open Targets drug sections exceeded the global safety guard; omitted values are unknown."] if truncated else []
    return _result([out], 1, warnings=warnings, truncated=truncated)


def _opentargets_druggability(p, client):
    ensembl = _ensembl(p)
    data = _graphql(client, "https://api.platform.opentargets.org/api/v4/graphql", OT_DRUGGABILITY, {"ensemblId": ensembl})
    target = data.get("target")
    return _result([target] if isinstance(target, dict) else [], 1 if isinstance(target, dict) else 0)


DGIDB_QUERY = """query DgidbGeneDruggability($gene: String!, $first: Int!) { genes(names: [$gene], first: $first) { nodes { name geneCategories { name } interactions { drug { name approved } interactionScore interactionTypes { type } sources { sourceDbName } } } } }"""


def _dgidb(p, client):
    gene = _symbol(p, "gene").upper()
    limit = _limit(p, 10, 15)
    data = _graphql(client, "https://dgidb.org/api/graphql", DGIDB_QUERY, {"gene": gene, "first": 1})
    genes = _require_dict(data.get("genes"), "DGIdb genes connection")
    nodes = _dict_rows(genes, "nodes")
    if not nodes or not isinstance(nodes[0], dict):
        return _result([], 0)
    node = nodes[0]
    categories = sorted({str(x.get("name")).strip() for x in _dict_rows(node, "geneCategories") if isinstance(x, dict) and x.get("name")})
    interactions = []
    for row in _dict_rows(node, "interactions"):
        if not isinstance(row, dict):
            continue
        compact = {
            "drug": (row.get("drug") or {}).get("name") if isinstance(row.get("drug"), dict) else None,
            "approved": (row.get("drug") or {}).get("approved") if isinstance(row.get("drug"), dict) else None,
            "score": row.get("interactionScore"),
            "interaction_types": sorted({x.get("type") for x in _dict_rows(row, "interactionTypes") if isinstance(x, dict) and x.get("type")}),
            "sources": sorted({x.get("sourceDbName") for x in _dict_rows(row, "sources") if isinstance(x, dict) and x.get("sourceDbName")}),
        }
        interactions.append({key:value for key, value in compact.items() if value not in (None, "", [], {})})
    interactions.sort(key=lambda row: (row.get("score") is None, -(row.get("score") or 0), str(row.get("drug") or "")))
    truncated = len(interactions) > limit
    record = {
        "gene": node.get("name") or gene,
        "categories": categories,
        "interactions": interactions[:limit],
    }
    if truncated:
        record.update(interactions_total=len(interactions), interactions_truncated=True)
    return _result([record], 1,
                   warnings=["DGIdb interactions were truncated locally and cannot be resumed."] if truncated else [],
                   truncated=truncated)


CIVIC_QUERY = """query CivicContext($molecularProfileName: String, $therapyName: String, $diseaseName: String, $first: Int!) { evidenceItems(molecularProfileName: $molecularProfileName, therapyName: $therapyName, diseaseName: $diseaseName, status: ACCEPTED, first: $first) { totalCount nodes { id name link evidenceType evidenceLevel evidenceDirection significance molecularProfile { name } disease { displayName } therapies { name } source { citation sourceType publicationYear } } } assertions(molecularProfileName: $molecularProfileName, therapyName: $therapyName, diseaseName: $diseaseName, status: ACCEPTED, first: $first) { totalCount nodes { id name link assertionType assertionDirection ampLevel significance molecularProfile { name } disease { displayName } therapies { name } summary approvals { totalCount } } } }"""
CIVIC_VARIANT_QUERY = """query CivicVariantLookup($variantName: String!, $first: Int!) { variants(name: $variantName, first: $first) { totalCount nodes { id name deprecated link singleVariantMolecularProfileId feature { id name } } } }"""
CIVIC_EVIDENCE_BY_MP_QUERY = """query CivicEvidenceByMolecularProfile($molecularProfileId: Int!, $first: Int!, $after: String) { evidenceItems(molecularProfileId: $molecularProfileId, status: ACCEPTED, first: $first, after: $after) { totalCount pageInfo { hasNextPage endCursor } nodes { id name link evidenceType evidenceLevel evidenceDirection significance molecularProfile { id name } disease { displayName } therapies { name } source { citation sourceType publicationYear } } } }"""
CIVIC_ASSERTIONS_BY_MP_QUERY = """query CivicAssertionsByMolecularProfile($molecularProfileId: Int!, $first: Int!, $after: String) { assertions(molecularProfileId: $molecularProfileId, status: ACCEPTED, first: $first, after: $after) { totalCount pageInfo { hasNextPage endCursor } nodes { id name link assertionType assertionDirection ampLevel significance molecularProfile { id name } disease { displayName } therapies { name } summary approvals { totalCount } } } }"""


def _civic_public_url(value, kind, identifier):
    if isinstance(value, str) and value.startswith(("https://", "http://")):
        return value
    if isinstance(value, str) and value.startswith("/"):
        path = value.rstrip("/")
        if isinstance(identifier, int) and path == "/%s/%s" % (kind, identifier):
            path += "/summary"
        return "https://civicdb.org" + path
    if isinstance(identifier, int):
        return "https://civicdb.org/%s/%s/summary" % (kind, identifier)
    return None


def _civic_project_record(row, record_type, path, identifier_type, molecular_profile_id=None):
    """Keep CIViC evidence content while removing query-fixed/raw-link fields."""
    projected = {
        key: value for key, value in row.items()
        if key not in ("link", "status")
    }
    projected.update(
        record_type=record_type,
        identifier_namespace="CIViC",
        identifier_type=identifier_type,
        source_url=_civic_public_url(row.get("link"), path, row.get("id")),
    )
    if molecular_profile_id is not None:
        projected["molecular_profile_id"] = molecular_profile_id
    return projected


def _civic(p, client):
    kind = _query(p, "filter_type", 32).lower()
    variable = {"molecular_profile": "molecularProfileName", "therapy": "therapyName", "disease": "diseaseName"}.get(kind)
    if not variable:
        raise ValueError("filter_type must be molecular_profile, therapy, or disease")
    value = _query(p, "query", 256)
    limit = _limit(p)
    variables = {"first": limit, variable: value}
    data = _graphql(client, "https://civicdb.org/api/graphql", CIVIC_QUERY, variables)
    evidence = _require_dict(data.get("evidenceItems"), "CIViC evidenceItems")
    assertions = _require_dict(data.get("assertions"), "CIViC assertions")
    evidence_rows = _dict_rows(evidence, "nodes")
    assertion_rows = _dict_rows(assertions, "nodes")
    evidence_records = [
        _civic_project_record(row, "evidence_item", "evidence", "CIViC evidence item ID")
        for row in evidence_rows if isinstance(row, dict)
    ]
    assertion_records = [
        _civic_project_record(row, "assertion", "assertions", "CIViC assertion ID")
        for row in assertion_rows if isinstance(row, dict)
    ]
    # The public context operation has one combined caller limit while CIViC
    # exposes two independent connections. Interleave the two record classes
    # before returning so the generic envelope cap cannot silently discard all
    # assertions after evidence items. Completeness-sensitive callers must use
    # the two independently paged molecular-profile operations below.
    records = []
    for index in range(max(len(evidence_records), len(assertion_records))):
        if index < len(evidence_records) and len(records) < limit:
            records.append(evidence_records[index])
        if index < len(assertion_records) and len(records) < limit:
            records.append(assertion_records[index])
        if len(records) >= limit:
            break
    evidence_total = evidence.get("totalCount") if isinstance(evidence.get("totalCount"), int) else None
    assertion_total = assertions.get("totalCount") if isinstance(assertions.get("totalCount"), int) else None
    total = (evidence_total or 0) + (assertion_total or 0)
    warnings = ["CIViC evidence/assertion connections are fetched independently, then share one combined result cap; this query exposes no resumable cursor."] if total > len(records) else []
    result = _result(records, total, warnings=warnings, truncated=total > len(records))
    result["record_counts"] = {
        "accepted_evidence_items_total": evidence_total,
        "accepted_assertions_total": assertion_total,
    }
    result["warnings"].append(
        "Evidence-item and assertion totals are separate namespaces; never report the combined total as either class. Use the paged molecular-profile operations when completeness matters."
    )
    return result


def _civic_molecular_profile_connection(p, client, record_type):
    molecular_profile_id = p.get("molecular_profile_id")
    if isinstance(molecular_profile_id, bool) or not isinstance(molecular_profile_id, int) or molecular_profile_id <= 0:
        raise ValueError("molecular_profile_id must be a positive integer")
    limit = _limit(p, 10, 20)
    cursor = p.get("cursor")
    if cursor in (None, ""):
        cursor = None
    elif not isinstance(cursor, str) or len(cursor) > 4096 or any(ord(ch) < 32 for ch in cursor):
        raise ValueError("cursor must be a bounded opaque string")
    if record_type == "evidence_item":
        query, connection_name, path, identifier_type = (
            CIVIC_EVIDENCE_BY_MP_QUERY, "evidenceItems", "evidence", "CIViC evidence item ID"
        )
    else:
        query, connection_name, path, identifier_type = (
            CIVIC_ASSERTIONS_BY_MP_QUERY, "assertions", "assertions", "CIViC assertion ID"
        )
    data = _graphql(client, "https://civicdb.org/api/graphql", query, {
        "molecularProfileId": molecular_profile_id, "first": limit, "after": cursor,
    })
    connection = _require_dict(data.get(connection_name), "CIViC %s connection" % connection_name)
    nodes = _dict_rows(connection, "nodes")
    records = []
    for raw in nodes:
        if not isinstance(raw, dict):
            continue
        row = _civic_project_record(
            raw, record_type, path, identifier_type,
            molecular_profile_id=molecular_profile_id,
        )
        records.append(row)
    page_info = connection.get("pageInfo")
    page_info = page_info if isinstance(page_info, dict) else {}
    next_cursor = page_info.get("endCursor") if page_info.get("hasNextPage") is True else None
    if next_cursor is not None and not isinstance(next_cursor, str):
        raise ValueError("CIViC returned an invalid page cursor")
    total = connection.get("totalCount")
    total = total if isinstance(total, int) and not isinstance(total, bool) else None
    return _result(records, total, next_cursor)


def _civic_evidence_by_molecular_profile(p, client):
    return _civic_molecular_profile_connection(p, client, "evidence_item")


def _civic_assertions_by_molecular_profile(p, client):
    return _civic_molecular_profile_connection(p, client, "assertion")


def _civic_variant_lookup(p, client):
    gene = _symbol(p, "gene").upper()
    variant = _query(p, "variant", 128)
    limit = _limit(p, 10, 25)
    data = _graphql(
        client,
        "https://civicdb.org/api/graphql",
        CIVIC_VARIANT_QUERY,
        {"variantName": variant, "first": limit},
    )
    connection = _require_dict(data.get("variants"), "CIViC variants")
    nodes = _dict_rows(connection, "nodes")
    records = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        feature = node.get("feature")
        feature = feature if isinstance(feature, dict) else {}
        if str(feature.get("name", "")).strip().upper() != gene:
            continue
        if str(node.get("name", "")).strip().casefold() != variant.casefold():
            continue
        civic_id = node.get("id")
        if isinstance(civic_id, bool) or not isinstance(civic_id, int):
            raise ValueError("CIViC variant returned an invalid identifier")
        records.append({
            "identifier_namespace": "CIViC",
            "identifier_type": "CIViC variant ID",
            "civic_variant_id": civic_id,
            "gene": feature.get("name"),
            "feature_id": feature.get("id"),
            "variant_name": node.get("name"),
            "deprecated": node.get("deprecated"),
            "single_variant_molecular_profile_id": node.get("singleVariantMolecularProfileId"),
            "source_url": _civic_public_url(node.get("link"), "variants", civic_id),
        })
    upstream_total = connection.get("totalCount")
    warnings = []
    if isinstance(upstream_total, int) and upstream_total > len(records):
        warnings.append("Broader CIViC name matches were excluded because gene or variant name was not exact.")
    return _result(records, len(records), warnings=warnings)


def _civic_variant_context(p, client):
    """Return variant identity plus independently accounted evidence/assertion pages."""
    variant_result = _civic_variant_lookup(p, client)
    variants = variant_result.get("records", [])
    if not variants:
        result = _result([], 0, warnings=variant_result.get("warnings", []))
        result["component_status"] = {
            "variant": "no_results", "evidence_items": "not_started", "assertions": "not_started",
        }
        return result

    variant = variants[0]
    molecular_profile_id = variant.get("single_variant_molecular_profile_id")
    if isinstance(molecular_profile_id, bool) or not isinstance(molecular_profile_id, int):
        result = _result([variant], None, warnings=[
            "The exact variant did not expose a usable single-variant molecular profile ID; evidence-item and assertion queries were not started."
        ])
        result["component_status"] = {
            "variant": "obtained", "evidence_items": "not_started", "assertions": "not_started",
        }
        return result

    limit = _limit(p, 5, 20)
    connection_params = {"molecular_profile_id": molecular_profile_id, "limit": limit}
    evidence = _civic_molecular_profile_connection(connection_params, client, "evidence_item")
    assertions = _civic_molecular_profile_connection(connection_params, client, "assertion")
    evidence_records = evidence.get("records", [])
    assertion_records = assertions.get("records", [])
    records = [variant] + evidence_records + assertion_records
    evidence_cursor = evidence.get("next_cursor")
    assertion_cursor = assertions.get("next_cursor")
    warnings = list(variant_result.get("warnings", []))
    if evidence_cursor or assertion_cursor:
        warnings.append(
            "CIViC evidence items and assertions have independent pagination; one or both returned pages are partial."
        )
    result = _result(records, None, warnings=warnings, truncated=bool(evidence_cursor or assertion_cursor))
    result["record_counts"] = {
        "exact_variants_returned": 1,
        "accepted_evidence_items_total": evidence.get("total"),
        "accepted_evidence_items_returned": len(evidence_records),
        "accepted_assertions_total": assertions.get("total"),
        "accepted_assertions_returned": len(assertion_records),
    }
    result["component_status"] = {
        "variant": "obtained",
        "evidence_items": "obtained" if evidence_records else "no_results",
        "assertions": "obtained" if assertion_records else "no_results",
    }
    page_cursors = {}
    if evidence_cursor:
        page_cursors["evidence_items"] = evidence_cursor
    if assertion_cursor:
        page_cursors["assertions"] = assertion_cursor
    if page_cursors:
        result["page_cursors"] = page_cursors
    return result


def _cbio_gene(p, client):
    gene = _symbol(p, "gene")
    payload = client.json("https://www.cbioportal.org/api/genes", params={"keyword": gene, "pageSize": 1, "pageNumber": 0})
    rows = _require_list(payload, "cBioPortal genes")
    return _result([_brief(row, ("entrezGeneId", "hugoGeneSymbol", "type")) for row in rows[:1]], len(rows))


def _cbio_study(p, client):
    study = _id(p, "study_id", r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", 128)
    payload = client.json("https://www.cbioportal.org/api/studies/%s" % quote(study, safe=""))
    keys = ("studyId", "name", "description", "publicStudy", "allSampleCount", "sequencedSampleCount", "cancerTypeId", "referenceGenome")
    return _result([_brief(_require_dict(payload, "cBioPortal study"), keys)])


def _cbio_mutations(p, client):
    profile = _id(p, "molecular_profile_id", r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", 128)
    samples = _id(p, "sample_list_id", r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", 128)
    entrez = p.get("entrez_gene_id")
    if isinstance(entrez, bool) or not isinstance(entrez, int) or not 1 <= entrez <= 2_147_483_647:
        raise ValueError("entrez_gene_id must be a positive integer")
    limit = _limit(p, 25, 500)
    page = _cursor(p, 10000)
    payload = client.json("https://www.cbioportal.org/api/molecular-profiles/%s/mutations" % quote(profile, safe=""), params={"sampleListId": samples, "entrezGeneId": entrez, "pageSize": limit, "pageNumber": page})
    rows = _require_list(payload, "cBioPortal mutations")
    records = []
    for row in rows:
        compact = _brief(row, (
            "sampleId", "patientId", "entrezGeneId", "mutationType", "proteinChange",
            "chr", "startPosition", "endPosition", "referenceAllele", "variantAllele",
            "ncbiBuild", "variantType",
        ))
        gene = row.get("gene") if isinstance(row, dict) and isinstance(row.get("gene"), dict) else {}
        gene_symbol = gene.get("hugoGeneSymbol")
        if gene_symbol not in (None, ""):
            compact["gene_symbol"] = gene_symbol
        cytoband = gene.get("cytoband")
        if cytoband not in (None, ""):
            compact["gene_cytoband"] = cytoband
        records.append(compact)
    return _result(records, None, str(page + 1) if len(rows) == limit else None)


def _cancerhotspots(p, client):
    gene = _symbol(p, "gene")
    payload = client.json("https://www.cancerhotspots.org/api/hotspots/single/byGene/%s" % quote(gene, safe=""))
    rows = _require_list(payload, "Cancer Hotspots rows")
    keys = ("hugoSymbol", "residue", "aminoAcidPosition", "tumorCount", "transcriptId", "variantAminoAcid")
    return _result([_brief(row, keys) for row in rows], len(rows))


def _dbsnp(p, client):
    rsid = _rsid(p)
    payload = client.json("https://api.ncbi.nlm.nih.gov/variation/v0/refsnp/%s" % quote(rsid[2:], safe=""))
    payload = _require_dict(payload, "RefSNP record")
    snapshot = _require_dict(payload.get("primary_snapshot_data"), "RefSNP primary_snapshot_data")
    raw_placements = snapshot.get("placements_with_allele", [])
    raw_placements = raw_placements if isinstance(raw_placements, list) else []
    projected_placements = []
    for placement in raw_placements:
        if not isinstance(placement, dict):
            continue
        annotation = placement.get("placement_annot")
        annotation = annotation if isinstance(annotation, dict) else {}
        assembly_traits = annotation.get("seq_id_traits_by_assembly")
        assembly_traits = assembly_traits if isinstance(assembly_traits, list) else []
        assemblies = [
            _brief(item, ("assembly_name", "assembly_accession", "is_top_level", "is_alt", "is_patch", "is_chromosome"))
            for item in assembly_traits if isinstance(item, dict)
        ]
        unique_assemblies = []
        for assembly in assemblies:
            if assembly and assembly not in unique_assemblies:
                unique_assemblies.append(assembly)
        alleles = []
        for allele in placement.get("alleles", []) if isinstance(placement.get("alleles"), list) else []:
            spdi = ((allele.get("allele") or {}).get("spdi") or {}) if isinstance(allele, dict) else {}
            if isinstance(spdi, dict):
                projected = _brief(spdi, ("seq_id", "deleted_sequence", "inserted_sequence"))
                position = spdi.get("position")
                projected["spdi_position_0_based"] = position
                deleted = spdi.get("deleted_sequence")
                inserted = spdi.get("inserted_sequence")
                if (
                    isinstance(position, int) and not isinstance(position, bool)
                    and isinstance(deleted, str) and isinstance(inserted, str)
                    and len(deleted) == 1 and len(inserted) == 1
                ):
                    projected["equivalent_simple_variant_position_1_based"] = position + 1
                    projected["allele_change_type"] = (
                        "single-base substitution" if deleted != inserted else "single-base identity allele"
                    )
                alleles.append(projected)
        projected_placement = {
            "is_primary_top_level_placement": placement.get("is_ptlp"),
            "is_aln_opposite_orientation": annotation.get("is_aln_opposite_orientation"),
            "sequence_type": annotation.get("seq_type"),
            "molecule_type": annotation.get("mol_type"),
            "assemblies": unique_assemblies[:100],
            "alleles": alleles[:100],
        }
        if len(unique_assemblies) > 100:
            projected_placement.update(assemblies_total=len(unique_assemblies), assemblies_truncated=True)
        if len(alleles) > 100:
            projected_placement.update(alleles_total=len(alleles), alleles_truncated=True)
        projected_placements.append(projected_placement)
    placements = projected_placements[:100]
    record = _brief(payload, ("create_date", "last_update_date"))
    record["rsid"] = rsid
    record["source_url"] = "https://www.ncbi.nlm.nih.gov/snp/%s" % quote(rsid, safe="")
    record["coordinate_conventions"] = {
        "spdi_position": "0-based interbase",
        "simple_snv_equivalent_position": "1-based position equals SPDI position plus 1",
        "assembly_rule": "Use the assembly_name and assembly_accession attached to the same placement; never infer assembly from accession suffix alone.",
    }
    record["placements"] = placements
    placements_truncated = len(placements) < len(projected_placements)
    if placements_truncated:
        record.update(placements_total=len(projected_placements), placements_truncated=True)
    nested_truncated = placements_truncated or any(
        row.get("assemblies_truncated") or row.get("alleles_truncated") for row in placements
    )
    unbound = sum(not row.get("assemblies") for row in placements)
    warnings = []
    if unbound:
        warnings.append("Placements without an explicit assembly binding cannot establish a GRCh37/GRCh38 coordinate.")
    if nested_truncated:
        warnings.append("RefSNP placements or nested allele details exceeded the safety limit; omitted values are unknown.")
    return _result([record], 1, warnings=warnings, truncated=nested_truncated)


GNOMAD_CONSTRAINT = """query GeneConstraint($symbol: String!) { gene(gene_symbol: $symbol, reference_genome: GRCh38) { canonical_transcript_id gnomad_constraint { pLI oe_lof_upper mis_z syn_z } } }"""
GNOMAD_POPULATION = """query VariantPopulation($variantId: String!) { variant(variantId: $variantId, dataset: gnomad_r4) { variant_id exome { ac an homozygote_count hemizygote_count filters faf95 { popmax popmax_population } populations { id ac an homozygote_count hemizygote_count } } genome { ac an homozygote_count hemizygote_count filters faf95 { popmax popmax_population } populations { id ac an homozygote_count hemizygote_count } } } }"""


def _gnomad_observation_status(callset):
    """Distinguish zero observed alleles from a missing frequency denominator."""
    if not isinstance(callset, dict):
        return "callset_not_returned"
    denominator = callset.get("an")
    if not isinstance(denominator, int) or isinstance(denominator, bool) or denominator <= 0:
        return "frequency_denominator_not_established"
    allele_count = callset.get("ac")
    if isinstance(allele_count, int) and not isinstance(allele_count, bool):
        if allele_count == 0:
            return "zero_alternate_alleles_observed_with_denominator"
        if allele_count > 0:
            return "alternate_alleles_observed"
    return "allele_count_not_established_with_denominator"


def _gnomad_constraint(p, client):
    symbol = _symbol(p).upper()
    data = _graphql(client, "https://gnomad.broadinstitute.org/api", GNOMAD_CONSTRAINT, {"symbol": symbol})
    gene = data.get("gene")
    if not isinstance(gene, dict):
        return _result([], 0)
    record = {"symbol": symbol, "canonical_transcript_id": gene.get("canonical_transcript_id"), "gnomad_constraint": gene.get("gnomad_constraint"), "dataset": "v4", "reference_genome": "GRCh38", "source_url": "https://gnomad.broadinstitute.org/gene/%s?dataset=gnomad_r4" % quote(symbol, safe="")}
    return _result([record], 1)


def _gnomad_population(p, client):
    variant = _query(p, "variant_id", 256)
    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", variant):
        raise ValueError("variant_id contains unsupported characters")
    data = _graphql(client, "https://gnomad.broadinstitute.org/api", GNOMAD_POPULATION, {"variantId": variant})
    row = data.get("variant")
    source_url = "https://gnomad.broadinstitute.org/variant/%s?dataset=gnomad_r4" % quote(variant, safe="")
    records = []
    if isinstance(row, dict):
        record = dict(row)
        record["exome_observation_status"] = _gnomad_observation_status(row.get("exome"))
        record["genome_observation_status"] = _gnomad_observation_status(row.get("genome"))
        match = re.fullmatch(r"([A-Za-z0-9_.]+)-([1-9][0-9]*)-([A-Za-z]+)-([A-Za-z]+)", variant)
        if match:
            record["variant_coordinate"] = {
                "chromosome": match.group(1),
                "position_1_based": int(match.group(2)),
                "reference_allele": match.group(3),
                "alternate_allele": match.group(4),
                "coordinate_system": "1-based genomic position",
            }
        record.update(dataset="gnomAD v4", reference_genome="GRCh38", source_url=source_url)
        records.append(record)
    result = _result(records, 1 if records else 0)
    result["source_links"] = [{
        "title": "gnomAD v4 variant %s" % variant if records else "gnomAD variant query entry",
        "url": source_url,
        "scope": "record" if records else "query_entry",
        "record_id": variant if records else None,
    }]
    return result


def _gtex_gene(p, client):
    ensembl = _ensembl(p)
    payload = client.json("https://gtexportal.org/api/v2/reference/geneSearch", params={"geneId": ensembl, "gencodeVersion": "v26"})
    rows = _dict_rows(payload, "data")
    records = []
    for row in rows:
        compact = _brief(row, ("gencodeId", "geneSymbol", "geneType", "chromosome", "start", "end", "strand", "tss"))
        upper = row.get("geneSymbolUpper") if isinstance(row, dict) else None
        symbol = compact.get("geneSymbol")
        if upper not in (None, "") and str(upper) != str(symbol):
            compact["geneSymbolUpper"] = upper
        records.append(compact)
    return _result(records, len(rows))


def _gtex_expression(p, client):
    gencode = _ensembl(p, "gencode_id", versioned=True)
    if "." not in gencode:
        raise ValueError("gencode_id must include its version, for example ENSG00000157764.12")
    limit = _limit(p, 15, 100)
    payload = client.json("https://gtexportal.org/api/v2/expression/medianGeneExpression", params={"gencodeId": gencode, "datasetId": "gtex_v8"})
    rows = _dict_rows(payload, "data")
    rows.sort(key=lambda row: -(row.get("median") if isinstance(row, dict) and isinstance(row.get("median"), (int, float)) else -1))
    records = [_brief(row, ("gencodeId", "tissueSiteDetailId", "median", "unit")) for row in rows[:limit]]
    truncated = len(rows) > limit
    return _result(records, len(rows),
                   warnings=["GTEx tissue rows were truncated locally and cannot be resumed."] if truncated else [],
                   truncated=truncated)


def _gwas_rows(payload):
    payload = _require_dict(payload, "GWAS envelope")
    embedded = _require_dict(payload.get("_embedded"), "GWAS _embedded")
    for key in ("associations", "associationByStudy"):
        if isinstance(embedded.get(key), list):
            return embedded[key]
    raise ValueError("GWAS response has no supported association array")


def _gwas_project(row):
    if not isinstance(row, dict):
        return row, False
    record = _brief(row, (
        "association_id", "accession_id", "pubmed_id", "first_author",
        "p_value", "beta", "ci_lower", "ci_upper", "risk_frequency",
    ))
    summarized = False

    def add_list(name, value, maximum=10, project=None):
        nonlocal summarized
        values = value if isinstance(value, list) else []
        projected = []
        for item in values:
            candidate = project(item) if project else item
            if candidate not in (None, "", [], {}):
                projected.append(candidate)
        output, total = _unique_projected(projected, maximum)
        if output:
            record[name] = output
        if total > len(output):
            record[name + "_total"] = total
            record[name + "_truncated"] = True
            summarized = True

    add_list("reported_traits", row.get("reported_trait"), 100)
    add_list("efo_traits", row.get("efo_traits"), 100,
             lambda item: _brief(item, ("efo_id", "efo_trait")) if isinstance(item, dict) else None)
    add_list("mapped_genes", row.get("mapped_genes"), 100)
    add_list("locations", row.get("locations"), 100)
    add_list("variants", row.get("snp_allele"), 100,
             lambda item: _brief(item, ("rs_id", "effect_allele")) if isinstance(item, dict) else None)

    links = []
    raw_links = row.get("_links") if isinstance(row.get("_links"), dict) else {}
    self_link = raw_links.get("self") if isinstance(raw_links.get("self"), dict) else {}
    url = self_link.get("href")
    association_id = record.get("association_id")
    if isinstance(url, str) and url.startswith("https://"):
        links.append({
            "title": "GWAS Catalog association %s" % (association_id or "record"),
            "scope": "record", "record_id": str(association_id) if association_id is not None else None,
            "url": url,
        })
    pmid = record.get("pubmed_id")
    if isinstance(pmid, (str, int)) and str(pmid).isdigit():
        links.append({
            "title": "PubMed %s" % pmid, "scope": "record", "record_id": str(pmid),
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % pmid,
        })
    if links:
        record["record_links"] = links
    return record, summarized


def _gwas_by_rsid(p, client):
    rsid = _rsid(p)
    limit = _limit(p, 10, 200)
    payload = client.json("https://www.ebi.ac.uk/gwas/rest/api/singleNucleotidePolymorphisms/%s/associations" % quote(rsid, safe=""), params={"projection": "associationByStudy", "page": 0, "size": limit})
    projected = [_gwas_project(row) for row in _gwas_rows(payload)]
    rows = [row for row, _ in projected]
    page = payload.get("page", {}) if isinstance(payload, dict) else {}
    total = page.get("totalElements") if isinstance(page, dict) else None
    page_truncated = isinstance(total, int) and total > len(rows)
    nested_truncated = any(flag for _, flag in projected)
    warnings = []
    if page_truncated:
        warnings.append("GWAS rsID associations are limited to the first page by this request plan.")
    if nested_truncated:
        warnings.append("GWAS association sublists were summarized; omitted values are unknown.")
    return _result(rows, total if isinstance(total, int) else None,
                   warnings=warnings, truncated=page_truncated or nested_truncated)


def _gwas_search(p, client):
    has_gene = bool(str(p.get("gene", "")).strip())
    has_trait = bool(str(p.get("trait", "")).strip())
    if has_gene == has_trait:
        raise ValueError("GWAS search requires exactly one of gene or trait")
    limit = _limit(p, 10, 50)
    page_number = _cursor(p, 10000)
    params = {"page": page_number, "size": limit, "sort": "p_value", "direction": "asc"}
    if has_gene:
        params["mapped_gene"] = _symbol(p, "gene").upper()
    else:
        params["efo_trait"] = _query(p, "trait", 256)
    payload = client.json("https://www.ebi.ac.uk/gwas/rest/api/v2/associations", params=params)
    projected = [_gwas_project(row) for row in _gwas_rows(payload)]
    rows = [row for row, _ in projected]
    page = payload.get("page", {}) if isinstance(payload, dict) else {}
    total = page.get("totalElements") if isinstance(page, dict) else None
    total_pages = page.get("totalPages") if isinstance(page, dict) else None
    next_cursor = str(page_number + 1) if isinstance(total_pages, int) and page_number + 1 < total_pages else None
    nested_truncated = any(flag for _, flag in projected)
    page_truncated = next_cursor is not None
    warnings = []
    if nested_truncated:
        warnings.append("GWAS association sublists were summarized; omitted values are unknown.")
    if page_truncated:
        warnings.append("Additional GWAS association pages are available through next_cursor.")
    return _result(rows, total if isinstance(total, int) else None, next_cursor,
                   warnings=warnings, truncated=page_truncated or nested_truncated)


def _xml_name(element):
    return element.tag.rsplit("}", 1)[-1]


def _xml_text(element):
    value = " ".join("".join(element.itertext()).split())
    return value or None


def _hpa_gene(p, client):
    ensembl = _ensembl(p)
    body = client.text("https://www.proteinatlas.org/%s.xml" % quote(ensembl, safe=""), max_bytes=8 * 1024 * 1024)
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError as exc:
        raise ValueError("Human Protein Atlas returned invalid XML") from exc
    entry = root if _xml_name(root) == "entry" else next((e for e in root if _xml_name(e) == "entry"), None)
    if entry is None:
        raise ValueError("Human Protein Atlas XML has no entry")
    tissues = []
    main = []
    additional = []
    reliability = None
    protein_summary = None
    rna_summary = None
    for section in list(entry):
        name = _xml_name(section)
        if name == "tissueExpression" and section.attrib.get("source") == "HPA" and section.attrib.get("technology") == "IHC":
            for child in list(section):
                cname = _xml_name(child)
                if cname == "summary" and child.attrib.get("type") == "tissue":
                    protein_summary = _xml_text(child)
                elif cname == "verification" and child.attrib.get("type") == "reliability":
                    reliability = _xml_text(child)
                elif cname == "data":
                    tissue = next((_xml_text(x) for x in list(child) if _xml_name(x) == "tissue"), None)
                    level = next((_xml_text(x) for x in list(child) if _xml_name(x) == "level" and x.attrib.get("type") == "expression"), None)
                    if tissue and level:
                        tissues.append({"tissue": tissue, "level": level})
        elif name == "cellExpression" and section.attrib.get("source") == "HPA":
            for location in section.iter():
                lname = _xml_name(location)
                value = _xml_text(location)
                if lname == "location" and value:
                    target = main if location.attrib.get("status") == "main" else additional
                    if value not in target:
                        target.append(value)
        elif name == "rnaExpression" and section.attrib.get("source") == "HPA":
            for child in list(section):
                if _xml_name(child) == "summary":
                    rna_summary = _xml_text(child)
                    break
    unique_tissues = []
    seen_tissues = set()
    for item in tissues:
        key = (item["level"].casefold(), item["tissue"].casefold())
        if key not in seen_tissues:
            seen_tissues.add(key)
            unique_tissues.append(item)
    retained_tissues = unique_tissues[:100]
    tissue_groups = {}
    for item in retained_tissues:
        tissue_groups.setdefault(item["level"], []).append(item["tissue"])
    tissue_returned = len(retained_tissues)
    tissue_truncated = tissue_returned < len(unique_tissues)

    main_retained = main[:100]
    additional_retained = additional[:100]
    main_truncated = len(main_retained) < len(main)
    additional_truncated = len(additional_retained) < len(additional)
    truncated = tissue_truncated or main_truncated or additional_truncated
    record = {
        "ensembl_id": ensembl,
        "tissues_by_expression_level": tissue_groups,
        "subcellular_main_locations": main_retained,
        "subcellular_additional_locations": additional_retained,
        "reliability": reliability,
        "protein_summary": protein_summary,
        "rna_summary": rna_summary,
        "record_links": [{
            "title": "Human Protein Atlas %s" % ensembl,
            "scope": "record", "record_id": ensembl,
            "url": "https://www.proteinatlas.org/%s" % quote(ensembl, safe=""),
        }],
    }
    record = {key:value for key, value in record.items() if value not in (None, [], {}, "")}
    if tissue_truncated:
        record.update(tissues_total=len(unique_tissues),
                      tissues_truncated=True)
    if main_truncated:
        record.update(subcellular_main_locations_total=len(main),
                      subcellular_main_locations_truncated=True)
    if additional_truncated:
        record.update(subcellular_additional_locations_total=len(additional),
                      subcellular_additional_locations_truncated=True)
    warnings = (["Human Protein Atlas tissue or subcellular-location values exceeded safety limits; omitted values are unknown."]
                if truncated else [])
    return _result([record], 1, warnings=warnings, truncated=truncated)


def _hgvs(p):
    value = _query(p, "description", 512)
    if any(ch.isspace() for ch in value):
        raise ValueError("HGVS description must not contain whitespace")
    return value


def _mutalyzer(p, client):
    description = _hgvs(p)
    payload = client.json("https://mutalyzer.nl/api/normalize/%s" % quote(description, safe=""))
    payload = _require_dict(payload, "Mutalyzer normalization")
    record = _brief(payload, ("input_description", "normalized_description", "corrected_description", "protein", "equivalent_descriptions", "errors", "message"))
    warnings = []
    for item in payload.get("infos", []) if isinstance(payload.get("infos"), list) else []:
        if isinstance(item, dict) and (item.get("details") or item.get("code")):
            warnings.append(str(item.get("details") or item.get("code")))
        elif str(item).strip():
            warnings.append(str(item))
    raw_warnings = payload.get("warnings", [])
    if raw_warnings is not None and not isinstance(raw_warnings, list):
        raise ValueError("Mutalyzer warnings collection is not an array")
    for item in raw_warnings or []:
        if isinstance(item, dict):
            text = item.get("details") or item.get("message") or item.get("code")
        else:
            text = item
        if text is not None and str(text).strip():
            warnings.append(str(text))
    return _result([record], 1, warnings=list(dict.fromkeys(warnings)))


def _variantvalidator(p, client):
    description = _hgvs(p)
    payload = client.json("https://rest.variantvalidator.org/VariantValidator/variantvalidator/GRCh38/%s/all" % quote(description, safe=""), params={"content-type": "application/json"})
    payload = _require_dict(payload, "VariantValidator normalization")
    records = []
    warnings = []
    for key, value in payload.items():
        if key in ("flag", "metadata"):
            continue
        if not isinstance(value, dict):
            raise ValueError("VariantValidator result member has an invalid type")
        records.append(dict({"result_key": key}, **_brief(value, ("submitted_variant", "hgvs_transcript_variant", "hgvs_predicted_protein_consequence", "primary_assembly_loci"))))
        validation_warnings = value.get("validation_warnings", [])
        if not isinstance(validation_warnings, list):
            raise ValueError("VariantValidator validation_warnings is not an array")
        warnings.extend(str(x) for x in validation_warnings if str(x).strip())
    return _result(records, len(records), warnings=list(dict.fromkeys(warnings)))


def _clingen_gene(p, client):
    symbol = _symbol(p).upper()
    payload = client.json("https://search.clinicalgenome.org/api/genes/look/%s" % quote(symbol, safe=""))
    if not isinstance(payload, (dict, list)):
        raise ValueError("ClinGen lookup returned an invalid shape")
    rows = payload if isinstance(payload, list) else [payload]
    grouped = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        hgnc = row.get("hgnc")
        url = row.get("url")
        key = str(hgnc or url or row.get("label") or "").strip()
        if not key:
            continue
        record = grouped.setdefault(key, {"matches": []})
        if hgnc not in (None, ""):
            record["hgnc"] = hgnc
        if isinstance(row.get("curated"), bool):
            record["curated"] = bool(record.get("curated")) or row["curated"]
        match = _brief(row, ("label", "alias"))
        if match and match not in record["matches"]:
            record["matches"].append(match)
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            record["record_links"] = [{
                "title": "ClinGen gene %s" % (hgnc or row.get("label") or "record"),
                "scope": "record", "record_id": str(hgnc) if hgnc else None,
                "url": url,
            }]
    return _result(list(grouped.values()), len(grouped))


def _cspec_manifest(p, client):
    gene = _symbol(p, "gene").upper()
    payload = client.json("https://cspec.clinicalgenome.org/cspec/Gene/id/%s/SequenceVariantInterpretation/version" % quote(gene, safe=""), params={"detail": "low"}, max_bytes=256 * 1024)
    envelope = _require_dict(payload, "ClinGen CSpec envelope")
    status = _require_dict(envelope.get("status"), "ClinGen CSpec status")
    if status.get("code") != 200 or "metadata" not in envelope or "data" not in envelope:
        raise ValueError("ClinGen CSpec returned an invalid envelope")
    data = envelope["data"]
    if not isinstance(data, list):
        raise ValueError("ClinGen CSpec data is not an array")
    records = []
    for row in data:
        if not isinstance(row, dict):
            continue
        url = row.get("@id")
        compact = {key:value for key, value in row.items() if key != "@id"}
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            match = re.search(r"/id/([^/]+)/version/([^/?#]+)", url)
            if match:
                compact.setdefault("cspec_id", match.group(1))
                compact.setdefault("version", match.group(2))
            compact["record_links"] = [{
                "title": "ClinGen CSpec %s%s" % (
                    compact.get("cspec_id") or gene,
                    " version " + str(compact["version"]) if compact.get("version") else "",
                ),
                "scope": "record",
                "record_id": str(compact.get("cspec_id")) if compact.get("cspec_id") else None,
                "url": url,
            }]
        records.append(compact)
    return _result(records, len(records))


def _car_project(row, fallback_caid=None):
    """Keep CAR scientific content while de-duplicating its public identity URLs."""
    if not isinstance(row, dict):
        return row
    compact = _strip_service_metadata(row)
    primary_url = compact.pop("@id", None)
    caid = fallback_caid
    if isinstance(primary_url, str):
        match = re.search(r"/allele/(CA[0-9]+)(?:[/?#]|$)", primary_url)
        if match:
            caid = match.group(1)
    if caid:
        compact["caid"] = caid

    links = []
    if isinstance(primary_url, str) and primary_url.startswith(("http://", "https://")):
        links.append({
            "title": "ClinGen Allele Registry %s" % (caid or "record"),
            "scope": "record", "record_id": caid, "url": primary_url,
        })

    external = compact.get("externalRecords")
    if isinstance(external, dict):
        cleaned_external = {}
        for namespace, values in external.items():
            rows = values if isinstance(values, list) else [values]
            cleaned_rows = []
            for value in rows:
                if not isinstance(value, dict):
                    if value not in (None, "", [], {}):
                        cleaned_rows.append(value)
                    continue
                item = dict(value)
                url = item.pop("@id", None)
                if isinstance(url, str) and url.startswith(("http://", "https://")):
                    record_id = item.get("id") or item.get("variationId") or item.get("alleleId") or item.get("rs")
                    links.append({
                        "title": "%s %s" % (namespace, record_id or "record"),
                        "scope": "record", "record_id": str(record_id) if record_id is not None else None,
                        "url": url,
                    })
                if item:
                    cleaned_rows.append(item)
            if cleaned_rows:
                cleaned_external[namespace] = cleaned_rows
        if cleaned_external:
            compact["externalRecords"] = cleaned_external
        else:
            compact.pop("externalRecords", None)

    for field in ("communityStandardTitle", "genomicAlleles", "transcriptAlleles"):
        values = compact.get(field)
        if not isinstance(values, list):
            continue
        selected, total = _unique_projected(values, 100)
        if selected:
            compact[field] = selected
        else:
            compact.pop(field, None)
        if total > len(selected):
            compact[field + "_total"] = total
            compact[field + "_truncated"] = True

    # CAR repeats invariant gene identity on every transcript allele.  Promote
    # it once only when every populated transcript agrees; otherwise retain the
    # per-transcript values so no multi-gene meaning is lost.
    transcripts = compact.get("transcriptAlleles")
    if isinstance(transcripts, list) and transcripts:
        for field, promoted in (("geneSymbol", "gene_symbol"), ("geneNCBI_id", "ncbi_gene_id")):
            values = {str(item.get(field)) for item in transcripts
                      if isinstance(item, dict) and item.get(field) not in (None, "")}
            if len(values) == 1:
                compact[promoted] = next(iter(values))
                for item in transcripts:
                    if isinstance(item, dict):
                        item.pop(field, None)
        gene_urls = {item.get("gene") for item in transcripts
                     if isinstance(item, dict) and isinstance(item.get("gene"), str)}
        if len(gene_urls) == 1:
            for item in transcripts:
                if isinstance(item, dict):
                    item.pop("gene", None)
    if links:
        compact["record_links"] = _unique_projected(links, 100)[0]
    return compact


def _car_normalize(p, client):
    hgvs = _query(p, "hgvs", 512)
    if any(ch.isspace() for ch in hgvs):
        raise ValueError("hgvs must not contain whitespace")
    payload = client.json("https://reg.genome.network/allele", params={"hgvs": hgvs, "fields": CAR_FIELDS}, headers={"Accept": "application/json"}, max_bytes=256 * 1024)
    if not isinstance(payload, (dict, list)):
        raise ValueError("ClinGen Allele Registry returned an invalid shape")
    rows = payload if isinstance(payload, list) else [payload]
    rows = [_car_project(row) for row in rows]
    return _result(rows, len(rows))


def _car_get(p, client):
    caid = _caid(p)
    payload = client.json("https://reg.genome.network/allele/%s" % quote(caid, safe=""), params={"fields": CAR_FIELDS}, headers={"Accept": "application/json"}, max_bytes=256 * 1024)
    if not isinstance(payload, (dict, list)):
        raise ValueError("ClinGen Allele Registry returned an invalid shape")
    rows = payload if isinstance(payload, list) else [payload]
    rows = [_car_project(row, caid) for row in rows]
    return _result(rows, len(rows))


def _erepo_caid(p, client):
    caid = _caid(p)
    payload = client.json("https://erepo.clinicalgenome.org/evrepo/api/summary/classifications", params={"columns": "caId", "values": caid, "matchTypes": "exact", "pgSize": 25, "pg": 1}, max_bytes=1024 * 1024)
    rows = _dict_rows(payload, "data")
    metadata = payload.get("metadata", {}) if isinstance(payload, dict) else {}
    total = metadata.get("total") if isinstance(metadata, dict) else None
    records = [_erepo_gene_row(row) for row in rows]
    truncated = (isinstance(total, int) and total > len(rows)) or (not isinstance(total, int) and len(rows) == 25)
    return _result(records, total if isinstance(total, int) else len(rows),
                   warnings=["ClinGen ERepo CAID summaries are capped at 25 and not resumable."] if truncated else [],
                   truncated=truncated)


def _erepo_gene_row(row):
    if not isinstance(row, dict):
        return row
    compact = _brief(row, ("caid", "variationId", "publishedDate", "gene", "condition"))
    source_url = row.get("@id")
    record_links = []
    if isinstance(source_url, str) and source_url.startswith(("http://", "https://")):
        record_links.append({
            "title": "ClinGen ERepo interpretation %s" % (compact.get("caid") or compact.get("variationId") or "record"),
            "scope": "record",
            "record_id": str(compact.get("caid") or compact.get("variationId") or "") or None,
            "url": source_url,
        })
    hgvs = row.get("hgvs") if isinstance(row.get("hgvs"), list) else []
    selected_hgvs, hgvs_total = _unique_projected(
        [item for item in hgvs if isinstance(item, str) and item.strip()], 100
    )
    if selected_hgvs:
        compact["hgvs"] = selected_hgvs
    if hgvs_total > len(selected_hgvs):
        compact.update(hgvs_total=hgvs_total, hgvs_truncated=True)
    guidelines = row.get("guidelines") if isinstance(row.get("guidelines"), list) else []
    projected_guidelines = []
    for guideline in guidelines:
        if not isinstance(guideline, dict):
            continue
        projected = _brief(guideline, ("label",))
        guideline_url = guideline.get("@id")
        if isinstance(guideline_url, str) and guideline_url.startswith(("http://", "https://")):
            record_links.append({
                "title": str(guideline.get("label") or "ClinGen ERepo guideline"),
                "scope": "record", "record_id": None, "url": guideline_url,
            })
        outcome = guideline.get("outcome")
        if isinstance(outcome, dict):
            projected["outcome"] = _brief(outcome, ("@id", "label"))
        if projected:
            projected_guidelines.append(projected)
    selected_guidelines, guidelines_total = _unique_projected(projected_guidelines, 100)
    if selected_guidelines:
        compact["guidelines"] = selected_guidelines
    if guidelines_total > len(selected_guidelines):
        compact.update(guidelines_total=guidelines_total, guidelines_truncated=True)
    evidence_links = row.get("evidenceLinks") if isinstance(row.get("evidenceLinks"), list) else []
    evidence_references = []
    for value in evidence_links:
        label = None
        url = None
        if isinstance(value, str):
            url = value
        elif isinstance(value, dict):
            label = value.get("label")
            url = value.get("@id") or value.get("url")
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            record_links.append({
                "title": str(label or "ClinGen ERepo evidence"),
                "scope": "record", "record_id": None, "url": url,
            })
            if label not in (None, ""):
                evidence_references.append({"label": label})
    selected_evidence, evidence_total = _unique_projected(evidence_references, 100)
    if selected_evidence:
        compact["evidence_references"] = selected_evidence
    if evidence_total > len(selected_evidence):
        compact.update(evidence_references_total=evidence_total,
                       evidence_references_truncated=True)
    if record_links:
        compact["record_links"] = _unique_projected(record_links, 300)[0]
    return compact


def _erepo_gene(p, client):
    gene = _symbol(p, "gene").upper()
    limit = _limit(p, 10, 20)
    offset = _cursor(p, 10000)
    payload = client.json("https://erepo.clinicalgenome.org/evrepo/api/classifications", params={"gene": gene, "matchLimit": limit + 1, "matchSkip": offset}, max_bytes=2 * 1024 * 1024)
    rows = _dict_rows(payload, "variantInterpretations")
    more = len(rows) > limit
    records = [_erepo_gene_row(row) for row in rows[:limit]]
    summarized = any(
        isinstance(row, dict) and (row.get("hgvs_truncated") or row.get("guidelines_truncated")
                                  or row.get("evidence_references_truncated"))
        for row in records
    )
    warnings = []
    if summarized:
        warnings.append("ClinGen ERepo gene-search records contain bounded HGVS, guideline and evidence-link summaries; use by_caid for focused detail.")
    if more:
        warnings.append("More ClinGen ERepo gene-search records are available; continue with next_cursor.")
    return _result(records, None, str(offset + limit) if more else None,
                   warnings=warnings, truncated=more or summarized)


def _ldh_medium(p, client):
    caid = _caid(p)
    payload = client.json("https://ldh.genome.network/ldh/Variant/id/%s/ld" % quote(caid, safe=""), params={"detail": "med"}, max_bytes=256 * 1024)
    if not isinstance(payload, (dict, list)):
        raise ValueError("ClinGen LDH returned an invalid shape")
    envelopes = [payload] if isinstance(payload, dict) else payload
    records = []
    summarized = False
    for envelope in envelopes:
        if not isinstance(envelope, dict):
            continue
        data = envelope.get("data")
        if not isinstance(data, dict):
            raise ValueError("ClinGen LDH response omitted the data graph")
        sections = {}
        section_counts = {}
        for section_name, raw_items in data.items():
            items = raw_items if isinstance(raw_items, list) else []
            all_projected = []
            seen = set()
            for item in items:
                if not isinstance(item, dict):
                    continue
                identifier = item.get("entId")
                if isinstance(identifier, bool) or not isinstance(identifier, (str, int, float)):
                    identifier = None
                elif not isinstance(identifier, str):
                    identifier = str(identifier)
                url = item.get("entIri")
                if section_name == "VariantsInLiterature" and isinstance(identifier, str):
                    if re.fullmatch(r"PMC[0-9]+", identifier, re.IGNORECASE):
                        identifier = identifier.upper()
                        url = "https://pmc.ncbi.nlm.nih.gov/articles/%s/" % quote(identifier, safe="")
                    elif re.fullmatch(r"[0-9]+", identifier):
                        url = "https://pubmed.ncbi.nlm.nih.gov/%s/" % quote(identifier, safe="")
                compact = {"id": identifier}
                if isinstance(url, str) and url.startswith(("http://", "https://")):
                    compact["url"] = url
                compact = {key:value for key, value in compact.items() if value not in (None, "")}
                marker = (compact.get("id"), compact.get("url"))
                if not any(marker) or marker in seen:
                    continue
                seen.add(marker)
                created = item.get("created")
                if isinstance(created, str):
                    compact["created"] = created
                all_projected.append(compact)
            projected = all_projected[:100]
            if projected:
                sections[section_name] = projected
            section_truncated = len(all_projected) > len(projected)
            if section_truncated:
                section_counts[section_name] = {
                    "total": len(all_projected), "truncated": True,
                }
            summarized = summarized or section_truncated
        record = {
            "caid": caid,
            "linked_evidence": sections,
            "source_record_url": "https://ldh.genome.network/ldh/Variant/id/%s/ld" % quote(caid, safe=""),
        }
        if section_counts:
            record["linked_evidence_counts"] = section_counts
        records.append(record)
    warnings = (["ClinGen LDH linked evidence was summarized by section; omitted links are unknown."]
                if summarized else [])
    return _result(records, len(records), warnings=warnings, truncated=summarized)


def _child(element, name):
    return next((node for node in list(element) if _xml_name(node) == name), None)


def _descendants(element, name):
    return [node for node in element.iter() if _xml_name(node) == name]


def _uint_attr(element, name):
    if element is None or name not in element.attrib:
        return None
    value = element.attrib[name]
    return int(value) if value.isdigit() else None


def _clinvar_conditions(node):
    values = []
    for condition in _descendants(node, "ClassifiedCondition"):
        text = _xml_text(condition)
        if text and text not in values:
            values.append(text)
        db, identifier = condition.attrib.get("DB"), condition.attrib.get("ID")
        if db and identifier and "%s:%s" % (db, identifier) not in values:
            values.append("%s:%s" % (db, identifier))
    for trait in _descendants(node, "Trait"):
        preferred = next((x for x in trait.iter() if _xml_name(x) == "ElementValue" and x.attrib.get("Type") == "Preferred"), None)
        text = _xml_text(preferred) if preferred is not None else None
        if text and text not in values:
            values.append(text)
        for xref in _descendants(trait, "XRef"):
            db, identifier = xref.attrib.get("DB"), xref.attrib.get("ID")
            value = "%s:%s" % (db, identifier) if db and identifier else None
            if value and value not in values:
                values.append(value)
    return values


def _clinvar_classification_domain(name):
    aliases = {
        "GermlineClassification": "germline",
        "SomaticClinicalImpact": "somatic clinical impact",
        "SomaticClinicalImpactClassification": "somatic clinical impact",
        "Oncogenicity": "oncogenicity",
        "OncogenicityClassification": "oncogenicity",
    }
    if name in aliases:
        return aliases[name]
    suffix = "Classification"
    return (name[:-len(suffix)] if name.endswith(suffix) else name).lower()


CLINVAR_REVIEW_STATUS_SCALE_URL = "https://www.ncbi.nlm.nih.gov/clinvar/docs/review_status/"


def _clinvar_review_stars(review_status):
    """Map ClinVar's documented textual review status to zero through four stars."""
    if not isinstance(review_status, str):
        return None
    normalized = re.sub(r"\s+", " ", review_status.strip().lower())
    return {
        "practice guideline": 4,
        "reviewed by expert panel": 3,
        "criteria provided, multiple submitters, no conflicts": 2,
        "criteria provided, multiple submitters": 2,
        "criteria provided, conflicting classifications": 1,
        "criteria provided, single submitter": 1,
        "no assertion criteria provided": 0,
        "no assertion provided": 0,
        "no classification provided": 0,
        "no classification for the individual variant": 0,
    }.get(normalized)


def _clinvar_result(records, total, warnings=None):
    result = _result(records, total, warnings=warnings)
    result["review_status_scale_url"] = CLINVAR_REVIEW_STATUS_SCALE_URL
    return result


def _clinvar_compact_identity(gene_list, location, hgvs_rows, allele_id):
    """Keep identifiers needed to match the variant without returning the XML graph."""
    genes = []
    if gene_list is not None:
        for node in list(gene_list):
            if _xml_name(node) != "Gene":
                continue
            gene = _brief(dict(node.attrib), (
                "Symbol", "FullName", "GeneID", "HGNC_ID", "RelationshipType",
            ))
            current_locations = [
                item for item in _descendants(node, "SequenceLocation")
                if item.attrib.get("AssemblyStatus") == "current"
                and item.attrib.get("Strand") in ("+", "-")
            ]
            if current_locations:
                gene["gene_strand"] = current_locations[0].attrib.get("Strand")
                assembly = current_locations[0].attrib.get("Assembly")
                if assembly:
                    gene["gene_strand_assembly"] = assembly
            genes.append(gene)
    sequence_locations = []
    if location is not None:
        for node in list(location):
            if _xml_name(node) != "SequenceLocation":
                continue
            sequence_locations.append(_brief(dict(node.attrib), (
                "Assembly", "AssemblyAccessionVersion", "AssemblyStatus", "Chr",
                "Accession", "positionVCF", "referenceAlleleVCF", "alternateAlleleVCF",
                "start", "stop", "display_start", "display_stop", "forDisplay",
            )))
    # MANE and top-level genomic expressions remain first, but normal-sized
    # identity sets are returned completely rather than as a small sample.
    genes, genes_total = _unique_projected(genes, 100)
    sequence_locations, sequence_locations_total = _unique_projected(sequence_locations, 100)
    seen = set()
    selected_hgvs = []
    prioritized = sorted(
        hgvs_rows,
        key=lambda row: (
            0 if row.get("MANESelect") == "true" else
            1 if row.get("MANEPlusClinical") == "true" else
            2 if "top-level" in str(row.get("type", "")) else
            3 if row.get("type") == "protein" else 4,
            str(row.get("expression", "")),
        ),
    )
    for row in prioritized:
        expression = row.get("expression")
        if not expression or expression in seen:
            continue
        seen.add(expression)
        if len(selected_hgvs) < 100:
            selected_hgvs.append(row)
    result = {
        "allele_id": allele_id,
        "genes": genes,
        "sequence_locations": sequence_locations,
        "hgvs": selected_hgvs,
    }
    if genes_total > len(genes):
        result.update(genes_total=genes_total, genes_truncated=True)
    if sequence_locations_total > len(sequence_locations):
        result.update(sequence_locations_total=sequence_locations_total,
                      sequence_locations_truncated=True)
    if len(seen) > len(selected_hgvs):
        result.update(hgvs_total=len(seen), hgvs_truncated=True)
    return result


def _clinvar_classification_summary(aggregates):
    summary = {}
    for row in aggregates:
        domain = row.get("classification_domain") or "unknown"
        bucket = summary.setdefault(domain, {
            "aggregate_count": 0,
            "classifications": [],
            "latest_evaluation_date": None,
        })
        bucket["aggregate_count"] += 1
        classification = row.get("classification")
        if classification and classification not in bucket["classifications"]:
            bucket["classifications"].append(classification)
        date = row.get("evaluation_date")
        if isinstance(date, str) and (bucket["latest_evaluation_date"] is None
                                     or date > bucket["latest_evaluation_date"]):
            bucket["latest_evaluation_date"] = date
    return summary


def _clinvar_vcv_classifications(classifications):
    """Parse VCV-level aggregate classifications without mixing in RCV rows."""
    rows = []
    if classifications is None:
        return rows
    for classification in list(classifications):
        description = _child(classification, "Description")
        if description is None:
            continue
        review = _child(classification, "ReviewStatus")
        explanation = _child(classification, "Explanation")
        review_status = _xml_text(review) if review is not None else None
        rows.append({
            "classification_domain": _clinvar_classification_domain(_xml_name(classification)),
            "classification": _xml_text(description),
            "review_status": review_status,
            "review_stars": _clinvar_review_stars(review_status),
            "review_stars_scope": "VCV aggregate classification",
            "evaluation_date": classification.attrib.get("DateLastEvaluated"),
            "number_submissions": _uint_attr(classification, "NumberOfSubmissions"),
            "number_submitters": _uint_attr(classification, "NumberOfSubmitters"),
            "classification_explanation": _xml_text(explanation) if explanation is not None else None,
        })
    return rows


def _clinvar_group_aggregates(aggregates, limit=100):
    """Collapse repeated RCV rows while preserving each distinct clinical meaning."""
    groups = {}
    for row in aggregates:
        conditions = tuple(row.get("conditions") or [])
        key = (
            row.get("classification_domain"), row.get("classification"),
            row.get("review_status"), row.get("review_stars"), conditions,
        )
        bucket = groups.get(key)
        if bucket is None:
            bucket = {
                "classification_domain": row.get("classification_domain"),
                "classification": row.get("classification"),
                "review_status": row.get("review_status"),
                "review_stars": row.get("review_stars"),
                "review_stars_scope": "RCV condition-level aggregate classification",
                "conditions": list(conditions),
                "aggregate_count": 0,
                "accessions": [],
                "accession_count": 0,
                "latest_evaluation_date": None,
                "submission_count_total": 0,
            }
            groups[key] = bucket
        bucket["aggregate_count"] += 1
        accession = row.get("accession")
        if accession:
            bucket["accession_count"] += 1
            if len(bucket["accessions"]) < 100 and accession not in bucket["accessions"]:
                bucket["accessions"].append(accession)
        date = row.get("evaluation_date")
        if isinstance(date, str) and (bucket["latest_evaluation_date"] is None
                                     or date > bucket["latest_evaluation_date"]):
            bucket["latest_evaluation_date"] = date
        count = row.get("submission_count")
        if isinstance(count, int) and not isinstance(count, bool):
            bucket["submission_count_total"] += count
    ordered = sorted(groups.values(), key=lambda item: (
        str(item.get("classification_domain") or ""),
        str(item.get("classification") or ""),
        -1 * (item.get("review_stars") if isinstance(item.get("review_stars"), int) else -1),
        json.dumps(item.get("conditions"), ensure_ascii=False, sort_keys=True),
    ))
    for bucket in ordered:
        if bucket.get("accession_count", 0) > len(bucket.get("accessions", [])):
            bucket["accessions_truncated"] = True
    return ordered[:limit], len(ordered)


def _clinvar_get(p, client):
    variation_id = p.get("variation_id")
    if isinstance(variation_id, bool) or not isinstance(variation_id, int) or not 1 <= variation_id <= 18_446_744_073_709_551_615:
        raise ValueError("variation_id must be a positive integer")
    body = client.text("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", params={"db": "clinvar", "rettype": "vcv", "is_variationid": "true", "id": variation_id}, max_bytes=8 * 1024 * 1024, ttl=0)
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError as exc:
        raise ValueError("ClinVar returned invalid XML") from exc
    if _xml_name(root) != "ClinVarResult-Set":
        raise ValueError("ClinVar XML has an unexpected root")
    archives = _descendants(root, "VariationArchive")
    if not archives:
        return _clinvar_result([], 0)
    if len(archives) != 1:
        raise ValueError("ClinVar returned more than one VariationArchive")
    archive = archives[0]
    returned_id = _uint_attr(archive, "VariationID")
    if returned_id != variation_id:
        raise ValueError("ClinVar VariationID does not match the request")
    record_status_node = _child(archive, "RecordStatus")
    record_status = _xml_text(record_status_node) if record_status_node is not None else None
    if not record_status or record_status.lower() != "current":
        return _clinvar_result([], 0)
    variation_name = archive.attrib.get("VariationName")
    if not variation_name or not variation_name.strip():
        variation_name = None
    warnings = [] if variation_name else ["ClinVar archive VariationName is unavailable; molecular identity must not be inferred from classifications or conditions."]
    # Only the archive's direct classified allele describes this record's
    # molecular identity. Assertion/condition descendants may name other genes.
    classified = _child(archive, "ClassifiedRecord")
    allele = _child(classified, "SimpleAllele") if classified is not None else None
    molecular_identity = None
    if allele is not None:
        allele_variation_id = _uint_attr(allele, "VariationID")
        if allele_variation_id is not None and allele_variation_id != returned_id:
            raise ValueError("ClinVar classified allele VariationID does not match the archive")
        gene_list = _child(allele, "GeneList")
        location = _child(allele, "Location")
        hgvs_list = _child(allele, "HGVSlist")
        hgvs = []
        for item in list(hgvs_list) if hgvs_list is not None else []:
            if _xml_name(item) != "HGVS":
                continue
            for expression_type in ("NucleotideExpression", "ProteinExpression"):
                expression = _child(item, expression_type)
                value = _child(expression, "Expression") if expression is not None else None
                if value is not None and _xml_text(value):
                    compact = {"type": item.attrib.get("Type"), "expression": _xml_text(value)}
                    compact.update(_brief(dict(expression.attrib), (
                        "sequenceAccessionVersion", "change", "MANESelect",
                        "MANEPlusClinical", "Assembly", "singleLetterProteinChange",
                    )))
                    hgvs.append(compact)
        molecular_identity = _clinvar_compact_identity(
            gene_list, location, hgvs, _uint_attr(allele, "AlleleID"),
        )
    vcv_classifications = _clinvar_vcv_classifications(
        _child(classified, "Classifications") if classified is not None else None
    )
    rcv_aggregates = []
    for rcv in _descendants(archive, "RCVAccession"):
        accession = rcv.attrib.get("Accession")
        classifications = _child(rcv, "RCVClassifications")
        if not accession or classifications is None:
            continue
        conditions = _clinvar_conditions(rcv)
        for classification in list(classifications):
            description = _child(classification, "Description")
            if description is None:
                continue
            review = _child(classification, "ReviewStatus")
            review_status = _xml_text(review) if review is not None else None
            compact = {
                "accession": accession,
                "version": _uint_attr(rcv, "Version"),
                "classification_domain": _clinvar_classification_domain(_xml_name(classification)),
                "classification": _xml_text(description),
                "review_status": review_status,
                "review_stars": _clinvar_review_stars(review_status),
                "review_stars_scope": "RCV condition-level aggregate classification",
                "evaluation_date": description.attrib.get("DateLastEvaluated"),
                "submission_count": _uint_attr(description, "SubmissionCount"),
                "conditions": conditions,
            }
            rcv_aggregates.append(compact)
    submissions = []
    for assertion in _descendants(archive, "ClinicalAssertion"):
        status_node = _child(assertion, "RecordStatus")
        status = _xml_text(status_node) if status_node is not None else None
        if not status or status.lower() != "current":
            continue
        accession_node = _child(assertion, "ClinVarAccession")
        classification = _child(assertion, "Classification")
        if accession_node is None or classification is None or not accession_node.attrib.get("Accession"):
            raise ValueError("ClinVar current assertion is missing required fields")
        domain = next((node for node in list(classification)
                       if (_xml_name(node).endswith("Classification")
                           and _xml_name(node) != "Classification")
                       or _xml_name(node) in ("SomaticClinicalImpact", "Oncogenicity")), None)
        review = _child(classification, "ReviewStatus")
        submissions.append({
            "accession": accession_node.attrib.get("Accession"),
            "version": _uint_attr(accession_node, "Version"),
            "submitter": accession_node.attrib.get("SubmitterName"),
            "record_status": status,
            "classification_domain": _clinvar_classification_domain(_xml_name(domain)) if domain is not None else None,
            "classification": _xml_text(domain) if domain is not None else None,
            "review_status": _xml_text(review) if review is not None else None,
            "evaluation_date": classification.attrib.get("DateLastEvaluated"),
            "contributes_to_aggregate_classification": assertion.attrib.get("ContributesToAggregateClassification"),
            "conditions": _clinvar_conditions(assertion),
        })
    rcv_aggregate_rows_total = len(rcv_aggregates)
    rcv_aggregate_groups, rcv_aggregate_groups_total = _clinvar_group_aggregates(rcv_aggregates)
    submissions_total = len(submissions)
    # Keep every normal-sized current SCV row; only a high safety guard may omit
    # detail, and any omission remains explicit.
    submissions.sort(key=lambda row: (
        str(row.get("evaluation_date") or ""), str(row.get("accession") or "")
    ), reverse=True)
    submissions = submissions[:100]
    record = {
        "source": "NCBI ClinVar",
        "variation_id": variation_id,
        "variation_name": variation_name,
        "source_url": "https://www.ncbi.nlm.nih.gov/clinvar/variation/%s/" % returned_id,
        "review_status_scale_url": CLINVAR_REVIEW_STATUS_SCALE_URL,
        "accession": archive.attrib.get("Accession"),
        "version": _uint_attr(archive, "Version"),
        "record_status": record_status,
        "molecular_identity": molecular_identity,
        "number_submissions": _uint_attr(archive, "NumberOfSubmissions"),
        "number_submitters": _uint_attr(archive, "NumberOfSubmitters"),
        "vcv_aggregate_classifications": vcv_classifications,
        "rcv_condition_classification_summary": _clinvar_classification_summary(rcv_aggregates),
        "rcv_condition_aggregate_groups": rcv_aggregate_groups,
        "rcv_condition_aggregate_rows_total": rcv_aggregate_rows_total,
        "submissions": submissions,
    }
    if len(rcv_aggregate_groups) < rcv_aggregate_groups_total:
        record.update(rcv_condition_aggregate_groups_total=rcv_aggregate_groups_total,
                      rcv_condition_aggregate_groups_truncated=True)
    if len(submissions) < submissions_total:
        record.update(submissions_total=submissions_total, submissions_truncated=True)
    if len(submissions) < submissions_total:
        warnings.append(
            "ClinVar current per-submitter SCV detail exceeded the safety guard; omitted submissions are unknown."
        )
    if len(rcv_aggregate_groups) < rcv_aggregate_groups_total:
        warnings.append("ClinVar aggregate classification groups were capped; omitted groups are unknown, not negative evidence.")
    warnings.append(
        "ClinVar VCV aggregate classifications, RCV condition-level aggregates, and SCV submissions have different scopes and must not be promoted across levels."
    )
    result = _clinvar_result([record], 1, warnings=warnings)
    result["truncated"] = bool(
        record.get("rcv_condition_aggregate_groups_truncated", False) or record.get("submissions_truncated", False)
        or (isinstance(molecular_identity, dict)
            and (molecular_identity.get("hgvs_truncated")
                 or molecular_identity.get("sequence_locations_truncated")
                 or molecular_identity.get("genes_truncated")))
        or any(group.get("accessions_truncated") for group in rcv_aggregate_groups)
    )
    return result


HANDLERS = {
    ("mygene-info", "search"): _mygene_search,
    ("mygene-info", "get"): _mygene_get,
    ("mydisease-info", "search"): _mydisease_search,
    ("mydisease-info", "get"): _mydisease_get,
    ("myvariant-info", "search"): _myvariant_search,
    ("myvariant-info", "get"): _myvariant_get,
    ("mychem-info", "search"): _mychem_search,
    ("uniprot", "search"): _uniprot_search,
    ("uniprot", "get"): _uniprot_get,
    ("chembl", "drug_targets"): _chembl_drug_targets,
    ("chembl", "target"): _chembl_target,
    ("reactome", "search"): _reactome_search,
    ("reactome", "get"): _reactome_get,
    ("reactome", "participants"): _reactome_participants,
    ("string", "interactions"): _string_interactions,
    ("enrichr", "enrich"): _enrichr,
    ("gprofiler", "enrich"): _gprofiler,
    ("quickgo", "annotations"): _quickgo_annotations,
    ("quickgo", "terms"): _quickgo_terms,
    ("ols4", "search"): _ols_search,
    ("hpo-jax-api", "search"): _hpo_search,
    ("hpo-jax-api", "get"): _hpo_get,
    ("monarch-initiative", "disease_genes"): _monarch_genes,
    ("monarch-initiative", "disease_phenotypes"): _monarch_phenotypes,
    ("monarch-initiative", "disease_models"): _monarch_models,
    ("monarch-initiative", "phenotype_diseases"): _monarch_phenotype_diseases,
    ("interpro", "domains"): _interpro_domains,
    ("complexportal", "complexes"): _complexportal,
    ("opentargets", "disease_targets"): _opentargets_disease,
    ("opentargets", "drug"): _opentargets_drug,
    ("opentargets", "target_druggability"): _opentargets_druggability,
    ("dgidb", "gene_interactions"): _dgidb,
    ("civic", "context"): _civic,
    ("civic", "variant_lookup"): _civic_variant_lookup,
    ("civic", "variant_context"): _civic_variant_context,
    ("civic", "evidence_by_molecular_profile"): _civic_evidence_by_molecular_profile,
    ("civic", "assertions_by_molecular_profile"): _civic_assertions_by_molecular_profile,
    ("cbioportal", "gene_lookup"): _cbio_gene,
    ("cbioportal", "study"): _cbio_study,
    ("cbioportal", "mutations"): _cbio_mutations,
    ("cancerhotspots", "by_gene"): _cancerhotspots,
    ("dbsnp", "get"): _dbsnp,
    ("gnomad", "gene_constraint"): _gnomad_constraint,
    ("gnomad", "variant_population"): _gnomad_population,
    ("gtex", "gene_search"): _gtex_gene,
    ("gtex", "median_expression"): _gtex_expression,
    ("gwas-catalog", "by_rsid"): _gwas_by_rsid,
    ("gwas-catalog", "search"): _gwas_search,
    ("human-protein-atlas", "gene"): _hpa_gene,
    ("mutalyzer", "normalize"): _mutalyzer,
    ("variantvalidator", "normalize"): _variantvalidator,
    ("clingen", "gene_lookup"): _clingen_gene,
    ("clingen_cspec", "manifest"): _cspec_manifest,
    ("clingen_car", "normalize"): _car_normalize,
    ("clingen_car", "get"): _car_get,
    ("clingen_erepo", "by_caid"): _erepo_caid,
    ("clingen_erepo", "by_gene"): _erepo_gene,
    ("clingen_ldh", "medium"): _ldh_medium,
    ("clinvar", "get"): _clinvar_get,
}


def run(source, op, p, client):
    """Run one declared operation using only the supplied bounded HTTP client."""
    if source not in SOURCES:
        raise ValueError("unknown science source: %s" % source)
    if op not in SOURCES[source]["operations"]:
        raise ValueError("unknown operation %s for %s" % (op, source))
    handler = HANDLERS.get((source, op))
    if handler is None:
        raise ValueError("operation is declared without an implementation")
    result = handler(dict(p or {}), client)
    if not isinstance(result, dict) or not isinstance(result.get("records"), list) or not isinstance(result.get("warnings"), list):
        raise ValueError("science adapter returned an invalid result envelope")
    return result


if set(HANDLERS) != {(source, op) for source, spec in SOURCES.items() for op in spec["operations"]}:
    raise RuntimeError("SOURCES and HANDLERS are out of sync")
