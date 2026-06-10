# Drug Similarity Finder

A Streamlit application that, given a drug, mechanism of action or disease,
automatically finds similar compounds by triangulating data from
**ClinicalTrials.gov**, **OpenTargets** and **PubMed**, and generates a
comparative visual report.

## Why it exists

In pharma, Business Development and Medical Affairs teams need to know which
other drugs compete in the same therapeutic space. Today they do it manually
or pay platforms like Cortellis (€15-50k/year). This system automates that
analysis using 100% public data sources.

## Features

- **Smart input detection** — automatically classifies the query as drug,
  mechanism of action, or disease, and routes to the right API endpoints.
- **Multi-criteria similarity** — molecular target + mechanism of action +
  indications, combined into a weighted composite score.
- **Three interactive visualizations** — comparison table, similarity network
  graph, and development phase pipeline.
- **Excel export** — professionally formatted report with conditional colors,
  frozen panes, and clinical trials sheet.
- **Five result tabs** — similar drugs, similarity network, phase pipeline,
  clinical trials, PubMed literature.

## Installation

```bash
# Clone the repository
git clone https://github.com/miriammartinezsantos/drug-similarity-finder.git
cd drug-similarity-finder

# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Configure API keys for higher rate limits
cp .env.example .env
# Edit .env with your keys
```

## Usage

```bash
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

### Example queries

| Type      | Example                          | What it finds                          |
|-----------|----------------------------------|----------------------------------------|
| Drug      | `pembrolizumab`                  | Other anti-PD-1 and anti-PD-L1 drugs   |
| Drug (ES) | `semaglutida`                    | Normalized to `semaglutide`            |
| Mechanism | `BRAF inhibitor`                 | Drugs targeting BRAF                   |
| Disease   | `non-small cell lung cancer`     | Drugs in development for NSCLC         |

## Architecture

```
Input (user query)
  → Input Handler (auto-detect type, build queries)
    → Harvesters (ClinicalTrials + OpenTargets + PubMed)
      → Analyzer (multi-criteria similarity + scoring)
        → Visualizer (Plotly: table + network + timeline)
        → Reporter (Excel export)
          → Streamlit App (web UI)
```

## Tech stack

- **Python 3.11+**
- **Streamlit** — interactive web UI
- **Plotly** — interactive visualizations
- **NetworkX** — similarity graph layout
- **Pandas** — data manipulation
- **Requests** — API calls
- **openpyxl** — Excel export

## Data sources (all free)

| API                  | What it provides                  | Docs                                                                 |
|----------------------|-----------------------------------|----------------------------------------------------------------------|
| OpenTargets Platform | Targets, MoA, indications         | [platform-docs.opentargets.org](https://platform-docs.opentargets.org/) |
| ClinicalTrials.gov v2 | Clinical trials                   | [clinicaltrials.gov/data-api](https://clinicaltrials.gov/data-api/api)  |
| PubMed E-utilities   | Scientific literature             | [ncbi.nlm.nih.gov/books/NBK25500](https://www.ncbi.nlm.nih.gov/books/NBK25500/) |

## Project structure

```
drug-similarity-finder/
├── app.py                      # Streamlit UI
├── requirements.txt
├── .env.example
├── LICENSE
├── src/
│   ├── input_handler.py        # Query classification + normalization
│   ├── harvester/
│   │   ├── clinicaltrials.py   # ClinicalTrials.gov API v2 client
│   │   ├── opentargets.py      # OpenTargets GraphQL client
│   │   └── pubmed.py           # PubMed E-utilities client
│   ├── analyzer.py             # Multi-criteria similarity scoring
│   ├── visualizer.py           # Plotly: table + network + timeline
│   ├── reporter.py             # Excel export
│   └── styles.py               # Custom CSS for Streamlit
└── examples/
    └── example_pembrolizumab.py
```

## How similarity is computed

For each candidate drug, three similarity axes are computed independently and
then combined into a weighted total:

| Axis        | Method                                                   | Weight |
|-------------|----------------------------------------------------------|--------|
| Target      | Jaccard index over the sets of molecular targets         | 0.50   |
| Mechanism   | Word-level Jaccard over mechanism-of-action descriptions | 0.30   |
| Indication  | Jaccard index over disease IDs                           | 0.20   |

Total score ∈ [0, 1]. The candidates are ranked descending by total.

## License

MIT — see [LICENSE](LICENSE).

---

*Portfolio project on AI applied to the pharmaceutical industry.*
