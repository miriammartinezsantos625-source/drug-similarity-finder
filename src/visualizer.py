"""
visualizer.py — Results visualization module

Takes the list of SimilarDrug from the analyzer and generates
three interactive visualizations with Plotly:

  1. Comparative table — summary of each drug with its scores
  2. Network graph    — similarity network between drugs
  3. Timeline         — drugs ordered by development phase

All functions return plotly.graph_objects.Figure objects,
which can then be:
  - Displayed in the browser with .show()
  - Embedded in Streamlit with st.plotly_chart()
  - Exported to HTML with .write_html()
"""

import pandas as pd
import plotly.graph_objects as go
import networkx as nx

from src.analyzer import SimilarDrug


# ──────────────────────────────────────────────
# Function 1: Comparative table
# ──────────────────────────────────────────────

def create_comparison_table(
    seed: dict,
    similar_drugs: list[SimilarDrug],
    top_n: int = 15
) -> go.Figure:
    """
    Generates an interactive table with the most similar drugs.

    Args:
        seed: dict of the searched drug (for the title).
        similar_drugs: list of SimilarDrug already sorted by score (from analyzer).
        top_n: how many to show (default 15).

    Returns:
        Plotly Figure with the table ready for .show() or Streamlit.
    """
    top = similar_drugs[:top_n]

    data = pd.DataFrame({
        "Drug": [f.name for f in top],
        "Phase": [f.max_phase for f in top],
        "MoA": [", ".join(f.mechanism_of_action) if f.mechanism_of_action else "—" for f in top],
        "Shared targets": [", ".join(f.shared_targets) if f.shared_targets else "—" for f in top],
        "Target score": [f.score_target for f in top],
        "MoA score": [f.score_mechanism for f in top],
        "Indication score": [f.score_indication for f in top],
        "Total score": [f.score_total for f in top],
    })

    score_colors = []
    for score in data["Total score"]:
        if score >= 0.7:
            score_colors.append("rgba(0, 180, 0, 0.3)")
        elif score >= 0.4:
            score_colors.append("rgba(255, 200, 0, 0.3)")
        else:
            score_colors.append("rgba(255, 80, 80, 0.3)")

    no_color = ["white"] * len(top)
    colors_by_column = [
        no_color,       # Drug
        no_color,       # Phase
        no_color,       # MoA
        no_color,       # Shared targets
        no_color,       # Target score
        no_color,       # MoA score
        no_color,       # Indication score
        score_colors,   # Total score
    ]

    fig = go.Figure(data=[go.Table(
        header=dict(
            values=list(data.columns),
            fill_color="#2c3e50",
            font=dict(color="white", size=12),
            align="left",
        ),
        cells=dict(
            values=[data[col] for col in data.columns],
            fill_color=colors_by_column,
            font=dict(size=11),
            align="left",
            height=30,
        ),
    )])

    seed_name = seed.get("name", "drug")
    table_height = max(400, 100 + len(top) * 38)
    fig.update_layout(
        title=dict(
            text=f"Similar drugs to {seed_name}",
            font=dict(size=18),
        ),
        width=1200,
        height=table_height,
        margin=dict(l=20, r=20, t=60, b=20),
    )

    return fig


# ──────────────────────────────────────────────
# Function 2: Similarity network graph
# ──────────────────────────────────────────────

_EDGE_COLORS = {
    "target": "#e74c3c",
    "mechanism": "#3498db",
    "indication": "#2ecc71",
}

_EDGE_THRESHOLD = 0.1


