"""
input_handler.py — User input processing module

Automatically detects whether the user is searching for a drug, mechanism of action,
or disease, and generates optimized queries for each API.
"""

from dataclasses import dataclass, field
from enum import Enum


class SearchType(Enum):
    """The three input types accepted by the system."""
    DRUG = "drug"
    MECHANISM = "mechanism"
    DISEASE = "disease"


@dataclass
class SearchQuery:
    """Parsed result: contains ready-to-use queries for each API."""
    original_term: str
    search_type: SearchType
    query_clinicaltrials: dict = field(default_factory=dict)
    query_opentargets: dict = field(default_factory=dict)
    query_pubmed: str = ""


# ──────────────────────────────────────────────
# Patterns for detecting search type
# ──────────────────────────────────────────────

# Typical drug suffixes (INN) — includes Spanish and English
DRUG_SUFFIXES = [
    "mab", "nib", "lib", "tab", "rib",
    "zumab", "ximab", "mumab",
    "tinib", "ciclib", "lisib",
    "tide", "parin", "olol", "pril",
    "stat", "vir", "cin", "lin",
    # Spanish suffixes (castellanized INN)
    "ida", "ina", "ona", "asa",
    "ol", "ilo",
]

# ──────────────────────────────────────────────
# Name normalization: Spanish → English (INN)
# ──────────────────────────────────────────────
# WHO adapts generic names (INN) to each language.
# In Spanish the suffixes are "castellanized". We revert them
# so English-based APIs can find results.
#
# Longest suffix first to avoid false positives.

_SUFFIXES_ES_TO_EN = [
    ("glutida", "glutide"),       # semaglutida → semaglutide
    ("flozina", "flozin"),        # dapagliflozina → dapagliflozin
    ("tidina", "tidine"),         # famotidina → famotidine
    ("zolina", "zoline"),
    ("statina", "statin"),        # atorvastatina → atorvastatin
    ("domida", "domide"),         # lenalidomida → lenalidomide
    ("mida", "mide"),
    ("tida", "tide"),             # liraglutida → liraglutide
    ("ida", "ide"),
    ("ina", "ine"),
    ("ona", "one"),               # prednisolona → prednisolone
    ("asa", "ase"),               # alteplasa → alteplase
    ("ilo", "il"),
]

# Mechanism of action keywords
MECHANISM_KEYWORDS = [
    "inhibitor", "inhibidor", "agonist", "agonista",
    "antagonist", "antagonista", "blocker", "bloqueador",
    "modulator", "modulador", "activator", "activador",
    "antibody", "anticuerpo", "receptor", "kinase",
    "pathway", "signaling", "checkpoint",
    "PD-1", "PD-L1", "CTLA-4", "HER2", "EGFR", "VEGF",
    "BRAF", "MEK", "ALK", "ROS1", "KRAS", "JAK",
]

# Disease keywords
DISEASE_KEYWORDS = [
    "cancer", "cáncer", "carcinoma", "melanoma", "lymphoma", "linfoma",
    "leukemia", "leucemia", "sarcoma", "tumor", "neoplasm",
    "disease", "enfermedad", "syndrome", "síndrome",
    "disorder", "trastorno", "infection", "infección",
    "diabetes", "hypertension", "hipertensión",
    "asthma", "asma", "arthritis", "artritis",
    "fibrosis", "sclerosis", "esclerosis",
    "cell lung", "breast", "colorectal", "prostate", "ovarian",
    "non-small cell", "NSCLC", "SCLC", "CLL", "AML", "ALL",
]


def process_input(term: str) -> SearchQuery:
    """
    Analyzes user input and generates optimized queries.

    Args:
        term: What the user typed (drug, mechanism, or disease).

    Returns:
        SearchQuery with detected type and queries for each API.
    """
    clean_term = term.strip()
    search_type = _detect_type(clean_term)

    if search_type == SearchType.DRUG:
        return _build_drug_queries(clean_term)
    elif search_type == SearchType.MECHANISM:
        return _build_mechanism_queries(clean_term)
    else:
        return _build_disease_queries(clean_term)


def _detect_type(term: str) -> SearchType:
    """
    Heuristic to detect if input is a drug, mechanism, or disease.

    Rules (by priority):
    1. Ends with typical drug suffix → DRUG
    2. Contains mechanism keywords → MECHANISM
    3. Contains disease keywords → DISEASE
    4. Default → DRUG
    """
    term_lower = term.lower()

    for suffix in DRUG_SUFFIXES:
        if term_lower.endswith(suffix):
            return SearchType.DRUG

    for keyword in MECHANISM_KEYWORDS:
        if keyword.lower() in term_lower:
            return SearchType.MECHANISM

    for keyword in DISEASE_KEYWORDS:
        if keyword.lower() in term_lower:
            return SearchType.DISEASE

    return SearchType.DRUG


# ──────────────────────────────────────────────
# Query builders by type
# ──────────────────────────────────────────────

def _normalize_drug_name(name: str) -> str:
    """
    If the name appears to be in Spanish (castellanized INN),
    converts it to the English INN so APIs can find it.

    Example: "semaglutida" → "semaglutide"
             "pembrolizumab" → "pembrolizumab" (unchanged, already INN)
    """
    name_lower = name.lower().strip()

    for suffix_es, suffix_en in _SUFFIXES_ES_TO_EN:
        if name_lower.endswith(suffix_es):
            normalized_name = name_lower[: -len(suffix_es)] + suffix_en
            return normalized_name

    return name.lower().strip()


def _build_drug_queries(drug: str) -> SearchQuery:
    """Builds optimized queries when the input is a drug."""
    drug_inn = _normalize_drug_name(drug)

    return SearchQuery(
        original_term=drug,
        search_type=SearchType.DRUG,
        query_clinicaltrials={
            "method": "search_by_drug",
            "args": {"drug_name": drug_inn},
        },
        query_opentargets={
            "method": "search_drug",
            "args": {"drug_name": drug_inn},
        },
        query_pubmed=f'"{drug_inn}"[Title/Abstract] AND (clinical trial[pt] OR review[pt])',
    )


def _build_mechanism_queries(mechanism: str) -> SearchQuery:
    """Builds optimized queries when the input is a mechanism of action."""
    return SearchQuery(
        original_term=mechanism,
        search_type=SearchType.MECHANISM,
        query_clinicaltrials={
            "method": "search_by_term",
            "args": {"term": mechanism},
        },
        query_opentargets={
            "method": "search_drug",
            "args": {"drug_name": mechanism},
        },
        query_pubmed=f'"{mechanism}"[Title/Abstract] AND (clinical trial[pt] OR review[pt])',
    )


def _build_disease_queries(disease: str) -> SearchQuery:
    """Builds optimized queries when the input is a disease."""
    return SearchQuery(
        original_term=disease,
        search_type=SearchType.DISEASE,
        query_clinicaltrials={
            "method": "search_by_condition",
            "args": {"condition": disease},
        },
        query_opentargets={
            "method": "search_drugs_by_disease",
            "args": {"disease_name": disease},
        },
        query_pubmed=f'"{disease}"[Title/Abstract] AND (clinical trial[pt] OR review[pt])',
    )
