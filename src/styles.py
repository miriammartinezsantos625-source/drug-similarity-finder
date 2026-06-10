"""
styles.py — Visual styles (Stripe/Linear minimal + subtle glassmorphism)

Centralizes the palette and all custom CSS for the app.
Philosophy: limited palette, lots of whitespace, no decorative emojis,
system fonts. Inspiration: Stripe Dashboard, Linear, Apple Settings.

Usage in app.py:
    from src.styles import apply_styles, render_header, ...
    apply_styles()   # ← inject the CSS ONCE at startup
"""

import streamlit as st
from html import escape


# ──────────────────────────────────────────────
# PALETTE (5 main colors + status)
# ──────────────────────────────────────────────
# Rules:
#   - Navy = primary text + primary accent
#   - Grays = hierarchy (secondary text, borders, soft backgrounds)
#   - Blue accent only for 1-2 key things, never decoration
#   - Status colors only where semantics require it
NAVY = "#0F172A"
NAVY_SOFT = "#1E293B"
INK = "#111827"
MUTED = "#6B7280"
LINE = "#E5E7EB"
LINE_STRONG = "#D1D5DB"
BG = "#FFFFFF"
BG_SOFT = "#FAFAFA"
ACCENT = "#2563EB"

# Semantic status colors
GOOD = "#047857"
WARN = "#B45309"
BAD = "#B91C1C"


# ──────────────────────────────────────────────
# GLOBAL CSS — everything inside ONE <style> block.
# No <link>, no Google Fonts (avoids Streamlit parsing issues).
# We use system fonts (-apple-system) which already look polished.
# ──────────────────────────────────────────────