def create_network_graph(
    seed: dict,
    similar_drugs: list[SimilarDrug],
    top_n: int = 10,
) -> go.Figure:
    """
    Generates an interactive similarity graph between drugs.

    The seed drug is placed at the center. Candidates are distributed
    around it, and connecting lines show WHY they are similar:
      - Red   = shared molecular target
      - Blue  = similar mechanism of action
      - Green = same indications

    Args:
        seed: dict of the searched drug.
        similar_drugs: list of SimilarDrug from the analyzer.
        top_n: how many candidates to include in the graph.

    Returns:
        Interactive Plotly Figure (hover for details).
    """
    top = similar_drugs[:top_n]

    G = nx.Graph()

    seed_name = seed.get("name", "SEED")
    G.add_node(seed_name, node_type="seed")

    for f in top:
        G.add_node(f.name, node_type="candidate", score=f.score_total)

        if f.score_target >= _EDGE_THRESHOLD:
            G.add_edge(
                seed_name, f.name,
                weight=f.score_target,
                edge_type="target",
                detail=f"Targets: {', '.join(f.shared_targets)}" if f.shared_targets else "Similar target",
            )
        if f.score_mechanism >= _EDGE_THRESHOLD:
            G.add_edge(
                seed_name, f.name,
                weight=f.score_mechanism,
                edge_type="mechanism",
                detail="Similar mechanism of action",
            )
        if f.score_indication >= _EDGE_THRESHOLD:
            G.add_edge(
                seed_name, f.name,
                weight=f.score_indication,
                edge_type="indication",
                detail=f"Shared indications: {len(f.shared_indications)}",
            )

    positions = nx.spring_layout(G, seed=42, k=2.0)

    edge_traces = []

    for edge_type, color in _EDGE_COLORS.items():
        typed_edges = [
            (u, v, d) for u, v, d in G.edges(data=True) if d.get("edge_type") == edge_type
        ]
        if not typed_edges:
            continue

        x_lines = []
        y_lines = []
        widths = []

        for u, v, d in typed_edges:
            x0, y0 = positions[u]
            x1, y1 = positions[v]
            x_lines.extend([x0, x1, None])
            y_lines.extend([y0, y1, None])
            widths.append(d["weight"] * 5)

        avg_width = sum(widths) / len(widths) if widths else 1

        edge_traces.append(go.Scatter(
            x=x_lines, y=y_lines,
            mode="lines",
            line=dict(width=max(1, avg_width * 3), color=color),
            name=f"Similarity by {edge_type}",
            hoverinfo="skip",
        ))

    x_nodes = []
    y_nodes = []
    texts = []
    sizes = []
    node_colors = []

    for node in G.nodes():
        x, y = positions[node]
        x_nodes.append(x)
        y_nodes.append(y)
        texts.append(node)

        if G.nodes[node].get("node_type") == "seed":
            sizes.append(40)
            node_colors.append("#e67e22")
        else:
            score = G.nodes[node].get("score", 0)
            sizes.append(15 + score * 25)
            node_colors.append("#34495e")

    hover_texts = []
    for node in G.nodes():
        if G.nodes[node].get("node_type") == "seed":
            hover_texts.append(f"<b>{node}</b><br>(query drug)")
        else:
            score = G.nodes[node].get("score", 0)
            hover_texts.append(f"<b>{node}</b><br>Total score: {score:.2f}")

    node_trace = go.Scatter(
        x=x_nodes, y=y_nodes,
        mode="markers+text",
        marker=dict(size=sizes, color=node_colors, line=dict(width=2, color="white")),
        text=texts,
        textposition="top center",
        textfont=dict(size=10),
        hovertext=hover_texts,
        hoverinfo="text",
        name="Drugs",
        showlegend=False,
    )

    fig = go.Figure(data=edge_traces + [node_trace])

    fig.update_layout(
        title=dict(
            text=f"Similarity network — {seed_name}",
            font=dict(size=18),
        ),
        showlegend=True,
        legend=dict(x=0, y=-0.1, orientation="h"),
        width=900,
        height=700,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        margin=dict(l=20, r=20, t=60, b=80),
        plot_bgcolor="white",
    )

    return fig


# ──────────────────────────────────────────────
# Function 3: Development phase timeline
# ──────────────────────────────────────────────

