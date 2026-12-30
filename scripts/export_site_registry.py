#!/usr/bin/env python3
"""Export a website-ready publications projection from registry/publications.json."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_corpus import validate_corpus
REPO_BLOB_BASE = "https://github.com/DecapodLabs/research/blob/main"
REPO_RAW_BASE = "https://raw.githubusercontent.com/DecapodLabs/research/main"

STATUS_LABELS = {
    "draft": "Draft",
    "portfolio_formalized": "Portfolio Formalization",
    "planned_not_executed": "Protocol / Planned (Not Executed)",
    "ready_for_author_review": "Preprint Candidate (Ready for Author Review)",
    "reviewed": "Reviewed Preprint Candidate",
    "submitted": "Submitted Preprint (Screening Pending)",
    "published": "Published Preprint (alphaXiv)",
    "revised": "Revised Preprint",
    "withdrawn": "Withdrawn",
}


def build_site_projection(root: pathlib.Path = ROOT) -> dict:
    ok, errors, _ = validate_corpus(root)
    if not ok:
        raise ValueError("Cannot export site projection from invalid corpus:\n" + "\n".join(errors))

    reg = json.loads((root / "registry" / "publications.json").read_text(encoding="utf-8"))
    out_studies = []
    for s in reg["studies"]:
        artifacts = s.get("artifacts") or {}
        resolved_links: dict[str, str | None] = {
            "corpus_url": f"https://github.com/DecapodLabs/research/tree/main/{s['corpus_path'].rstrip('/')}",
            "source_repository": s.get("source_repository"),
            "alphaxiv_url": s.get("alphaxiv_url"),
            "pdf_url": f"{REPO_RAW_BASE}/{artifacts['pdf_path']}" if artifacts.get("pdf_path") else None,
            "tex_url": f"{REPO_BLOB_BASE}/{artifacts['tex_path']}" if artifacts.get("tex_path") else None,
            "bib_url": f"{REPO_BLOB_BASE}/{artifacts['bib_path']}" if artifacts.get("bib_path") else None,
            "manifest_url": f"{REPO_BLOB_BASE}/{artifacts['manifest_path']}" if artifacts.get("manifest_path") else None,
            "citation_cff_url": (
                f"{REPO_BLOB_BASE}/{artifacts['citation_cff_path']}" if artifacts.get("citation_cff_path") else None
            ),
            "reproducibility_manifest_url": (
                f"{REPO_BLOB_BASE}/{artifacts['reproducibility_manifest_path']}"
                if artifacts.get("reproducibility_manifest_path")
                else None
            ),
        }
        out_studies.append(
            {
                "study_id": s["study_id"],
                "slug": s["slug"],
                "kind": s["kind"],
                "title": s["title"],
                "authors": s["authors"],
                "affiliation": s["affiliation"],
                "version": s["version"],
                "status": s["status"],
                "status_label": STATUS_LABELS.get(s["status"], s["status"]),
                "peer_reviewed": s["peer_reviewed"],
                "date": s["date"],
                "abstract": s["abstract"],
                "doi": s.get("doi"),
                "alphaxiv_url": s.get("alphaxiv_url"),
                "alphaxiv_receipt_id": s.get("alphaxiv_receipt_id"),
                "pdf_sha256": artifacts.get("pdf_sha256"),
                "pdf_pages": artifacts.get("pdf_pages"),
                "bibtex": s.get("bibtex"),
                "evidence_tier": s.get("evidence_tier"),
                "links": resolved_links,
                "archival_predecessors": s.get("archival_predecessors") or [],
            }
        )

    return {
        "schema_version": "1.0.0",
        "derived_from": "https://github.com/DecapodLabs/research/blob/main/registry/publications.json",
        "updated_at_utc": reg["updated_at_utc"],
        "peer_review_notice": "Preprints and technical reports are not peer-reviewed journal or conference publications unless explicitly marked peer_reviewed: true.",
        "studies": out_studies,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="Output JSON path (default: stdout)")
    args = parser.parse_args(argv)
    payload = build_site_projection(ROOT)
    rendered = json.dumps(payload, indent=2) + "\n"
    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"Wrote {out_path}")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