_CSS = f"""
<style>
/* ════════════════════════════════════════════
   DECORATIVE BACKGROUND — heavily-blurred blobs.
   Give the glassmorphism something to blur against.
   Opacity 4-6% so they're nearly imperceptible.
   ════════════════════════════════════════════ */
/* Streamlit fix for correct rendering in iframes/embeds
   (without this, height: 0 + overflow: hidden = blank page) */
html, body {{
    height: 100vh !important;
    min-height: 100vh !important;
}}
.stApp {{
    background: {BG};
    position: relative;
    min-height: 100vh !important;
}}
.stApp::before {{
    content: "";
    position: fixed;
    top: -200px; right: -200px;
    width: 600px; height: 600px;
    background: radial-gradient(circle, rgba(37,99,235,0.06) 0%, transparent 70%);
    border-radius: 50%;
    z-index: 0;
    pointer-events: none;
}}
.stApp::after {{
    content: "";
    position: fixed;
    bottom: -200px; left: 30%;
    width: 700px; height: 700px;
    background: radial-gradient(circle, rgba(15,23,42,0.04) 0%, transparent 70%);
    border-radius: 50%;
    z-index: 0;
    pointer-events: none;
}}

/* ════════════════════════════════════════════
   TYPOGRAPHY — system fonts.
   No Google Fonts → faster + native look on macOS/iOS.
   ════════════════════════════════════════════ */
html, body, [class*="st-"], [class*="css-"] {{
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI',
                 Roboto, 'Helvetica Neue', Arial, sans-serif !important;
    -webkit-font-smoothing: antialiased;
    color: {INK};
}}

/* ════════════════════════════════════════════
   DARK SIDEBAR
   ════════════════════════════════════════════ */
section[data-testid="stSidebar"] {{
    background: {NAVY_SOFT} !important;
    border-right: 1px solid {NAVY};
}}

/* Sidebar body text → light gray */
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stMarkdown {{
    color: #CBD5E1 !important;
}}

/* Sidebar headings → white */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {{
    color: white !important;
    font-weight: 600;
    letter-spacing: -0.01em;
}}

/* Sidebar inputs — force dark background on the entire BaseWeb component */
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-baseweb="base-input"] {{
    background-color: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    border-radius: 6px !important;
}}
section[data-testid="stSidebar"] input[type="text"],
section[data-testid="stSidebar"] input {{
    background-color: transparent !important;
    color: white !important;
    caret-color: white !important;
    font-size: 13px !important;
}}
section[data-testid="stSidebar"] input::placeholder {{
    color: #64748B !important;
}}
section[data-testid="stSidebar"] input:focus {{
    border-color: #475569 !important;
}}

/* Sidebar divider lines */
section[data-testid="stSidebar"] hr {{
    border-color: rgba(255,255,255,0.06) !important;
}}

/* Sidebar caption */
section[data-testid="stSidebar"] .stCaption,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
    color: #64748B !important;
    font-size: 11px !important;
}}

/* Sidebar primary button — white on dark (Linear-style) */
section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
section[data-testid="stSidebar"] button[kind="primary"] {{
    background: white !important;
    color: {NAVY} !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 10px 16px !important;
    letter-spacing: -0.005em !important;
    transition: background 0.15s !important;
}}
/* Force navy on ALL inner button children (span, p, div) */
section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] * {{
    color: {NAVY} !important;
}}
section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]:hover,
section[data-testid="stSidebar"] button[kind="primary"]:hover {{
    background: #F1F5F9 !important;
}}

/* Sidebar expander */
section[data-testid="stSidebar"] details {{
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 6px !important;
}}
section[data-testid="stSidebar"] details summary {{
    color: #94A3B8 !important;
    font-size: 12px !important;
}}
/* Hide ALL Material icon-text that fails to load (sidebar + collapse btn) */
[data-testid="stIconMaterial"] {{
    font-size: 0 !important;
    overflow: hidden !important;
}}
section[data-testid="stSidebar"] [data-testid="stIconMaterial"] {{
    font-size: 0 !important;
    width: 16px !important;
    height: 16px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}}
section[data-testid="stSidebar"] [data-testid="stIconMaterial"]::before {{
    content: "" !important;
    display: block !important;
    width: 0; height: 0;
    border-left: 5px solid #94A3B8;
    border-top: 4px solid transparent;
    border-bottom: 4px solid transparent;
    font-size: 0 !important;
}}
section[data-testid="stSidebar"] details[open] [data-testid="stIconMaterial"]::before {{
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #94A3B8;
    border-bottom: none;
}}

/* Sidebar sliders */
section[data-testid="stSidebar"] [data-baseweb="slider"] {{
    color: white !important;
}}

/* ════════════════════════════════════════════
   HEADER — top bar with eyebrow + title
   ════════════════════════════════════════════ */
.dsf-header {{
    border-bottom: 1px solid {LINE};
    padding-bottom: 20px;
    margin-bottom: 32px;
    position: relative;
    z-index: 1;
}}
.dsf-header-eyebrow {{
    font-size: 11px;
    font-weight: 600;
    color: {MUTED};
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 6px;
}}
.dsf-header-title {{
    font-size: 22px;
    font-weight: 600;
    color: {NAVY};
    letter-spacing: -0.015em;
    margin: 0;
}}

/* ════════════════════════════════════════════
   EMPTY STATE / LANDING
   ════════════════════════════════════════════ */
.dsf-empty-title {{
    font-size: 32px;
    font-weight: 600;
    color: {NAVY};
    letter-spacing: -0.025em;
    line-height: 1.2;
    margin-bottom: 16px;
    margin-top: 24px;
}}
.dsf-empty-body {{
    font-size: 15px;
    color: {MUTED};
    line-height: 1.6;
    margin-bottom: 32px;
    max-width: 580px;
}}

/* ── Data sources table (glass card) ── */
.dsf-sources {{
    margin-top: 24px;
    padding: 8px 28px;
    background: rgba(255, 255, 255, 0.75);
    backdrop-filter: blur(12px) saturate(180%);
    -webkit-backdrop-filter: blur(12px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.8);
    outline: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 12px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04), 0 8px 24px rgba(15,23,42,0.06);
}}
.dsf-source-row {{
    display: grid;
    grid-template-columns: 200px 1fr 120px;
    align-items: center;
    padding: 18px 0;
    border-bottom: 1px solid rgba(229, 231, 235, 0.9);
}}
.dsf-source-row:last-child {{ border-bottom: none; }}
.dsf-source-name {{
    font-weight: 600;
    font-size: 14px;
    color: {INK};
}}
.dsf-source-desc {{
    color: {MUTED};
    font-size: 13px;
}}
.dsf-source-meta {{
    font-size: 11px;
    color: {MUTED};
    text-align: right;
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    letter-spacing: 0.05em;
}}

/* Hint box */
.dsf-hint {{
    margin-top: 32px;
    padding: 16px 20px;
    background: rgba(255, 255, 255, 0.5);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(229, 231, 235, 0.8);
    border-left: 3px solid {NAVY};
    border-radius: 8px;
    font-size: 13px;
    color: {MUTED};
}}
.dsf-hint kbd {{
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    background: white;
    border: 1px solid {LINE};
    border-radius: 3px;
    padding: 1px 6px;
    font-size: 11px;
    color: {INK};
}}

/* ════════════════════════════════════════════
   RESULTS BAR (results header)
   ════════════════════════════════════════════ */
.dsf-results-bar {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    padding-bottom: 20px;
    margin-bottom: 28px;
    border-bottom: 1px solid {LINE};
    flex-wrap: wrap;
    gap: 12px;
}}
.dsf-results-query {{
    font-size: 24px;
    font-weight: 600;
    color: {NAVY};
    letter-spacing: -0.02em;
    margin: 0;
}}
.dsf-results-query .mono {{
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    font-weight: 500;
}}
.dsf-results-meta {{
    font-size: 11px;
    color: {MUTED};
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}}

/* ════════════════════════════════════════════
   METRIC CARDS — subtle glass
   Technique: double border (inner white, outer navy 8%)
   = a sense of real glass thickness.
   ════════════════════════════════════════════ */
.dsf-metric {{
    padding: 20px 24px;
    background: rgba(255, 255, 255, 0.75);
    backdrop-filter: blur(12px) saturate(180%);
    -webkit-backdrop-filter: blur(12px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.8);
    outline: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 12px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04), 0 8px 24px rgba(15,23,42,0.06);
    position: relative;
    overflow: hidden;
    height: 100%;
}}
/* Top highlight — simulates light reflecting off glass */
.dsf-metric::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg,
        transparent 0%, rgba(255,255,255,0.9) 50%, transparent 100%);
}}
.dsf-metric-value {{
    font-size: 32px;
    font-weight: 600;
    color: {NAVY};
    letter-spacing: -0.025em;
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
}}
.dsf-metric-label {{
    font-size: 11px;
    font-weight: 600;
    color: {MUTED};
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 8px;
}}
.dsf-metric-delta {{
    font-size: 11px;
    color: {MUTED};
    margin-top: 6px;
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
}}
/* Featured metric (top score) — solid navy */
.dsf-metric.featured {{
    background: rgba(15, 23, 42, 0.85);
    border-color: rgba(255, 255, 255, 0.15);
}}
.dsf-metric.featured .dsf-metric-value {{ color: white; }}
.dsf-metric.featured .dsf-metric-label {{ color: rgba(255,255,255,0.6); }}
.dsf-metric.featured .dsf-metric-delta {{ color: rgba(255,255,255,0.5); }}
.dsf-metric.featured::before {{
    background: linear-gradient(90deg,
        transparent 0%, rgba(255,255,255,0.2) 50%, transparent 100%);
}}

/* ════════════════════════════════════════════
   MINIMAL TABS
   ════════════════════════════════════════════ */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0 !important;
    background: transparent !important;
    border-bottom: 1px solid {LINE} !important;
}}
.stTabs [data-baseweb="tab"] {{
    padding: 10px 18px 12px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    color: {MUTED} !important;
    border-bottom: 2px solid transparent !important;
    margin-bottom: -1px !important;
}}
.stTabs [aria-selected="true"] {{
    color: {NAVY} !important;
    font-weight: 600 !important;
    border-bottom-color: {NAVY} !important;
}}

/* ════════════════════════════════════════════
   EXPANDERS (trials, articles)
   ════════════════════════════════════════════ */
.main details {{
    background: rgba(255, 255, 255, 0.85) !important;
    backdrop-filter: blur(8px) !important;
    -webkit-backdrop-filter: blur(8px) !important;
    border: 1px solid {LINE} !important;
    border-radius: 8px !important;
    margin-bottom: 8px !important;
    box-shadow: 0 1px 2px rgba(15,23,42,0.03) !important;
}}

/* ════════════════════════════════════════════
   BADGES (phase, status, year, journal)
   ════════════════════════════════════════════ */
.dsf-badge {{
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    letter-spacing: 0.04em;
    padding: 2px 8px;
    border-radius: 3px;
    background: {BG_SOFT};
    border: 1px solid {LINE};
    color: {INK};
    margin-right: 6px;
}}
.dsf-badge-approved {{
    background: #ECFDF5;
    border-color: #A7F3D0;
    color: {GOOD};
}}
.dsf-badge-year {{
    background: #F5F3FF;
    border-color: #DDD6FE;
    color: #5B21B6;
}}

/* ════════════════════════════════════════════
   SUBTLE DIVIDER
   ════════════════════════════════════════════ */
.dsf-divider {{
    border: none;
    height: 1px;
    background: {LINE};
    margin: 32px 0;
}}

/* ════════════════════════════════════════════
   DOWNLOAD BUTTON
   ════════════════════════════════════════════ */
.stDownloadButton > button {{
    background: {NAVY} !important;
    color: white !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 10px 20px !important;
    letter-spacing: -0.005em !important;
}}
/* Force white on ALL children of the download button */
.stDownloadButton > button * {{
    color: white !important;
}}
.stDownloadButton > button:hover {{
    background: {NAVY_SOFT} !important;
}}

/* ════════════════════════════════════════════
   FOOTER with branding
   ════════════════════════════════════════════ */
.dsf-footer {{
    margin-top: 80px;
    padding: 24px 0;
    border-top: 1px solid {LINE};
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
}}
.dsf-footer-author {{
    font-size: 12px;
    color: {INK};
}}
.dsf-footer-author strong {{
    font-weight: 600;
    color: {NAVY};
}}
.dsf-footer-author span {{
    color: {MUTED};
    margin-left: 8px;
    padding-left: 8px;
    border-left: 1px solid {LINE};
}}
.dsf-footer-meta {{
    font-size: 11px;
    color: {MUTED};
    letter-spacing: 0.06em;
    font-family: 'SF Mono', 'JetBrains Mono', Menlo, monospace;
    text-transform: uppercase;
}}

/* ════════════════════════════════════════════
   GLOBAL FIX — Material Icons fallback
   When the Material Symbols font fails to load, the icon text
   shows as plain text (e.g. "keyboard_arrow_right").
   We hide it app-wide, not just in the sidebar.
   ════════════════════════════════════════════ */
.main [data-testid="stIconMaterial"] {{
    font-size: 0 !important;
    width: 18px !important;
    height: 18px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}}
.main [data-testid="stIconMaterial"]::before {{
    content: "" !important;
    display: block !important;
    width: 0; height: 0;
    border-left: 5px solid {MUTED};
    border-top: 4px solid transparent;
    border-bottom: 4px solid transparent;
}}
.main details[open] [data-testid="stIconMaterial"]::before {{
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {MUTED};
    border-bottom: none;
}}

/* ════════════════════════════════════════════
   Streamlit ALERTS (success/warning/info) — toned down
   ════════════════════════════════════════════ */
.stAlert {{
    border-radius: 8px !important;
    font-size: 13px !important;
    border: 1px solid {LINE} !important;
}}
</style>
"""