_PHASE_ORDER = {
    "PRECLINICAL": 0,
    "EARLY_PHASE_1": 1,
    "PHASE_I": 1,   "PHASE_1": 1,   "PHASE1": 1,
    "PHASE_II": 2,  "PHASE_2": 2,   "PHASE2": 2,
    "PHASE_III": 3, "PHASE_3": 3,   "PHASE3": 3,
    "PHASE_IV": 4,  "PHASE_4": 4,   "PHASE4": 4,
    "APPROVAL": 4,
    "APPROVED": 4,
    "WITHDRAWN": -1,
}

_PHASE_LABELS = {
    -2: "Unknown",
    -1: "Withdrawn",
    0: "Preclinical",
    1: "Phase I",
    2: "Phase II",
    3: "Phase III",
    4: "Approved",
}

_PHASE_COLORS = {
    -2: "#cbd5e1",   # light gray — unknown
    -1: "#95a5a6",
    0: "#bdc3c7",
    1: "#3498db",
    2: "#2ecc71",
    3: "#e67e22",
    4: "#e74c3c",
}

# Visual baseline: bars start at this x so that even "Unknown" / "Preclinical"
# (positions -2 and 0) render with visible width instead of zero pixels.
_BAR_BASE = -2.5


def _parse_phase(phase) -> int:
    """
    Convert any phase representation to a numeric position (-2 to 4).

    Handles:
      - None or empty string → -2 (Unknown)
      - int / float (0-4)    → that integer
      - strings like "PHASE_3", "PHASE3", "Phase III", "APPROVED"
      - numeric strings: "3", "3.0"

    Returns -2 (Unknown) when nothing matches.
    """
    if phase is None or phase == "":
        return -2

    if isinstance(phase, (int, float)):
        n = int(phase)
        return n if -1 <= n <= 4 else -2

    s = str(phase).strip().upper()
    if not s:
        return -2

    if s in _PHASE_ORDER:
        return _PHASE_ORDER[s]

    try:
        n = int(float(s))
        if -1 <= n <= 4:
            return n
    except (ValueError, TypeError):
        pass

    return -2


def create_phase_timeline(
    seed: dict,
    similar_drugs: list[SimilarDrug],
    top_n: int = 15,
) -> go.Figure:
    """
    Generates a horizontal bar chart with drugs by phase.

    Each bar extends to the drug's current phase.
    The seed drug is shown in a distinct color at the top.
    Drugs with unknown phases get a light gray bar at "Unknown" so
    the user can still see them in the ranking.

    Args:
        seed: dict of the searched drug.
        similar_drugs: list of SimilarDrug from the analyzer.
        top_n: how many candidates to show.

    Returns:
        Plotly Figure with the timeline.
    """
    top = similar_drugs[:top_n]

    names = []
    phase_positions = []
    colors = []
    bar_texts = []

    for f in reversed(top):
        pos = _parse_phase(f.max_phase)
        names.append(f.name)
        phase_positions.append(pos)
        colors.append(_PHASE_COLORS.get(pos, "#bdc3c7"))
        bar_texts.append(f"Score: {f.score_total:.2f}")

    seed_pos = _parse_phase(seed.get("max_phase", ""))
    if seed_pos == -2:
        seed_pos = 4  # seed defaults to "Approved" if unknown
    names.append(seed.get("name", "SEED"))
    phase_positions.append(seed_pos)
    colors.append("#8e44ad")
    bar_texts.append("(query drug)")

    # Trick: render bars starting from _BAR_BASE so position 0/-2 still
    # have visible width. x = (target_pos - base), base = _BAR_BASE.
    bar_widths = [pos - _BAR_BASE for pos in phase_positions]
    phase_label_texts = [_PHASE_LABELS.get(p, "Unknown") for p in phase_positions]

    fig = go.Figure(data=[go.Bar(
        x=bar_widths,
        base=_BAR_BASE,
        y=names,
        orientation="h",
        marker=dict(color=colors),
        text=bar_texts,
        textposition="outside",
        customdata=phase_label_texts,
        hovertemplate="%{y}<br>Phase: %{customdata}<extra></extra>",
    )])

    # Show only labels for positions actually present in the data
    min_pos = min(phase_positions) if phase_positions else 0
    visible_labels = {k: v for k, v in _PHASE_LABELS.items() if k >= min_pos}

    fig.update_layout(
        title=dict(
            text=f"Development pipeline — {seed.get('name', '')}",
            font=dict(size=18),
        ),
        xaxis=dict(
            title="Development phase",
            tickmode="array",
            tickvals=list(visible_labels.keys()),
            ticktext=list(visible_labels.values()),
            range=[_BAR_BASE, 5],
        ),
        yaxis=dict(title=""),
        width=900,
        height=max(400, 60 + len(names) * 30),
        margin=dict(l=150, r=80, t=60, b=40),
        plot_bgcolor="#f8f9fa",
    )

    return fig


