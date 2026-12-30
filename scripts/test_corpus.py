#!/usr/bin/env python3
"""Positive and negative-control tests for DecapodLabs/research corpus engine."""

from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest

from scripts.build_study import seal_study_manifest
from scripts.export_site_registry import build_site_projection
from scripts.new_study import scaffold_study
from scripts.validate_corpus import validate_corpus

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestResearchCorpusEngine(unittest.TestCase):
    def _make_minimal_repo(self, tmp: pathlib.Path) -> pathlib.Path:
        shutil.copytree(ROOT / "templates", tmp / "templates")
        (tmp / "registry").mkdir()
        (tmp / "studies").mkdir()
        return tmp

    def test_scaffold_and_valid_corpus_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._make_minimal_repo(pathlib.Path(td))
            sdir = scaffold_study(
                repo,
                "DL-RES-099",
                "sample-proof",
                "formal_study",
                "Sample Formal Study",
                "https://github.com/DecapodLabs/research",
                "2026-12-29",
            )
            pdf = sdir / "sample.pdf"
            pdf.write_bytes(b"%PDF-1.7\n% minimal fixture\n%%EOF\n")
            pdf_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()

            reg = {
                "schema_version": "1.0.0",
                "repository": "https://github.com/DecapodLabs/research",
                "updated_at_utc": "2026-12-29T00:00:00Z",
                "studies": [
                    {
                        "study_id": "DL-RES-099",
                        "slug": "sample-proof",
                        "kind": "formal_study",
                        "title": "Sample Formal Study",
                        "authors": ["Alex H. Raber"],
                        "affiliation": "Decapod Labs",
                        "version": "1.0.0",
                        "status": "ready_for_author_review",
                        "peer_reviewed": False,
                        "date": "2026-12-29",
                        "abstract": "A minimal formal study fixture verifying deterministic SHA-256 checks and disclosure bounds.",
                        "corpus_path": "studies/DL-RES-099-sample-proof/",
                        "source_repository": "https://github.com/DecapodLabs/research",
                        "alphaxiv_url": None,
                        "doi": None,
                        "license": "MIT",
                        "artifacts": {
                            "pdf_path": "studies/DL-RES-099-sample-proof/sample.pdf",
                            "pdf_sha256": pdf_sha,
                            "tex_path": "studies/DL-RES-099-sample-proof/manuscript.tex",
                            "bib_path": "studies/DL-RES-099-sample-proof/references.bib",
                            "manifest_path": "studies/DL-RES-099-sample-proof/MANIFEST.json",
                            "citation_cff_path": "studies/DL-RES-099-sample-proof/CITATION.cff",
                            "author_review_path": "studies/DL-RES-099-sample-proof/AUTHOR_REVIEW_PACKAGE.md",
                        },
                    }
                ],
            }
            (repo / "registry" / "publications.json").write_text(json.dumps(reg, indent=2), encoding="utf-8")
            ok, errors, summary = validate_corpus(repo)
            self.assertTrue(ok, f"expected clean pass, got errors: {errors}")
            self.assertEqual(summary["verified_pdfs"], 1)

            # Verify seal_study_manifest records every file SHA-256 and passes validation + site export
            sealed = seal_study_manifest(sdir, compile_tex=False)
            self.assertIn("sample.pdf", sealed["files"])
            self.assertEqual(sealed["files"]["sample.pdf"]["sha256"], pdf_sha)
            ok2, errors2, _ = validate_corpus(repo)
            self.assertTrue(ok2, f"expected clean pass after sealing, got: {errors2}")

            proj = build_site_projection(repo)
            self.assertEqual(len(proj["studies"]), 1)
            self.assertEqual(proj["studies"][0]["pdf_sha256"], pdf_sha)
            self.assertIsNone(proj["studies"][0]["alphaxiv_url"])

    def test_negative_controls_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._make_minimal_repo(pathlib.Path(td))
            sdir = scaffold_study(
                repo,
                "DL-RES-098",
                "bad-controls",
                "formal_study",
                "Bad Controls Fixture",
                "https://github.com/DecapodLabs/research",
                "2026-12-29",
            )
            # Fake PDF bytes
            (sdir / "bad.pdf").write_bytes(b"NOT_A_PDF")

            reg = {
                "schema_version": "1.0.0",
                "repository": "https://github.com/DecapodLabs/research",
                "updated_at_utc": "2026-12-29T00:00:00Z",
                "studies": [
                    {
                        "study_id": "DL-RES-098",
                        "slug": "bad-controls",
                        "kind": "formal_study",
                        "title": "Bad Controls Fixture",
                        "authors": ["Alex H. Raber"],
                        "affiliation": "Decapod Labs",
                        "version": "1.0.0",
                        "status": "published",
                        "peer_reviewed": True,
                        "date": "2026-12-29",
                        "abstract": "Contains PRIVATE_INTERNAL_ONLY marker and fake publication metadata for fail-closed verification.",
                        "corpus_path": "studies/DL-RES-098-bad-controls/",
                        "source_repository": "https://github.com/DecapodLabs/research",
                        "alphaxiv_url": "https://www.alphaxiv.org/abs/placeholder",
                        "doi": "10.1234/fake",
                        "license": "MIT",
                        "artifacts": {
                            "pdf_path": "studies/DL-RES-098-bad-controls/bad.pdf",
                            "pdf_sha256": "0" * 64,
                        },
                    }
                ],
            }
            (repo / "registry" / "publications.json").write_text(json.dumps(reg, indent=2), encoding="utf-8")
            ok, errors, _ = validate_corpus(repo)
            self.assertFalse(ok)
            joined = "\n".join(errors)
            self.assertIn("internal_only_marker", joined)
            self.assertIn("placeholder_doi", joined)
            self.assertIn("placeholder_alphaxiv_url", joined)
            self.assertIn("peer_reviewed must stay false", joined)
            self.assertIn("%PDF-", joined)

    def test_live_repository_corpus_if_populated(self) -> None:
        if (ROOT / "registry" / "publications.json").is_file():
            ok, errors, _ = validate_corpus(ROOT)
            self.assertTrue(ok, f"live corpus validation failed: {errors}")


if __name__ == "__main__":
    unittest.main()
