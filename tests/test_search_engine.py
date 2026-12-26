from unittest.mock import MagicMock, patch

import pytest

from academic_mcp import search_engine as se
from academic_mcp import server


def _mock_response(
    status_code=200,
    json_data=None,
    text="",
    headers=None,
    url="https://example.org/paper.pdf",
    chunks=None,
):
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text
    resp.headers = headers or {}
    resp.url = url
    resp.json.return_value = json_data if json_data is not None else {}
    resp.iter_content.return_value = iter(chunks if chunks is not None else [])
    return resp


class TestCleanDoi:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("https://doi.org/10.1016/j.antiviral.2009.10.008", "10.1016/j.antiviral.2009.10.008"),
            ("http://dx.doi.org/10.1038/s41586-020-2649-2", "10.1038/s41586-020-2649-2"),
            ("  10.1126/science.1234567  ", "10.1126/science.1234567"),
            ("", ""),
            (None, ""),
        ],
    )
    def test_clean_doi(self, raw, expected):
        assert se._clean_doi(raw) == expected


class TestResolveScihubPdf:
    def test_direct_pdf_content_type(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            headers={"content-type": "application/pdf"},
            url="https://sci-hub.ren/downloads/paper.pdf",
        )
        with patch.object(se, "_get_curl_session", return_value=session):
            assert se._resolve_scihub_pdf("10.1000/test") == "https://sci-hub.ren/downloads/paper.pdf"

    def test_protocol_relative_iframe(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            headers={"content-type": "text/html"},
            text='<html><body><iframe src="//cdn.example.org/paper.pdf#view=FitH"></iframe></body></html>',
        )
        with patch.object(se, "_get_curl_session", return_value=session):
            assert se._resolve_scihub_pdf("10.1000/test") == "https://cdn.example.org/paper.pdf#view=FitH"

    def test_relative_embed(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            headers={"content-type": "text/html"},
            text='<html><body><embed src="/downloads/abc.pdf"></body></html>',
        )
        with patch.object(se, "_get_curl_session", return_value=session):
            assert se._resolve_scihub_pdf("10.1000/test", mirror="https://sci-hub.ren") == "https://sci-hub.ren/downloads/abc.pdf"

    def test_non_200_returns_none(self):
        session = MagicMock()
        session.get.return_value = _mock_response(status_code=404)
        with patch.object(se, "_get_curl_session", return_value=session):
            assert se._resolve_scihub_pdf("10.1000/missing") is None


class TestResolvePaperAccess:
    def test_empty_doi_returns_error(self):
        res = se.resolve_paper_access("")
        assert res["status"] == "error"

    def test_tier1_direct_oa_pdf(self):
        res = se.resolve_paper_access("10.1000/test", known_oa_url="https://example.org/a.pdf?download=1")
        assert res["status"] == "success"
        assert res["provider"] == "direct_oa"
        assert res["source_type"] == "open_access"

    def test_tier2_scihub(self):
        with patch.object(se, "_resolve_scihub_pdf", return_value="https://sci-hub.ren/a.pdf"):
            res = se.resolve_paper_access("10.1000/test", known_oa_url="https://repo.example.org/landing")
        assert res["status"] == "success"
        assert res["source_type"] == "scihub"
        assert res["pdf_url"] == "https://sci-hub.ren/a.pdf"

    def test_tier3_oa_repo_landing(self):
        with patch.object(se, "_resolve_scihub_pdf", return_value=None):
            res = se.resolve_paper_access("10.1000/test", known_oa_url="https://repo.example.org/landing")
        assert res["status"] == "success"
        assert res["source_type"] == "open_access_repo"
        assert res["pdf_url"] == "https://repo.example.org/landing"

    def test_tier4_unpaywall(self):
        with (
            patch.object(se, "_resolve_scihub_pdf", return_value=None),
            patch.object(se, "_check_unpaywall_oa", return_value="https://unpaywall.org/a.pdf"),
        ):
            res = se.resolve_paper_access("10.1000/test")
        assert res["status"] == "success"
        assert res["provider"] == "unpaywall"

    def test_tier5_annas_archive_scidb(self):
        with (
            patch.object(se, "_resolve_scihub_pdf", return_value=None),
            patch.object(se, "_check_unpaywall_oa", return_value=None),
            patch.object(se, "_check_annas_archive_scidb", return_value="https://annas-archive.gl/md5/123"),
        ):
            res = se.resolve_paper_access("10.1000/test")
        assert res["status"] == "success"
        assert res["source_type"] == "annas_archive_scidb"

    def test_not_found_includes_fallback_links(self):
        with (
            patch.object(se, "_resolve_scihub_pdf", return_value=None),
            patch.object(se, "_check_unpaywall_oa", return_value=None),
            patch.object(se, "_check_annas_archive_scidb", return_value=None),
        ):
            res = se.resolve_paper_access("10.1000/none")
        assert res["status"] == "not_found"
        assert "google_scholar" in res["fallback_search_links"]
        assert "annas_archive_scidb" in res["fallback_search_links"]