# ──────────────────────────────────────────────
# Function 4: Orchestrator — generates all visualizations
# ──────────────────────────────────────────────

def visualize_all(
    seed: dict,
    similar_drugs: list[SimilarDrug],
    top_n: int = 10,
) -> dict[str, go.Figure]:
    """
    Generates all three visualizations at once.

    Args:
        seed: dict of the searched drug.
        similar_drugs: list of SimilarDrug from the analyzer.
        top_n: how many candidates to include.

    Returns:
        Dictionary with three figures:
            {"table": fig, "network": fig, "timeline": fig}
    """
    return {
        "table": create_comparison_table(seed, similar_drugs, top_n),
        "network": create_network_graph(seed, similar_drugs, top_n),
        "timeline": create_phase_timeline(seed, similar_drugs, top_n),
    }


# ──────────────────────────────────────────────
# Quick terminal test
# ──────────────────────────────────────────────
if __name__ == "__main__":
    from src.analyzer import analyze_similarity

    seed_demo = {
        "id": "CHEMBL3137343",
        "name": "PEMBROLIZUMAB",
        "mechanism_of_action": ["Programmed cell death protein 1 inhibitor"],
        "targets": [{"symbol": "PDCD1", "name": "PD-1"}],
        "indications": [
            {"disease": "lung cancer", "disease_id": "EFO_0001071"},
            {"disease": "melanoma", "disease_id": "EFO_0000756"},
        ],
    }

    candidates_demo = [
        {
            "id": "CHEMBL_NIVO", "name": "NIVOLUMAB", "max_phase": "APPROVAL",
            "mechanism_of_action": ["Programmed cell death protein 1 antagonist"],
            "target_symbol": "PDCD1",
            "indications": [
                {"disease": "lung cancer", "disease_id": "EFO_0001071"},
                {"disease": "melanoma", "disease_id": "EFO_0000756"},
            ],
        },
        {
            "id": "CHEMBL_ATEZO", "name": "ATEZOLIZUMAB", "max_phase": "PHASE_III",
            "mechanism_of_action": ["Programmed cell death 1 ligand 1 inhibitor"],
            "target_symbol": "CD274",
            "indications": [
                {"disease": "lung cancer", "disease_id": "EFO_0001071"},
            ],
        },
        {
            "id": "CHEMBL_ASP", "name": "ASPIRINA", "max_phase": "APPROVAL",
            "mechanism_of_action": ["Cyclooxygenase inhibitor"],
            "target_symbol": "PTGS1",
            "indications": [
                {"disease": "pain", "disease_id": "EFO_0003843"},
            ],
        },
    ]

    print("Generating visualizations with demo data...\n")
    ranking = analyze_similarity(seed_demo, candidates_demo)

    figures = visualize_all(seed_demo, ranking)
    for name, fig in figures.items():
        filepath = f"/tmp/drug_sim_{name}.html"
        fig.write_html(filepath)
        print(f"  {name}: saved to {filepath}")

    print("\nOpen the HTML files in a browser to view them.")
