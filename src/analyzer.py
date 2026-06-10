"""
analyzer.py — Drug similarity analysis module

Takes a "seed" drug (the one the user searched) and a list of candidate drugs,
and computes how similar they are using three axes:

  1. Molecular target  — do they act on the same protein?
  2. Mechanism of action — is the MoA text similar?
  3. Indication         — are they tested for the same diseases?

Each axis yields a score between 0 and 1. We combine them into a composite
"similarity score" (weighted average) for ranking.

Currently 100% rule-based, no LLM (can be added later).
"""

from dataclasses import dataclass, field


# ──────────────────────────────────────────────
# Composite score weights (must sum to 1.0)
# ──────────────────────────────────────────────
WEIGHT_TARGET = 0.50
WEIGHT_MECHANISM = 0.30
WEIGHT_INDICATION = 0.20


# ──────────────────────────────────────────────
# Result data structure
# ──────────────────────────────────────────────

@dataclass
class SimilarDrug:
    """A candidate drug with its similarity breakdown."""
    id: str
    name: str
    max_phase: str = ""
    mechanism_of_action: list = field(default_factory=list)

    score_target: float = 0.0
    score_mechanism: float = 0.0
    score_indication: float = 0.0
    score_total: float = 0.0

    shared_targets: list = field(default_factory=list)
    shared_indications: list = field(default_factory=list)


# ──────────────────────────────────────────────
# Core tool: Jaccard index
# ──────────────────────────────────────────────

def _jaccard(set_a: set, set_b: set) -> float:
    """
    Measures overlap between two sets: 0 = nothing in common, 1 = identical.

        Jaccard = |intersection| / |union|
    """
    if not set_a and not set_b:
        return 0.0

    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union)


# ──────────────────────────────────────────────
# The 3 similarity axes
# ──────────────────────────────────────────────

def _similarity_by_target(seed: dict, candidate: dict) -> tuple[float, list]:
    """Axis 1 — do they share molecular targets?"""
    targets_seed = _extract_targets(seed)
    targets_candidate = _extract_targets(candidate)

    score = _jaccard(targets_seed, targets_candidate)
    shared = sorted(targets_seed & targets_candidate)
    return score, shared


def _similarity_by_mechanism(seed: dict, candidate: dict) -> float:
    """Axis 2 — is the mechanism of action text similar? (word-level Jaccard)"""
    words_seed = _text_to_words(seed.get("mechanism_of_action", []))
    words_candidate = _text_to_words(candidate.get("mechanism_of_action", []))
    return _jaccard(words_seed, words_candidate)


def _similarity_by_indication(seed: dict, candidate: dict) -> tuple[float, list]:
    """Axis 3 — are they tested for the same diseases? (by disease ID)"""
    ind_seed = _extract_indications(seed)
    ind_candidate = _extract_indications(candidate)

    score = _jaccard(ind_seed, ind_candidate)
    shared = sorted(ind_seed & ind_candidate)
    return score, shared


# ──────────────────────────────────────────────
# Helpers to extract data from harvester dicts
# ──────────────────────────────────────────────

def _extract_targets(drug: dict) -> set:
    """
    Extracts target symbols from a drug dict.

    OpenTargets dicts come in two shapes:
      - search_drug         → targets: [{"symbol": "PDCD1", ...}]
      - search_drugs_by_target → target_symbol: "PDCD1"
    We handle both.
    """
    symbols = set()

    for t in drug.get("targets", []):
        symbol = t.get("symbol", "")
        if symbol:
            symbols.add(symbol.upper())

    flat_symbol = drug.get("target_symbol", "")
    if flat_symbol:
        symbols.add(flat_symbol.upper())

    return symbols


def _extract_indications(drug: dict) -> set:
    """Extracts disease IDs from a drug dict."""
    ids = set()
    for ind in drug.get("indications", []):
        disease_id = ind.get("disease_id", "")
        if disease_id:
            ids.add(disease_id)
    return ids


def _text_to_words(text_list: list) -> set:
    """
    Converts a list of MoA phrases into a set of lowercase words,
    filtering out stop words.

    Example: ["PD-1 inhibitor"] → {"pd-1", "inhibitor"}
    """
    stop_words = {"of", "the", "a", "an", "and", "or", "to", "protein"}
    words = set()
    for text in text_list:
        if not text:
            continue
        for word in text.lower().split():
            if word not in stop_words:
                words.add(word)
    return words


# ──────────────────────────────────────────────
# Public function: orchestrates the full analysis
# ──────────────────────────────────────────────

def analyze_similarity(seed: dict, candidates: list[dict]) -> list[SimilarDrug]:
    """
    Compares the seed drug against each candidate and returns them
    ranked from most to least similar.

    Args:
        seed: dict of the searched drug (from OpenTargets).
        candidates: list of drug dicts to compare against.

    Returns:
        List of SimilarDrug sorted by score_total descending.
    """
    results = []

    for candidate in candidates:
        if candidate.get("id") and candidate.get("id") == seed.get("id"):
            continue

        s_target, shared_targets = _similarity_by_target(seed, candidate)
        s_mechanism = _similarity_by_mechanism(seed, candidate)
        s_indication, shared_indications = _similarity_by_indication(
            seed, candidate
        )

        score_total = (
            s_target * WEIGHT_TARGET
            + s_mechanism * WEIGHT_MECHANISM
            + s_indication * WEIGHT_INDICATION
        )

        results.append(
            SimilarDrug(
                id=candidate.get("id", ""),
                name=candidate.get("name", ""),
                max_phase=candidate.get("max_phase", ""),
                mechanism_of_action=candidate.get("mechanism_of_action", []),
                score_target=round(s_target, 3),
                score_mechanism=round(s_mechanism, 3),
                score_indication=round(s_indication, 3),
                score_total=round(score_total, 3),
                shared_targets=shared_targets,
                shared_indications=shared_indications,
            )
        )

    results.sort(key=lambda f: f.score_total, reverse=True)
    return results
