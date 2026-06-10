"""
app.py — Drug Similarity Finder — Streamlit interface

Main app. Orchestrates all modules:
  Input → Harvest → Analyze → Visualize → Export

Design: Stripe/Linear minimal + subtle glassmorphism.

Run with:
    streamlit run app.py
"""

import streamlit as st

from src.input_handler import process_input, SearchType, _normalize_drug_name
from src.harvester.clinicaltrials import ClinicalTrialsHarvester
from src.harvester.opentargets import OpenTargetsHarvester
from src.harvester.pubmed import PubMedHarvester
from src.analyzer import analyze_similarity
from src.visualizer import create_comparison_table, create_network_graph, create_phase_timeline
from src.reporter import export_to_excel
from src.styles import (
    apply_styles,
    render_header,
    render_empty_state,
    render_results_bar,
    render_metric,
    render_badge,
    render_divider,
    render_footer,
)


# ──────────────────────────────────────────────
# Page configuration
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="Drug Similarity Finder",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_styles()
render_header()


# ──────────────────────────────────────────────
# SIDEBAR — user input
# ──────────────────────────────────────────────

st.sidebar.markdown(
    "<div style='color:#94A3B8;font-size:11px;font-weight:600;letter-spacing:0.12em;"
    "text-transform:uppercase;margin-bottom:4px;'>Drug Similarity Finder</div>"
    "<div style='color:white;font-size:16px;font-weight:600;letter-spacing:-0.01em;"
    "margin-bottom:32px;'>Clinical Intelligence</div>",
    unsafe_allow_html=True,
)

term = st.sidebar.text_input(
    "Query",
    placeholder="Drug, mechanism or disease...",
    label_visibility="visible",
)

with st.sidebar.expander("Advanced parameters"):
    max_trials = st.slider("Max clinical trials", 5, 50, 20)
    max_similar = st.slider("Max similar drugs", 5, 30, 10)
    max_pubmed = st.slider("Max PubMed articles", 5, 50, 30)

