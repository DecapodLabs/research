"""Negative controls for the public evidence checks."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import verify_reproduction as audit


class ReproductionTests(unittest.TestCase):
    def test_reject_malformed_or_placeholder_digests(self):
        valid = audit.sha(b"fixture")
        audit.digests({"verified_sha256": None, "pdf_sha256": valid}, "receipt")
        for value in (valid[:-1], valid + "0", valid.upper(), "0" * 64, "abcd" * 16, [], 42):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid SHA-256"):
                audit.digests({"records": [{"binary_sha256_2694": value}]}, "receipt")

    def test_workstation_links_and_missing_targets(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            f = base / "note.md"
            for ref in ("file:///tmp/local", "/Users/person/x", "C:\\Users\\someone\\output",
                        "%2Fhome%2Fexample%2Fx", "~/runs/x", "/private/tmp/proof", "missing.md",
                        "/tmp/attachments/a.log"):
                f.write_text("[fixture](" + ref + ")")
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    audit.audit_document(base, f)
            f.write_text("[fixture](note.md#fixture)")
            audit.audit_document(base, f)
            receipt = base / "receipt.json"
            receipt.write_text('{"evidence":"/tmp/secret.json"}')
            with self.assertRaisesRegex(ValueError, "workstation"):
                audit.audit_document(base, receipt)

    def test_companions_require_distinct_reciprocal_links(self):
        study = next((audit.ROOT / "studies").glob("DL-RES-002-*"))
        data = audit.load(study / "REPRODUCIBILITY_MANIFEST.json")["public_reproduction"]
        readme = (audit.ROOT / "README.md").read_text(encoding="utf-8")
        audit.companions(data, readme)
        with self.assertRaisesRegex(ValueError, "README missing"):
            audit.companions(data, "")
        docs = data["companion_documents"]
        docs[1] = docs[0]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit.companions(data, readme)

    def test_original_pdf_and_observation_commits_do_not_replace_deposit_pins(self):
        root = audit.ROOT / "studies"
        first = next(root.glob("DL-RES-001-*"))
        study = audit.load(next(root.glob("DL-RES-002-*/REPRODUCIBILITY_MANIFEST.json")))
        archive = audit.load(first / "archive/v1/ARCHIVE_MANIFEST.json")
        data = audit.load(first / "REPRODUCIBILITY_MANIFEST.json")
        with self.assertRaisesRegex(ValueError, "archival citation"):
            audit.check_sources(data, study, archive, 'url: "https://example.invalid/latest.pdf"')
        report = data["apparatus_versions_cited"]["decapod_assurance_report"]
        report["report_commit"] = report["commit"]
        with self.assertRaisesRegex(ValueError, "Unbound report"):
            audit.check_sources(data, study, archive, (first / "CITATION.cff").read_text())

    def test_contents_and_length_are_independent(self):
        for value in (b"one", b"longer"):
            with self.assertRaisesRegex(ValueError, "byte count"):
                audit.record(value, {"sha256": audit.sha(b"two"), "bytes": 3}, "sample")
        with self.assertRaises(ValueError):
            audit.record(b"two", {"sha256": audit.sha(b"two"), "bytes": 4}, "sample")

    def test_private_transcript_cannot_be_missing_or_reused(self):
        study = next((audit.ROOT / "studies").glob("DL-RES-002-*"))
        source = audit.load(study / "REPRODUCIBILITY_MANIFEST.json")
        originals = source["recovered_operator_retained_local_archive_receipts"]
        bundle = study / source["public_reproduction"]["path"]
        for fault in ("missing", "reused", "changed", "mislabelled", "swapped"):
            data = audit.load(bundle / "manifest.json")
            rows = data["private_transcript_bindings"]
            if fault == "missing":
                rows.pop()
            if fault == "reused":
                rows[0]["transcript"] = rows[1]["transcript"]
            if fault == "swapped":
                rows[0]["transcript"], rows[1]["transcript"] = rows[1]["transcript"], rows[0]["transcript"]
            if fault == "changed":
                rows[0]["transcript"]["sha256"] = audit.sha(b"other")
            if fault == "mislabelled":
                rows[0]["record"] = "inexistent"
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                audit.provenance(data, originals, bundle)

    def test_unpinned_url_is_rejected_before_fetch(self):
        with self.assertRaisesRegex(ValueError, "pinned"):
            audit.fetch(audit.RAW + "/research/main/README.md")

    def test_both_fixtures_refuse_existing_directories(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "existing"
            target.mkdir()
            marker = target / "preserve"
            marker.write_bytes(b"original")
            fixtures = list(audit.ROOT.glob("studies/*/reproduction/*/fixtures/*.sh"))
            self.assertEqual(len(fixtures), 2)
            for script in fixtures:
                result = subprocess.run(["bash", script, target], capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(marker.read_bytes(), b"original")
