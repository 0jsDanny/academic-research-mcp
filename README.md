<div align="center">

# 🔬 Academic Research MCP

**A citation-aware MCP server for multi-database literature screening, snowballing, AI summarization, and 5-tier full-text PDF retrieval.**

[![build](https://img.shields.io/github/actions/workflow/status/0jsDanny/academic-research-mcp/ci.yml?branch=main&label=build&style=flat)](https://github.com/0jsDanny/academic-research-mcp/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-blue?style=flat)](LICENSE)
[![release](https://img.shields.io/github/v/release/0jsDanny/academic-research-mcp?style=flat)](https://github.com/0jsDanny/academic-research-mcp/releases)
[![python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-FastMCP%20stdio-10B981?style=flat)](https://modelcontextprotocol.io/)
[![uv](https://img.shields.io/badge/uv-ready-DE5FE9?style=flat)](https://docs.astral.sh/uv/)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-v2.1%20adopted-ff69b4?style=flat)](CODE_OF_CONDUCT.md)

[Why This Server](#-why-this-server) •
[Architecture](#-architecture--pipelines) •
[Databases](#-databases--integrations) •
[MCP Tools](#-available-mcp-tools) •
[Quickstart](#-installation--quickstart) •
[Configuration](#-client-configuration)

</div>

---

> [!TIP]
> **Built for real literature reviews, not naive keyword matching.**
> **Academic Research MCP** mirrors how human researchers work: cross-database screening sorted by citation impact, backward/forward citation *snowballing*, Semantic Scholar TLDR extraction, BibTeX export, and a 5-tier PDF resolution waterfall that seamlessly handles both legacy paywalled journals and post-2021 Open Access publications.

---

## 💡 Why This Server?

| Capability | Typical Academic MCPs | Academic Research MCP |
| :--- | :--- | :--- |
| **Result Ranking** | Raw keyword relevance only | Citation-ranked (`citations`), `date`, or `relevance` across databases |
| **Literature Discovery** | Single query, isolated results | Backward & forward **snowballing** + co-citation similarity graphs |
| **Regional & Preprint Coverage** | Often US/EU journals only | Dedicated **SciELO** (Latin America / Brazil) + **bioRxiv / medRxiv / arXiv** |
| **Post-2021 Paywall Gap** | Fails when Sci-Hub lacks newer DOIs | **5-tier waterfall**: Direct OA → Sci-Hub (`curl_cffi`) → Repo → Unpaywall → SciDB |
| **Research Output** | Plain text metadata dumps | Verified `%PDF` binary downloads, `.bib` export, & bilingual author emails |

---

## 🏛 Architecture & Pipelines

### 1. End-to-End Literature Review Workflow

```mermaid
flowchart LR
    Agent(["🤖 AI Agent / Researcher"]) --> Screen

    subgraph Screen["1 · Multi-Database Screening"]
        direction TB
        EPMC["Europe PMC / PubMed<br/>Biomedical & MeSH"]
        OAlex["OpenAlex<br/>250M+ Global Works"]
        SciELO["SciELO Network<br/>LatAm & Public Health"]
        Pre["Preprint Servers<br/>bioRxiv · medRxiv · arXiv"]
    end

    Screen --> Rank["2 · Seminal Triage<br/>Sort by Citations + Ai2 TLDR"]

    subgraph Graph["3 · Snowballing & Graph Expansion"]
        direction TB
        Back["get_paper_references<br/>Backward: Foundations"]
        Fwd["get_paper_citations<br/>Forward: State of the Art"]
        Sim["get_similar_papers<br/>Co-citation Discovery"]
    end

    Rank --> Graph
    Graph --> Resolve["4 · 5-Tier PDF Waterfall<br/>resolve_paper_access"]

    subgraph Output["5 · Local Research Artifacts"]
        direction TB
        PDF["download_scihub_pdf<br/>Verified %PDF Binary"]
        Bib["export_papers_to_bibtex<br/>Zotero / VOSviewer .bib"]
        Mail["generate_author_request_template<br/>PT / EN Reprint Request"]
    end

    Resolve --> Output
```

### 2. Five-Tier Full-Text PDF Resolution Waterfall

Every call to `search_academic_papers`, `search_scihub_by_doi`, or `search_scihub_by_title` runs `resolve_paper_access()` in strict priority order to maximize retrieval rate while respecting Open Access availability:

```mermaid
flowchart TD
    Start(["DOI + Optional OA Metadata"]) --> T1{"Tier 1: Direct .pdf<br/>OA URL?"}
    T1 -- "Yes" --> Hit(["✅ Return PDF URL"])
    T1 -- "No" --> T2{"Tier 2: Sci-Hub Mirror<br/>curl_cffi TLS Impersonation"}
    T2 -- "Found" --> Hit
    T2 -- "Miss" --> T3{"Tier 3: Known OA /<br/>Repository Landing URL?"}
    T3 -- "Yes" --> Hit
    T3 -- "No" --> T4{"Tier 4: Unpaywall API<br/>Green / Gold OA"}
    T4 -- "Found" --> Hit
    T4 -- "Miss" --> T5{"Tier 5: Anna's Archive SciDB<br/>if ANNAS_ARCHIVE_COOKIE set"}
    T5 -- "Found" --> Hit
    T5 -- "Miss" --> Fallback["⚠️ Return Fallback Search Links<br/>SciDB · Scholar · ResearchGate"]
    Fallback --> Outreach["✉️ generate_author_request_template<br/>PT / EN Author Email"]
```

---

## 🌐 Databases & Integrations

| Source / Engine | Scope | Primary Role | Implementation Highlights |
| :--- | :--- | :--- | :--- |
| **Europe PMC / PubMed** | Biomedical & Health | Global health screening | 45M+ records, `CITED desc` ranking, direct PMC PDF extraction |
| **OpenAlex** | All Academic Sciences | Catalog, SciELO & citation graph | 250M+ works, citation/reference chaining, related-work discovery |
| **SciELO** *(via OpenAlex)* | Latin America & Brazil | Regional epidemiology & SUS | Filtered by SciELO publisher lineage; supports PT / ES / EN queries |
| **Preprints** *(via OpenAlex)* | bioRxiv, medRxiv, arXiv | Cutting-edge unpublished work | Filters by preprint repository ID or `type:preprint`, newest-first sorting |
| **Semantic Scholar (Ai2)** | Cross-disciplinary | AI summaries & recommendations | 1-sentence TLDRs, `influentialCitationCount`, recommendation fallback |
| **Sci-Hub** | Paywalled Publishers | Legacy subscription retrieval | Browser TLS fingerprint spoofing (`chrome124` via `curl_cffi`) |
| **Unpaywall** | Legal Open Access | Post-2021 OA manuscript fallback | Institutional repositories & green/gold OA PDF resolution |
| **Anna's Archive SciDB** | Archival Literature | Optional authenticated tier | Activated automatically when `ANNAS_ARCHIVE_COOKIE` is configured |
| **Crossref & `doi.org`** | DOI Metadata Registry | Citations & author outreach | Official `application/x-bibtex` export and author metadata lookup |

---

## 🛠 Available MCP Tools

The server exposes **12 tools** over `stdio` via FastMCP:

| Category | Tool | Purpose |
| :--- | :--- | :--- |
| **Screening** | `search_academic_papers` | Unified search across `europe_pmc`, `openalex`, `scielo`, `preprints`, `biorxiv`, `medrxiv`, `arxiv` |
| **Screening** | `search_scielo_latin_america` | Dedicated Latin American & Brazilian scientific literature search |
| **Screening** | `search_preprints_database` | Search preprints across `all`, `medrxiv`, `biorxiv`, or `arxiv` |
| **Citation Graph** | `get_paper_citations` | **Forward snowballing**: top cited works that cite a target DOI |
| **Citation Graph** | `get_paper_references` | **Backward snowballing**: top cited foundational references of a DOI |
| **Citation Graph** | `get_similar_papers` | Co-citation & semantic similarity discovery (OpenAlex + Semantic Scholar) |
| **AI Analysis** | `get_paper_tldr` | 1-sentence Semantic Scholar TLDR and influential citation metrics |
| **PDF Resolution** | `search_scihub_by_doi` | Resolve full-text PDF URL from a DOI via the 5-tier waterfall |
| **PDF Resolution** | `search_scihub_by_title` | Resolve DOI from an article title and retrieve its PDF URL |
| **PDF Resolution** | `download_scihub_pdf` | Stream PDF to disk and verify `%PDF` binary header integrity |
| **Export & Outreach** | `export_papers_to_bibtex` | Fetch official BibTeX entries for multiple DOIs and write a `.bib` file |
| **Export & Outreach** | `generate_author_request_template` | Generate a polite PT or EN email/ResearchGate message to the first author |

<details>
<summary><b>📖 Detailed Tool Signatures & Parameters (click to expand)</b></summary>

#### 1. `search_academic_papers`
Unified search engine with citation ranking and automated PDF resolution.
- `query` (`str`, required): Keywords or topic.
- `num_results` (`int`, default `10`, max `50`): Max records to return.
- `sort_by` (`str`, default `"citations"`): `"citations"`, `"relevance"`, or `"date"`.
- `database` (`str`, default `"europe_pmc"`): `"europe_pmc"`, `"openalex"`, `"scielo"`, `"preprints"`, `"biorxiv"`, `"medrxiv"`, or `"arxiv"`.
- `year_min` / `year_max` (`int`, optional): Publication year bounds (applied to OpenAlex, SciELO, and Preprints).

#### 2. `search_scielo_latin_america`
Specialized search for Latin American and Brazilian health & scientific literature.
- `query` (`str`, required): Query in Portuguese, Spanish, or English.
- `num_results` (`int`, default `10`): Max records to return.
- `sort_by` (`str`, default `"citations"`): `"citations"` or `"relevance"`.
- `year_min` / `year_max` (`int`, optional): Publication year bounds.

#### 3. `search_preprints_database`
Direct search for unpublished and pre-print research.
- `query` (`str`, required): Topic keywords.
- `repository` (`str`, default `"all"`): `"all"`, `"medrxiv"`, `"biorxiv"`, or `"arxiv"`.
- `num_results` (`int`, default `10`): Number of preprints to return.
- `sort_by` (`str`, default `"date"`): `"date"` (newest first) or `"citations"`.
- `year_min` (`int`, optional): Minimum publication year.

#### 4. `get_paper_citations` *(Forward Snowballing)*
- `doi` (`str`, required): Target paper DOI.
- `num_results` (`int`, default `10`): Max citing papers to return.

#### 5. `get_paper_references` *(Backward Snowballing)*
- `doi` (`str`, required): Target paper DOI.
- `num_results` (`int`, default `10`): Max referenced papers to return.

#### 6. `get_similar_papers` *(Co-Citation Discovery)*
- `doi` (`str`, required): Seed paper DOI.
- `num_results` (`int`, default `10`): Max related papers to return.

#### 7. `get_paper_tldr` *(Ai2 Semantic Scholar Summary)*
- `doi` (`str`, required): Target paper DOI.

#### 8. `search_scihub_by_doi`
- `doi` (`str`, required): Target DOI (URL prefixes like `https://doi.org/` are stripped automatically).

#### 9. `search_scihub_by_title`
- `title` (`str`, required): Exact or partial article title.

#### 10. `download_scihub_pdf`
- `pdf_url` (`str`, required): Direct PDF URL obtained from resolution/search results.
- `output_path` (`str`, required): Local destination path (e.g., `C:/Users/User/Downloads/paper.pdf`).

#### 11. `export_papers_to_bibtex` *(Zotero & VOSviewer)*
- `dois` (`list[str]`, required): List of DOIs to export.
- `output_path` (`str`, required): Local `.bib` output path.

#### 12. `generate_author_request_template`
- `doi` (`str`, required): Target paper DOI.
- `language` (`str`, default `"pt"`): `"pt"` (Portuguese) or `"en"` (English).

</details>

---

## 🚀 Installation & Quickstart

### Prerequisites
- **Python 3.10+**
- [`uv`](https://docs.astral.sh/uv/) *(recommended)* or `pip`

### Clone & Install

```bash
git clone https://github.com/0jsDanny/academic-research-mcp.git
cd academic-research-mcp
```

Using **`uv`** *(recommended)*:
```bash
uv venv
uv pip install -e .
```

Using **`pip`**:
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
```

Verify the CLI entry point works:
```bash
uv run academic-mcp
```

---

## ⚙ Client Configuration

<details open>
<summary><b>Google Antigravity IDE</b> — <code>~/.gemini/config/mcp_config.json</code></summary>

```json
{
  "mcpServers": {
    "academic-scihub": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/academic-research-mcp",
        "academic-mcp"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1",
        "SCIHUB_BASE_URL": "https://sci-hub.ren",
        "SCIHUB_TIMEOUT_SECONDS": "12"
      }
    }
  }
}
```

</details>

<details>
<summary><b>Claude Desktop</b> — <code>claude_desktop_config.json</code></summary>

```json
{
  "mcpServers": {
    "academic-scihub": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/academic-research-mcp",
        "academic-mcp"
      ],
      "env": {
        "SCIHUB_BASE_URL": "https://sci-hub.ren"
      }
    }
  }
}
```

</details>

<details>
<summary><b>Cursor IDE</b> — <code>.cursor/mcp.json</code></summary>

```json
{
  "mcpServers": {
    "academic-scihub": {
      "command": "python",
      "args": ["-u", "/path/to/academic-research-mcp/src/academic_mcp/server.py"],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

</details>

---

## 🔧 Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `SCIHUB_BASE_URL` | `https://sci-hub.ren` | Primary Sci-Hub mirror URL used in Tier 2 resolution. |
| `SCIHUB_TIMEOUT_SECONDS` | `12` | HTTP request timeout (in seconds) for Sci-Hub and SciDB lookups. |
| `ANNAS_ARCHIVE_COOKIE` | *(unset)* | Optional authenticated session cookie enabling Tier 5 Anna's Archive SciDB fallback. |
| `PYTHONUNBUFFERED` | `1` | Recommended for MCP clients to ensure immediate `stdio` JSON-RPC flushing. |

> [!NOTE]
> `ANNAS_ARCHIVE_COOKIE` is completely optional. Without it, unresolved paywalled papers still return direct fallback search links (SciDB, Google Scholar, ResearchGate) for manual inspection or author outreach.

---

## 🧪 Demo Workflow

Run the included end-to-end pipeline example ([`examples/demo_workflow.py`](examples/demo_workflow.py)):

```bash
python examples/demo_workflow.py
```

<details>
<summary><b>Sample Console Output (click to expand)</b></summary>

```text
======================================================================
STEP 1: MULTI-DATABASE SCREENING
======================================================================
[Europe PMC] Top cited papers for: 'deforestation climate malaria amazon basin'
  1. Present and future arboviral threats (2010) | 1085 citations | DOI: 10.1016/j.antiviral.2009.10.008

[SciELO Latin America] Regional studies for: 'dengue brasil clima'
  - Leptospirosis: Puesta al día (2007) | DOI: 10.4067/s0716-10182007000300008

[Preprints (2025-2026)] Recent unpublished papers:
  - Modelling Malaria at the Human–Environment Interface in the Cross-Border Oiapoque Basin [Research Square] (2026)

======================================================================
STEP 2 & 3: CITATION SNOWBALLING FOR CORE PAPER
======================================================================
[Backward Snowballing] Foundational references:
  <- The Arboviruses: Epidemiology and Ecology (2019) | 1240 citations
[Forward Snowballing] Seminal papers citing this work later:
  -> Zika Virus (2016) | 1466 citations

======================================================================
STEP 4: FULL-TEXT RETRIEVAL & DOWNLOAD
======================================================================
Downloading from: https://sci.bban.top/pdf/10.1016/j.antiviral.2009.10.008.pdf#view=FitH
Download result: {'success': True, 'path': '.../sample_downloaded_paper.pdf', 'size_bytes': 2852792}
```

</details>

---

## 📁 Project Structure

```text
academic-research-mcp/
├── examples/
│   └── demo_workflow.py          # 4-step literature review demonstration
├── src/
│   └── academic_mcp/
│       ├── __init__.py
│       ├── search_engine.py      # Database clients, 5-tier resolver, BibTeX & outreach
│       └── server.py             # FastMCP stdio server & 12 tool definitions
├── pyproject.toml                # Package metadata & academic-mcp entry point
├── requirements.txt              # Pinned runtime dependencies
└── LICENSE                       # MIT License
```

---

## 📄 License & Disclaimer

Licensed under the [MIT License](LICENSE).

> [!WARNING]
> **Academic & Legal Disclaimer**: This project is intended strictly for educational, academic, and research workflows. Users are solely responsible for complying with applicable copyright laws, publisher terms of service, and local intellectual property regulations in their jurisdiction.