st.sidebar.markdown("")
run_btn = st.sidebar.button("Run analysis", type="primary", use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption(
    "v1.0 · ClinicalTrials.gov, OpenTargets, PubMed  \n"
    "Public open APIs"
)


# ──────────────────────────────────────────────
# MAIN LOGIC — on "Run analysis" click
# ──────────────────────────────────────────────

if run_btn and term:
    st.session_state["term"] = term

    # ── Step 1: Process input ──
    query = process_input(term)
    type_labels = {
        SearchType.DRUG: "DRUG",
        SearchType.MECHANISM: "MECHANISM",
        SearchType.DISEASE: "DISEASE",
    }

    if query.search_type == SearchType.DRUG:
        api_term = _normalize_drug_name(term)
    else:
        api_term = term

    meta = f"TYPE: {type_labels.get(query.search_type, '?')}"
    if api_term.lower() != term.lower():
        meta += f" · NORMALIZED: {api_term.upper()}"
    render_results_bar(term, meta)

    # ── Step 2: Harvest — collect data ──
    col_prog1, col_prog2, col_prog3 = st.columns(3)

    # 2a. OpenTargets
    # Strategy per search type:
    #   DRUG      → search_drug() returns drugs with full schema (targets,
    #               indications). First hit is the seed.
    #   DISEASE   → search_drugs_by_disease() returns drugs WITHOUT targets/
    #               indications. We re-fetch the first one with
    #               get_drug_details() to enrich it before passing to analyzer.
    #   MECHANISM → search_drug() rarely matches mechanism strings ("BRAF
    #               inhibitor"). Instead we resolve the target via
    #               search_target(), pull all drugs acting on it, and enrich
    #               the first one to act as seed.
    with col_prog1:
        with st.spinner("Querying OpenTargets..."):
            ot = OpenTargetsHarvester()
            if query.search_type == SearchType.DRUG:
                drugs_ot = ot.search_drug(api_term)
            elif query.search_type == SearchType.DISEASE:
                drugs_ot = ot.search_drugs_by_disease(api_term)
            else:  # MECHANISM
                target_match = ot.search_target(api_term)
                if target_match and target_match.get("id"):
                    drugs_ot = ot.search_drugs_by_target(target_match["id"])
                else:
                    # Fallback: maybe it's actually a drug name
                    drugs_ot = ot.search_drug(api_term)
            st.success(f"OpenTargets: {len(drugs_ot)} drugs")

    seed = None
    candidates = []
    if drugs_ot:
        seed = drugs_ot[0]

        # For DISEASE / MECHANISM, the seed dict lacks targets/indications.
        # Enrich it by re-fetching full details by ChEMBL id.
        needs_enrichment = (
            query.search_type != SearchType.DRUG
            and not seed.get("targets")
        )
        if needs_enrichment and seed.get("id"):
            with st.spinner("Enriching seed drug with full target data..."):
                enriched = ot.get_drug_details(seed["id"])
                if enriched:
                    seed = enriched
                    drugs_ot[0] = enriched

        targets = seed.get("targets", [])
        if targets:
            main_target = targets[0]
            target_id = main_target.get("id", "")
            if target_id:
                with st.spinner(
                    f"Finding drugs with target {main_target.get('symbol', '')}..."
                ):
                    candidates = ot.search_drugs_by_target(target_id)

    # 2b. ClinicalTrials.gov
    with col_prog2:
        with st.spinner("Querying ClinicalTrials.gov..."):
            ct = ClinicalTrialsHarvester(max_results=max_trials)
            if query.search_type == SearchType.DRUG:
                trials = ct.search_by_drug(api_term)
            elif query.search_type == SearchType.DISEASE:
                trials = ct.search_by_condition(api_term)
            else:
                trials = ct.search_by_term(api_term)
            st.success(f"ClinicalTrials: {len(trials)} trials")

    # 2c. PubMed
    with col_prog3:
        with st.spinner("Querying PubMed..."):
            pm = PubMedHarvester(max_results=max_pubmed)
            articles = pm.search_by_query(query.query_pubmed)
            st.success(f"PubMed: {len(articles)} articles")

    # ── Step 3: Similarity analysis ──
    if seed and candidates:
        with st.spinner("Computing similarity scores..."):
            ranking = analyze_similarity(seed, candidates)

        st.session_state["seed"] = seed
        st.session_state["ranking"] = ranking
        st.session_state["trials"] = trials
        st.session_state["articles"] = articles

        # ── Step 4: Metrics in glass cards ──
        render_divider()
        col1, col2, col3, col4 = st.columns(4)

        n_completed = sum(1 for e in trials if "completed" in e.get("status", "").lower())
        top_drug = ranking[0].name if ranking else "—"

        with col1:
            render_metric(
                str(len(ranking)),
                "Similar drugs",
                f"Filtered from {len(candidates)} candidates",
            )
        with col2:
            render_metric(
                str(len(trials)),
                "Clinical trials",
                f"{n_completed} completed",
            )
        with col3:
            render_metric(
                str(len(articles)),
                "Publications",
                "PubMed indexed",
            )
        with col4:
            top_score = f"{ranking[0].score_total:.2f}" if ranking else "—"
            render_metric(
                top_score,
                "Top score",
                top_drug,
                featured=True,
            )

        # ── Step 5: Visualizations in tabs ──
        render_divider()
        tab_table, tab_network, tab_timeline, tab_trials, tab_pubmed = st.tabs([
            "Similarity matrix",
            "Network",
            "Phase pipeline",
            "Clinical trials",
            "Literature",
        ])

        with tab_table:
            if ranking:
                fig_table = create_comparison_table(seed, ranking, max_similar)
                st.plotly_chart(fig_table, use_container_width=True)
            else:
                st.info("No similar drugs found after filtering candidates.")

        with tab_network:
            if ranking:
                fig_network = create_network_graph(seed, ranking, max_similar)
                st.plotly_chart(fig_network, use_container_width=True)
            else:
                st.info("No similarity data available for the network graph.")

        with tab_timeline:
            if ranking:
                fig_timeline = create_phase_timeline(seed, ranking, max_similar)
                st.plotly_chart(fig_timeline, use_container_width=True)
            else:
                st.info("No drugs to display in the pipeline.")

        with tab_trials:
            if trials:
                for e in trials[:max_trials]:
                    with st.expander(
                        f"**{e['nct_id']}** — {e['title'][:80]}"
                    ):
                        is_completed = "completed" in e.get("status", "").lower()
                        st.markdown(
                            render_badge(e["phase"])
                            + render_badge(
                                e["status"], "approved" if is_completed else ""
                            ),
                            unsafe_allow_html=True,
                        )
                        col_a, col_b = st.columns(2)
                        col_a.write(f"**Sponsor:** {e['sponsor']}")
                        col_a.write(f"**Start date:** {e['start_date']}")
                        col_b.write(f"**Enrollment:** {e['enrollment']}")
                        conditions = ", ".join(e.get("conditions", []))
                        col_b.write(f"**Conditions:** {conditions}")
                        if e.get("summary"):
                            st.caption(e["summary"][:500])
            else:
                st.info("No clinical trials found.")

        with tab_pubmed:
            if articles:
                for a in articles:
                    if not a or not isinstance(a, dict):
                        continue
                    pmid = a.get("pmid", "—")
                    title = a.get("title", "Untitled")
                    with st.expander(
                        f"**PMID {pmid}** — {title[:80]}"
                    ):
                        st.markdown(
                            render_badge(a.get("year", "—"), "year")
                            + render_badge(a.get("journal", "—")),
                            unsafe_allow_html=True,
                        )
                        if a.get("mesh_terms"):
                            st.write(
                                f"**MeSH:** {', '.join(a['mesh_terms'][:6])}"
                            )
                        if a.get("abstract"):
                            abstract = a["abstract"]
                            st.caption(abstract[:600] + "..." if len(abstract) > 600 else abstract)
            else:
                st.info("No articles found.")

        # ── Step 6: Download button ──
        render_divider()
        excel_bytes = export_to_excel(seed, ranking, trials)
        st.download_button(
            label="Download Excel report",
            data=excel_bytes,
            file_name=f"drug_similarity_{term.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    elif not seed:
        st.warning(
            f"No information found for '{term}' in OpenTargets. "
            "Try the generic name (INN) in English."
        )
    else:
        st.warning(
            "Drug found but no associated targets in OpenTargets. "
            "Similarity analysis requires target data."
        )

elif run_btn and not term:
    st.sidebar.warning("Please enter a query.")

elif "term" not in st.session_state:
    render_empty_state()


# ──────────────────────────────────────────────
# Footer — always visible
# ──────────────────────────────────────────────

render_footer()