class TestSearchDatabases:
    def test_search_europe_pmc(self):
        payload = {
            "resultList": {
                "result": [
                    {
                        "title": "Dengue Surveillance.",
                        "authorString": "Silva A",
                        "pubYear": "2024",
                        "doi": "10.1000/epmc",
                        "citedByCount": 42,
                        "isOpenAccess": "Y",
                        "fullTextUrlList": {
                            "fullTextUrl": [{"documentStyle": "pdf", "url": "https://epmc.org/p.pdf"}]
                        },
                    }
                ]
            }
        }
        with patch.object(se.requests, "get", return_value=_mock_response(json_data=payload)) as mock_get:
            items = se.search_europe_pmc("dengue", num_results=5, sort_by="citations")
        assert len(items) == 1
        assert items[0]["title"] == "Dengue Surveillance"
        assert items[0]["citations"] == 42
        assert items[0]["oa_url"] == "https://epmc.org/p.pdf"
        assert items[0]["source"] == "europe_pmc"
        assert mock_get.call_args.kwargs["params"]["sort"] == "CITED desc"

    def test_search_openalex_with_year_filters(self):
        payload = {
            "results": [
                {
                    "title": "OpenAlex Paper",
                    "doi": "https://doi.org/10.1000/oa",
                    "cited_by_count": 100,
                    "publication_year": 2023,
                    "authorships": [{"author": {"display_name": "Doe J"}}],
                    "open_access": {"is_oa": True, "oa_url": "https://oa.org/p.pdf"},
                }
            ]
        }
        with patch.object(se.requests, "get", return_value=_mock_response(json_data=payload)) as mock_get:
            items = se.search_openalex("climate", num_results=5, year_min=2020, year_max=2025)
        assert items[0]["doi"] == "10.1000/oa"
        assert items[0]["source"] == "openalex"
        assert "publication_year:2020-2025" in mock_get.call_args.kwargs["params"]["filter"]

    def test_search_scielo(self):
        payload = {
            "results": [
                {
                    "title": "Saude Publica",
                    "doi": "https://doi.org/10.1590/scielo",
                    "cited_by_count": 15,
                    "publication_year": 2022,
                    "authorships": [{"author": {"display_name": "Souza M"}}],
                    "open_access": {"oa_url": "https://scielo.br/p.pdf"},
                }
            ]
        }
        with patch.object(se.requests, "get", return_value=_mock_response(json_data=payload)) as mock_get:
            items = se.search_scielo("dengue", num_results=5, year_min=2020)
        assert items[0]["source"] == "scielo"
        assert items[0]["is_open_access"] is True
        assert "publisher_lineage:P4310312277" in mock_get.call_args.kwargs["params"]["filter"]

    def test_search_preprints_and_error_resilience(self):
        payload = {
            "results": [
                {
                    "title": "Preprint Work",
                    "doi": "https://doi.org/10.1101/preprint",
                    "cited_by_count": 3,
                    "publication_year": 2025,
                    "authorships": [{"author": {"display_name": "Lee K"}}],
                    "open_access": {"oa_url": "https://medrxiv.org/p.pdf"},
                    "primary_location": {"source": {"display_name": "medRxiv"}},
                }
            ]
        }
        with patch.object(se.requests, "get", return_value=_mock_response(json_data=payload)) as mock_get:
            items = se.search_preprints("epidemiology", repository="medrxiv", year_min=2024)
        assert items[0]["repository"] == "medRxiv"
        assert "S3005729997" in mock_get.call_args.kwargs["params"]["filter"]

        with patch.object(se.requests, "get", side_effect=RuntimeError("network down")):
            assert se.search_openalex("climate") == []