# ──────────────────────────────────────────────
# MAIN FUNCTION — inject CSS
# ──────────────────────────────────────────────

def apply_styles():
    """Inject the global CSS. Call ONCE at the top of app.py."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Reusable HTML components
# ──────────────────────────────────────────────

def render_header():
    """Product header: eyebrow + title. No emojis."""
    st.markdown("""
    <div class="dsf-header">
        <div class="dsf-header-eyebrow">Pharma Intelligence Platform</div>
        <h1 class="dsf-header-title">Drug Similarity Finder</h1>
    </div>
    """, unsafe_allow_html=True)


def render_empty_state():
    """Landing screen with big title, body copy, and data-sources card."""
    st.markdown("""
    <h2 class="dsf-empty-title">Cross-source drug similarity analysis.</h2>
    <p class="dsf-empty-body">
        Given a drug, mechanism of action or disease, this platform identifies
        similar compounds by triangulating three public scientific sources —
        molecular targets, clinical development, and published evidence.
    </p>

    <div class="dsf-sources">
        <div class="dsf-source-row">
            <div class="dsf-source-name">OpenTargets</div>
            <div class="dsf-source-desc">Molecular targets · MoA · indications</div>
            <div class="dsf-source-meta">EBI / Wellcome</div>
        </div>
        <div class="dsf-source-row">
            <div class="dsf-source-name">ClinicalTrials.gov</div>
            <div class="dsf-source-desc">Active and completed clinical trials</div>
            <div class="dsf-source-meta">NIH / NLM</div>
        </div>
        <div class="dsf-source-row">
            <div class="dsf-source-name">PubMed</div>
            <div class="dsf-source-desc">Scientific literature · MeSH-indexed</div>
            <div class="dsf-source-meta">NCBI / NLM</div>
        </div>
    </div>

    <div class="dsf-hint">
        Enter a query in the sidebar and press <kbd>Run analysis</kbd> to begin.
    </div>
    """, unsafe_allow_html=True)


def render_results_bar(query: str, meta: str):
    """Results-page header showing the query and meta info."""
    st.markdown(f"""
    <div class="dsf-results-bar">
        <h2 class="dsf-results-query">
            Results for <span class="mono">{escape(query)}</span>
        </h2>
        <div class="dsf-results-meta">{escape(meta)}</div>
    </div>
    """, unsafe_allow_html=True)


def render_metric(value: str, label: str, delta: str = "", featured: bool = False):
    """
    Glass metric card.

    Args:
        value: the large number or text (e.g., "15", "0.87")
        label: uppercase label (e.g., "Similar drugs")
        delta: extra context below (e.g., "Filtered from 47")
        featured: if True, solid navy background (to highlight the top score)
    """
    css_class = "dsf-metric featured" if featured else "dsf-metric"
    delta_html = f'<div class="dsf-metric-delta">{escape(delta)}</div>' if delta else ""
    st.markdown(f"""
    <div class="{css_class}">
        <div class="dsf-metric-value">{escape(str(value))}</div>
        <div class="dsf-metric-label">{escape(label)}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)


def render_badge(text: str, kind: str = "") -> str:
    """
    Returns the HTML for a badge (does NOT render it, returns a string).
    Use it by concatenating several badges in a single st.markdown call.

    Args:
        text: badge content
        kind: "approved", "year" or "" for neutral
    """
    css_class = f"dsf-badge dsf-badge-{kind}" if kind else "dsf-badge"
    return f'<span class="{css_class}">{escape(str(text))}</span>'


def render_divider():
    """Subtle divider line."""
    st.markdown('<hr class="dsf-divider">', unsafe_allow_html=True)


def render_footer():
    """Footer with author branding."""
    st.markdown("""
    <div class="dsf-footer">
        <div class="dsf-footer-author">
            Built by <strong>Miriam Mart&iacute;nez Santos, PhD</strong>
            <span>AI for Pharma &middot; Portfolio</span>
        </div>
        <div class="dsf-footer-meta">v1.0 &middot; 2026</div>
    </div>
    """, unsafe_allow_html=True)
