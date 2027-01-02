#!/usr/bin/env python3
"""Positive and negative-control tests for DecapodLabs/research corpus engine."""

from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest

from scripts.build_study import (check_bibtex_log, check_tex_log, compile_manuscript,
                                 seal_study_manifest, update_registry)
from scripts.export_site_registry import build_site_projection
from scripts.new_study import scaffold_study
from scripts.validate_corpus import check_active_sources, validate_corpus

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

    def test_active_hygiene_private_slugs_paths_and_manifest_completeness(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._make_minimal_repo(pathlib.Path(td))
            sdir = scaffold_study(
                repo,
                "DL-RES-097",
                "hygiene-completeness",
                "formal_study",
                "Hygiene Completeness Fixture",
                "https://github.com/DecapodLabs/research",
                "2027-01-01",
            )
            pdf = sdir / "sample.pdf"
            pdf.write_bytes(b"%PDF-1.7\n% minimal fixture\n%%EOF\n")
            pdf_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
            (sdir / "IMPLEMENTATION.md").write_text(
                "# Implementation\n\nClean public implementation notes.\n",
                encoding="utf-8",
            )
            (sdir / "reproduction").mkdir()
            (sdir / "reproduction" / "probe.py").write_text(
                "def run():\n    return 1\n",
                encoding="utf-8",
            )
            # LaTeX may contain em-dashes; non-LaTeX study files may not.
            (sdir / "manuscript.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\nFormal note\u2014allowed in TeX.\n\\end{document}\n",
                encoding="utf-8",
            )
            reg = {
                "schema_version": "1.0.0",
                "repository": "https://github.com/DecapodLabs/research",
                "updated_at_utc": "2027-01-01T00:00:00Z",
                "studies": [
                    {
                        "study_id": "DL-RES-097",
                        "slug": "hygiene-completeness",
                        "kind": "formal_study",
                        "title": "Hygiene Completeness Fixture",
                        "authors": ["Alex H. Raber"],
                        "affiliation": "Decapod Labs",
                        "version": "1.0.0",
                        "status": "ready_for_author_review",
                        "peer_reviewed": False,
                        "date": "2027-01-01",
                        "abstract": "Fixture testing active-file hygiene and manifest completeness.",
                        "corpus_path": "studies/DL-RES-097-hygiene-completeness/",
                        "source_repository": "https://github.com/DecapodLabs/research",
                        "alphaxiv_url": None,
                        "doi": None,
                        "license": "MIT",
                        "artifacts": {
                            "pdf_path": "studies/DL-RES-097-hygiene-completeness/sample.pdf",
                            "pdf_sha256": pdf_sha,
                            "tex_path": "studies/DL-RES-097-hygiene-completeness/manuscript.tex",
                            "bib_path": "studies/DL-RES-097-hygiene-completeness/references.bib",
                            "manifest_path": "studies/DL-RES-097-hygiene-completeness/MANIFEST.json",
                            "citation_cff_path": "studies/DL-RES-097-hygiene-completeness/CITATION.cff",
                            "author_review_path": "studies/DL-RES-097-hygiene-completeness/AUTHOR_REVIEW_PACKAGE.md",
                        },
                    }
                ],
            }
            (repo / "registry" / "publications.json").write_text(
                json.dumps(reg, indent=2), encoding="utf-8"
            )
            seal_study_manifest(sdir, compile_tex=False)
            ok, errors, _ = validate_corpus(repo)
            self.assertTrue(ok, f"expected clean sealed study to pass, got {errors}")

            # 1. Unsealed extra file in a sealed study directory must fail closed.
            (sdir / "UNSEALED_NOTE.md").write_text("Unsealed file.\n", encoding="utf-8")
            ok_unsealed, errs_unsealed, _ = validate_corpus(repo)
            self.assertFalse(ok_unsealed)
            self.assertIn("unsealed file missing from MANIFEST.json: UNSEALED_NOTE.md", "\n".join(errs_unsealed))
            (sdir / "UNSEALED_NOTE.md").unlink()

            # 2. Private repository slug in IMPLEMENTATION.md must fail closed.
            (sdir / "IMPLEMENTATION.md").write_text(
                "# Implementation\n\nSee DecapodLabs/propodus#1274.\n",
                encoding="utf-8",
            )
            seal_study_manifest(sdir, compile_tex=False)
            ok_priv, errs_priv, _ = validate_corpus(repo)
            self.assertFalse(ok_priv)
            self.assertIn("private_repository_reference", "\n".join(errs_priv))

            # 3. Workstation path leak in reproduction/*.py and em-dash in README.md must fail closed.
            (sdir / "IMPLEMENTATION.md").write_text("# Implementation\n\nClean.\n", encoding="utf-8")
            (sdir / "reproduction" / "probe.py").write_text(
                'PATH = "/Users/alice/src/research"\n',
                encoding="utf-8",
            )
            (sdir / "README.md").write_text("# Title \u2014 bad em-dash\n", encoding="utf-8")
            seal_study_manifest(sdir, compile_tex=False)
            ok_leak, errs_leak, _ = validate_corpus(repo)
            self.assertFalse(ok_leak)
            joined = "\n".join(errs_leak)
            self.assertIn("workstation_path_leak", joined)
            self.assertIn("forbidden U+2014 em-dash", joined)

    def test_live_repository_corpus_if_populated(self) -> None:
        if (ROOT / "registry" / "publications.json").is_file():
            ok, errors, _ = validate_corpus(ROOT)
            self.assertTrue(ok, f"live corpus validation failed: {errors}")


    def test_registry_sync_and_failed_validation(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            for name in ("registry", "studies"):
                shutil.copytree(ROOT / name, root / name)
            reg = root / "registry/publications.json"
            data = json.loads(reg.read_bytes())
            study, other = data["studies"][:2]
            folder = root / study["corpus_path"]
            expected = study["artifacts"].copy()
            study["artifacts"].update(pdf_sha256="bad", pdf_pages=0)
            data["updated_at_utc"] = "2000-01-01T00:00:00Z"
            reg.write_text(json.dumps(data))
            manifest = update_registry(root, folder, False)
            synced = json.loads(reg.read_bytes())
            self.assertEqual(synced["studies"][0]["artifacts"], expected)
            self.assertEqual(synced["updated_at_utc"], manifest["sealed_at_utc"])
            self.assertTrue(validate_corpus(root)[0])
            (root / other["artifacts"]["pdf_path"]).write_bytes(b"corrupt")
            before = {p: p.read_bytes() for p in (reg, folder / "MANIFEST.json",
                                                  folder / "REPRODUCIBILITY_MANIFEST.json")}
            with self.assertRaises(ValueError):
                update_registry(root, folder, False)
            for path, content in before.items():
                self.assertEqual(path.read_bytes(), content)

    def test_active_metadata_and_archive_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            source = root / "studies/examples"
            source.mkdir(parents=True)
            manifest = source / "REPRODUCIBILITY_MANIFEST.json"
            for value in (None, hashlib.sha256(b"test").hexdigest(), "ABC", "A"*64, 12):
                manifest.write_text(json.dumps({"inputs": [{"sha256": value}]}))
                errors = []
                check_active_sources(root, errors)
                self.assertEqual(bool(errors), value in ("ABC", "A"*64, 12))
            (source / "AI_DISCLOSURE-old").touch()
            contact = source / "CITATION.cff"
            contact.write_text("email: old@example.org")
            errors = []
            check_active_sources(root, errors)
            for message in ("canonical research contact", "Unexpected disclosure", "invalid SHA-256"):
                self.assertIn(message, str(errors))
            source.rename(source.with_name("archive"))
            source.mkdir()
            contact.write_text("email: ahr@decapodlabs.ai")
            errors = []
            check_active_sources(root, errors)
            self.assertEqual(errors, [])

    def test_ignored_bibtex_errors_preserve_prior_pdf(self):
        from unittest.mock import patch

        def successful_exit(args, **kwargs):
            work = pathlib.Path(args[args.index("--outdir") + 1])
            (work / "paper.log").write_text("No unresolved references")
            (work / "paper.blg").write_text("(There was 1 error message)")
            (work / "paper.pdf").write_bytes(b"invalid revision")

        with tempfile.TemporaryDirectory() as td:
            pdf = pathlib.Path(td) / "paper.pdf"
            pdf.write_bytes(b"original")
            with patch("scripts.build_study.subprocess.run", side_effect=successful_exit):
                with self.assertRaisesRegex(ValueError, "BibTeX"):
                    compile_manuscript("tectonic", pdf.with_suffix(".tex"))
            self.assertEqual(pdf.read_bytes(), b"original")
        check_bibtex_log("Database file #1: references.bib")
        for message in ("There were 12 error messages", "I didn't find a database entry"):
            with self.assertRaisesRegex(ValueError, "BibTeX"):
                check_bibtex_log(message)

    def test_tex_log(self):
        check_tex_log("Underfull box")
        for problem in ("Citation 'unknown' undefined", "Reference 'x' undefined",
                        "There were undefined references.", "I didn't find a database entry"):
            with self.assertRaises(ValueError):
                check_tex_log("LaTeX Warning: " + problem)

    def test_inconsistent_builds_fail(self):
        from unittest.mock import patch
        from scripts import check_builds
        with patch.object(check_builds, "rebuild", side_effect=[{"pdf": "a"}, {"pdf": "b"}]):
            with self.assertRaisesRegex(ValueError, "Inconsistent rebuilds"):
                check_builds.main([])


    def test_reference_rejects_consistent_drift(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from scripts import check_builds
        with patch.object(check_builds, "rebuild", return_value=check_builds.REFERENCE.copy()) as build:
            with redirect_stdout(StringIO()):
                check_builds.main(["--reference"])
            build.return_value["template"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "Reference PDF mismatch"):
                check_builds.main(["--reference"])

    def test_archival_predecessors_and_recursive_archive_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._make_minimal_repo(pathlib.Path(td))
            sdir = scaffold_study(
                repo,
                "DL-RES-097",
                "archive-guards",
                "formal_study",
                "Archive Guardrails Fixture",
                "https://github.com/DecapodLabs/research",
                "2027-01-01",
            )
            pdf = sdir / "manuscript.pdf"
            pdf.write_bytes(b"%PDF-1.7\n% active fixture\n%%EOF\n")
            pdf_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()

            arch_v1 = sdir / "archive" / "v0.1"
            arch_v1.mkdir(parents=True)
            arch_pdf = arch_v1 / "manuscript.pdf"
            arch_pdf.write_bytes(b"%PDF-1.7\n% archived v0.1\n%%EOF\n")
            arch_sha = hashlib.sha256(arch_pdf.read_bytes()).hexdigest()

            def write_reg(archive_path: str, pred_sha: str) -> None:
                reg = {
                    "schema_version": "1.0.0",
                    "repository": "https://github.com/DecapodLabs/research",
                    "updated_at_utc": "2027-01-01T00:00:00Z",
                    "studies": [
                        {
                            "study_id": "DL-RES-097",
                            "slug": "archive-guards",
                            "kind": "formal_study",
                            "title": "Archive Guardrails Fixture",
                            "authors": ["Alex H. Raber"],
                            "affiliation": "Decapod Labs",
                            "version": "0.2.0-draft",
                            "status": "draft",
                            "peer_reviewed": False,
                            "date": "2027-01-01",
                            "abstract": "Fixture verifying regular-file archival predecessor checks and nested archive rejection.",
                            "corpus_path": "studies/DL-RES-097-archive-guards/",
                            "source_repository": "https://github.com/DecapodLabs/research",
                            "alphaxiv_url": None,
                            "doi": None,
                            "license": "MIT",
                            "archival_predecessors": [
                                {
                                    "label": "v0.1.0-draft",
                                    "archive_path": archive_path,
                                    "pdf_sha256": pred_sha,
                                }
                            ],
                            "artifacts": {
                                "pdf_path": "studies/DL-RES-097-archive-guards/manuscript.pdf",
                                "pdf_sha256": pdf_sha,
                                "tex_path": "studies/DL-RES-097-archive-guards/manuscript.tex",
                                "bib_path": "studies/DL-RES-097-archive-guards/references.bib",
                                "manifest_path": "studies/DL-RES-097-archive-guards/MANIFEST.json",
                                "citation_cff_path": "studies/DL-RES-097-archive-guards/CITATION.cff",
                                "author_review_path": "studies/DL-RES-097-archive-guards/AUTHOR_REVIEW_PACKAGE.md",
                            },
                        }
                    ],
                }
                (repo / "registry" / "publications.json").write_text(
                    json.dumps(reg, indent=2), encoding="utf-8"
                )

            seal_study_manifest(sdir, compile_tex=False)

            # 1. Directory archive_path must fail closed (instead of crashing verify_reproduction.py)
            write_reg("studies/DL-RES-097-archive-guards/archive/v0.1/", arch_sha)
            ok, errors, _ = validate_corpus(repo)
            self.assertFalse(ok)
            self.assertIn("must be a regular file inside corpus", "\n".join(errors))

            # 2. Mismatched pdf_sha256 must fail closed
            write_reg("studies/DL-RES-097-archive-guards/archive/v0.1/manuscript.pdf", "f" * 64)
            ok, errors, _ = validate_corpus(repo)
            self.assertFalse(ok)
            self.assertIn("archival predecessor sha256 mismatch", "\n".join(errors))

            # 3. Valid file + matching digest passes
            write_reg("studies/DL-RES-097-archive-guards/archive/v0.1/manuscript.pdf", arch_sha)
            ok, errors, _ = validate_corpus(repo)
            self.assertTrue(ok, f"expected clean pass, got: {errors}")

            # 4. New recursive archive/*/archive/ nesting fails closed
            nested = arch_v1 / "archive" / "v0.0"
            nested.mkdir(parents=True)
            (nested / "manuscript.pdf").write_bytes(b"%PDF-1.7\n% nested\n%%EOF\n")
            seal_study_manifest(sdir, compile_tex=False)
            ok, errors, _ = validate_corpus(repo)
            self.assertFalse(ok)
            self.assertIn("forbidden recursive archive nesting", "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
