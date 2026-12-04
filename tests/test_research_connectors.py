import json
import unittest
from unittest.mock import patch

import research_connectors as rc


class ResearchConnectorTests(unittest.TestCase):
    def test_crossref_maps_metadata_license_and_short_abstract(self):
        payload = {
            "message": {
                "items": [{
                    "DOI": "10.1234/example",
                    "title": ["A Study of Modular Systems"],
                    "author": [{"given": "Ada", "family": "Lovelace"}, {"given": "Grace", "family": "Hopper"}],
                    "publisher": "Example Press",
                    "container-title": ["Journal of Systems"],
                    "published": {"date-parts": [[2025, 4, 3]]},
                    "URL": "https://doi.org/10.1234/example",
                    "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
                    "abstract": "<jats:p>" + ("Research evidence " * 100) + "</jats:p>",
                }]
            }
        }
        with patch.object(rc, "_fetch", return_value=json.dumps(payload).encode()):
            results = rc.search_crossref("modular systems", 3)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["doi"], "10.1234/example")
        self.assertEqual(results[0]["authors"][0], "Ada Lovelace")
        self.assertEqual(results[0]["published_at"], "2025-04-03")
        self.assertEqual(results[0]["rights_status"], "open_license")
        self.assertLessEqual(len(results[0]["abstract_excerpt"]), 600)
        self.assertTrue(results[0]["citation_label"].startswith("Ada Lovelace et al."))

    def test_arxiv_parses_atom_and_normalizes_citation_to_https(self):
        atom = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2401.12345v2</id>
            <title>  Autonomous Systems Research </title>
            <summary> A short abstract about safe automation. </summary>
            <published>2024-01-20T00:00:00Z</published>
            <author><name>Ada Lovelace</name></author>
            <author><name>Grace Hopper</name></author>
          </entry>
        </feed>"""
        with patch.object(rc, "_fetch", return_value=atom):
            results = rc.search_arxiv("autonomous systems", 5)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["external_id"], "arxiv:2401.12345")
        self.assertEqual(results[0]["source_url"], "https://arxiv.org/abs/2401.12345v2")
        self.assertEqual(results[0]["rights_status"], "unknown_rights")

    def test_europe_pmc_preserves_license_and_open_access_status(self):
        payload = {
            "resultList": {
                "result": [{
                    "doi": "10.5678/biomed",
                    "title": "Biomedical Study",
                    "authorString": "Smith J, Jones K",
                    "journalTitle": "Open Research",
                    "firstPublicationDate": "2024-05-01",
                    "isOpenAccess": "Y",
                    "license": "CC BY 4.0",
                    "abstractText": "A useful abstract.",
                }]
            }
        }
        with patch.object(rc, "_fetch", return_value=json.dumps(payload).encode()):
            results = rc.search_europe_pmc("biomedical study", 4)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["license_name"], "CC BY 4.0")
        self.assertEqual(results[0]["rights_status"], "open_license")
        self.assertEqual(results[0]["source_url"], "https://doi.org/10.5678/biomed")

    def test_connectors_reject_unknown_provider_and_short_queries(self):
        with self.assertRaises(ValueError):
            rc.search("random_web", "useful research")
        with self.assertRaises(ValueError):
            rc.search_crossref("  ")
        with self.assertRaises(ValueError):
            rc.search_arxiv("!!!")

    def test_fixed_https_provider_host_is_required(self):
        with self.assertRaises(rc.ResearchProviderError):
            rc._fetch("https://attacker.example/search?q=test", "api.crossref.org", "application/json")
        with self.assertRaises(rc.ResearchProviderError):
            rc._fetch("http://api.crossref.org/works?query=test", "api.crossref.org", "application/json")

    def test_crossref_rate_limit_is_not_silently_retried(self):
        from urllib.error import HTTPError
        with patch.object(rc, "build_opener") as build:
            opener = build.return_value
            opener.open.side_effect = HTTPError("https://api.crossref.org/works", 429, "rate limited", {}, None)
            with self.assertRaises(rc.ResearchProviderError):
                rc._fetch("https://api.crossref.org/works?query=x", "api.crossref.org", "application/json")


if __name__ == "__main__":
    unittest.main()
