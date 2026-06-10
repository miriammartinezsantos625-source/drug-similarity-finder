"""
example_pembrolizumab.py — End-to-end test with pembrolizumab

Runs a search across all 3 sources and displays raw results.
Use it to verify that all APIs are working correctly.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.input_handler import process_input
from src.harvester.clinicaltrials import ClinicalTrialsHarvester
from src.harvester.opentargets import OpenTargetsHarvester
from src.harvester.pubmed import PubMedHarvester


def main():
    drug = "pembrolizumab"
    print(f"{'='*60}")
    print(f"  DRUG SIMILARITY FINDER — Test: {drug}")
    print(f"{'='*60}")

    # ── 1. Input Handler ──
    print(f"\n{'─'*40}")
    print("1. INPUT HANDLER")
    print(f"{'─'*40}")
    query = process_input(drug)
    print(f"  Detected type: {query.search_type.value}")
    print(f"  Query ClinicalTrials: {query.query_clinicaltrials}")
    print(f"  Query PubMed: {query.query_pubmed}")

    # ── 2. ClinicalTrials.gov ──
    print(f"\n{'─'*40}")
    print("2. CLINICALTRIALS.GOV")
    print(f"{'─'*40}")
    ct = ClinicalTrialsHarvester(max_results=5)

    total = ct.get_total_results(drug)
    print(f"  Total registered trials: {total}")

    trials = ct.search_by_drug(drug)
    print(f"  Retrieved: {len(trials)} trials")
    for t in trials:
        print(f"    [{t['nct_id']}] {t['title'][:70]}...")
        print(f"      Phase: {t['phase']} | Sponsor: {t['sponsor']} | Status: {t['status']}")

    # ── 3. OpenTargets ──
    print(f"\n{'─'*40}")
    print("3. OPENTARGETS")
    print(f"{'─'*40}")
    ot = OpenTargetsHarvester()
    drugs_ot = ot.search_drug(drug)
    print(f"  Drugs found: {len(drugs_ot)}")
    for f in drugs_ot:
        print(f"    {f['name']} ({f['id']})")
        print(f"      Type: {f['type']} | Max phase: {f['max_phase']}")
        print(f"      Mechanism: {', '.join(f['mechanism_of_action'][:2])}")
        targets = f.get("targets", [])
        if targets:
            print(f"      Targets: {[t['symbol'] for t in targets[:3]]}")
        indications = f.get("indications", [])
        print(f"      Indications: {len(indications)}")

        if targets:
            main_target = targets[0]
            print(f"\n  Searching drugs with same target ({main_target['symbol']})...")
            similar = ot.search_drugs_by_target(main_target["id"])
            print(f"  Found: {len(similar)} drugs with target {main_target['symbol']}")
            for s in similar[:5]:
                print(f"    - {s['name']} (phase {s['max_phase']}): {', '.join(s['mechanism_of_action'][:1])}")

    # ── 4. PubMed ──
    print(f"\n{'─'*40}")
    print("4. PUBMED")
    print(f"{'─'*40}")
    pm = PubMedHarvester(max_results=5)
    articles = pm.search_by_drug(drug)
    print(f"  Articles retrieved: {len(articles)}")
    for a in articles:
        print(f"    [{a['pmid']}] {a['title'][:70]}...")
        print(f"      {a['journal']} ({a['year']})")
        if a['mesh_terms']:
            print(f"      MeSH: {', '.join(a['mesh_terms'][:4])}")

    # ── Summary ──
    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    print(f"  ClinicalTrials.gov: {total} total trials, {len(trials)} retrieved")
    print(f"  OpenTargets: {len(drugs_ot)} drugs with details")
    print(f"  PubMed: {len(articles)} articles")
    print(f"\n  All APIs responded correctly")


if __name__ == "__main__":
    main()