class TestDownloadPdf:
    def test_valid_pdf_download(self, tmp_path):
        session = MagicMock()
        session.get.return_value = _mock_response(chunks=[b"%PDF-1.4\n", b"body"])
        dest = tmp_path / "out" / "paper.pdf"
        with patch.object(se, "_get_curl_session", return_value=session):
            res = se.download_pdf("https://example.org/p.pdf", str(dest))
        assert res["success"] is True
        assert dest.read_bytes().startswith(b"%PDF")
        assert res["size_bytes"] == len(b"%PDF-1.4\nbody")

    def test_non_pdf_binary_fails(self, tmp_path):
        session = MagicMock()
        session.get.return_value = _mock_response(chunks=[b"<html>blocked</html>"])
        dest = tmp_path / "bad.pdf"
        with patch.object(se, "_get_curl_session", return_value=session):
            res = se.download_pdf("https://example.org/p.pdf", str(dest))
        assert res["success"] is False
        assert "not a valid PDF" in res["error"]

    def test_http_error_fails(self, tmp_path):
        session = MagicMock()
        session.get.return_value = _mock_response(status_code=404)
        dest = tmp_path / "missing.pdf"
        with patch.object(se, "_get_curl_session", return_value=session):
            res = se.download_pdf("https://example.org/p.pdf", str(dest))
        assert res["success"] is False
        assert "HTTP 404" in res["error"]


class TestCitationGraphAndTldr:
    def test_get_paper_citations(self):
        r1 = _mock_response(json_data={"id": "https://openalex.org/W123"})
        r2 = _mock_response(
            json_data={
                "results": [
                    {
                        "title": "Citing Paper",
                        "doi": "https://doi.org/10.1000/cite",
                        "publication_year": 2025,
                        "cited_by_count": 12,
                        "authorships": [{"author": {"display_name": "Author A"}}],
                        "open_access": {"oa_url": None},
                    }
                ]
            }
        )
        with patch.object(se.requests, "get", side_effect=[r1, r2]):
            res = se.get_paper_citations("10.1000/seed", num_results=5)
        assert len(res) == 1
        assert res[0]["source"] == "forward_citation"
        assert res[0]["doi"] == "10.1000/cite"

    def test_get_paper_references(self):
        r1 = _mock_response(json_data={"referenced_works": ["https://openalex.org/W999"]})
        r2 = _mock_response(
            json_data={
                "results": [
                    {
                        "title": "Foundational Paper",
                        "doi": "https://doi.org/10.1000/ref",
                        "publication_year": 1998,
                        "cited_by_count": 500,
                        "authorships": [{"author": {"display_name": "Pioneer P"}}],
                        "open_access": {"oa_url": None},
                    }
                ]
            }
        )
        with patch.object(se.requests, "get", side_effect=[r1, r2]):
            res = se.get_paper_references("10.1000/seed", num_results=5)
        assert len(res) == 1
        assert res[0]["source"] == "backward_reference"

    def test_get_paper_tldr(self):
        payload = {
            "title": "Seed Paper",
            "year": 2024,
            "tldr": {"text": "Concise summary."},
            "citationCount": 20,
            "influentialCitationCount": 5,
            "authors": [{"name": "Alice"}],
            "openAccessPdf": {"url": "https://example.org/oa.pdf"},
        }
        with patch.object(se.requests, "get", return_value=_mock_response(json_data=payload)):
            res = se.get_paper_tldr("10.1000/seed")
        assert res["status"] == "success"
        assert res["tldr"] == "Concise summary."
        assert res["influential_citations"] == 5

    def test_get_similar_papers_openalex_primary(self):
        r1 = _mock_response(json_data={"related_works": ["https://openalex.org/W555"]})
        r2 = _mock_response(
            json_data={
                "results": [
                    {
                        "title": "Related Work",
                        "doi": "https://doi.org/10.1000/rel",
                        "publication_year": 2024,
                        "cited_by_count": 8,
                        "authorships": [{"author": {"display_name": "Bob"}}],
                        "open_access": {"oa_url": None},
                    }
                ]
            }
        )
        with patch.object(se.requests, "get", side_effect=[r1, r2]):
            res = se.get_similar_papers("10.1000/seed", num_results=5)
        assert len(res) == 1
        assert res[0]["source"] == "similar_work"

    def test_get_similar_papers_semantic_scholar_fallback(self):
        r1 = _mock_response(status_code=404)
        r2 = _mock_response(
            json_data={
                "recommendedPapers": [
                    {"title": "S2 Rec", "authors": [{"name": "Carol"}], "year": 2025, "citationCount": 4}
                ]
            }
        )
        with patch.object(se.requests, "get", side_effect=[r1, r2]):
            res = se.get_similar_papers("10.1000/seed", num_results=5)
        assert len(res) == 1
        assert res[0]["source"] == "semantic_recommendation"


