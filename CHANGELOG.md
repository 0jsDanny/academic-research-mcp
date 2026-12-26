# Changelog

All notable changes to `academic-research-mcp` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-14

### Added
- Multi-database literature screening across Europe PMC/PubMed, OpenAlex, SciELO, and preprint servers (`bioRxiv`, `medRxiv`, `arXiv`).
- Citation-ranked sorting, backward/forward snowballing, and co-citation similarity tools.
- 5-tier full-text PDF resolution waterfall (`resolve_paper_access`) with direct OA, Sci-Hub (`curl_cffi`), repository URLs, Unpaywall, and optional Anna's Archive SciDB fallback.
- Verified `%PDF` binary downloads, BibTeX export, and bilingual (PT/EN) author reprint request templates.
- FastMCP stdio server packaged with `pyproject.toml` and `academic-mcp` console entrypoint.