class TestBibtexAndAuthorRequest:
    def test_export_to_bibtex_partial_errors(self, tmp_path):
        ok = _mock_response(text="@article{key2024, title={Demo}}")
        fail = _mock_response(status_code=404)
        dest = tmp_path / "refs.bib"
        with patch.object(se.requests, "get", side_effect=[ok, fail]):
            res = se.export_to_bibtex(["10.1000/ok", "10.1000/miss"], str(dest))
        assert res["success"] is True
        assert res["total_exported"] == 1
        assert len(res["errors"]) == 1
        assert "@article{key2024" in dest.read_text(encoding="utf-8")

    def test_export_to_bibtex_all_fail(self, tmp_path):
        dest = tmp_path / "empty.bib"
        with patch.object(se.requests, "get", return_value=_mock_response(status_code=404)):
            res = se.export_to_bibtex(["10.1000/miss"], str(dest))
        assert res["success"] is False

    def test_generate_author_request_pt_and_en(self):
        crossref = _mock_response(
            json_data={
                "message": {
                    "title": ["Climate and Health"],
                    "author": [{"given": "Maria", "family": "Silva"}],
                }
            }
        )
        with patch.object(se.requests, "get", return_value=crossref):
            pt = se.generate_author_request("10.1000/ch", language="pt")
        assert pt["author"] == "Maria Silva"
        assert "Prezado(a)" in pt["message_template"]
        assert "Climate and Health" in pt["subject"]

        with patch.object(se.requests, "get", side_effect=RuntimeError("offline")):
            en = se.generate_author_request("10.1000/ch", language="en")
        assert en["author"] == "Researcher"
        assert "Dear Dr." in en["message_template"]


class TestMcpServerRegistration:
    def test_expected_tools_registered(self):
        tools = {tool.name for tool in server.mcp._tool_manager.list_tools()}
        expected = {
            "search_academic_papers",
            "search_scielo_latin_america",
            "search_preprints_database",
            "search_scihub_by_doi",
            "search_scihub_by_title",
            "download_scihub_pdf",
            "get_paper_citations",
            "get_paper_references",
            "get_paper_tldr",
            "get_similar_papers",
            "export_papers_to_bibtex",
            "generate_author_request_template",
        }
        assert expected.issubset(tools)
