#!/usr/bin/env python3
"""Scaffold a new governed Decapod Labs study under studies/<STUDY_ID>-<slug>/."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def scaffold_study(
    root: pathlib.Path,
    study_id: str,
    slug: str,
    kind: str,
    title: str,
    source_repo: str,
    date_str: str,
) -> pathlib.Path:
    if not re.fullmatch(r"DL-RES-[0-9]{3}", study_id):
        raise ValueError(f"invalid study_id {study_id!r}; expected DL-RES-NNN")
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError(f"invalid slug {slug!r}; expected lowercase alphanumeric and hyphens")

    study_dir = root / "studies" / f"{study_id}-{slug}"
    if study_dir.exists():
        raise FileExistsError(f"study directory already exists: {study_dir}")

    template_dir = root / "templates" / "study-template"
    shutil.copytree(template_dir, study_dir)

    replacements = {
        "__STUDY_ID__": study_id,
        "__SLUG__": slug,
        "__TITLE__": title,
        "__DATE__": date_str,
        "__SOURCE_REPO__": source_repo,
    }
    for path in study_dir.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for k, v in replacements.items():
                text = text.replace(k, v)
            path.write_text(text, encoding="utf-8")

    (study_dir / "references.bib").write_text(
        "% Add verified BibTeX references only. Never fabricate DOIs, authors, or arXiv IDs.\n",
        encoding="utf-8",
    )
    (study_dir / "ABSTRACT.md").write_text(
        f"# {title}\n\nReplace with verified abstract prior to review.\n",
        encoding="utf-8",
    )
    (study_dir / "CITATION.cff").write_text(
        "cff-version: 1.2.0\n"
        f'title: "{title}"\n'
        "type: article\n"
        "authors:\n"
        "  - family-names: Raber\n"
        "    given-names: Alex H.\n"
        "    affiliation: Decapod Labs\n"
        '    email: "ahr@decapodlabs.ai"\n'
        f"date-released: {date_str}\n"
        f'repository-code: "{source_repo}"\n'
        'url: "https://github.com/DecapodLabs/research"\n'
        "license: MIT\n",
        encoding="utf-8",
    )
    (study_dir / "AUTHOR_REVIEW_PACKAGE.md").write_text(
        f"# Author Review Package: {study_id}\n\n"
        f"- **Title:** {title}\n"
        "- **Author:** Alex H. Raber, Decapod Labs\n"
        "- **Review Status:** `draft` (not approved for alphaXiv submission)\n"
        "- **Checklist:** Verify formal definitions, proofs, counterexamples, raw artifact provenance, citations, and selective disclosure before authorizing submission.\n",
        encoding="utf-8",
    )
    manifest = {
        "schema_version": "1.0.0",
        "study_id": study_id,
        "slug": slug,
        "kind": kind,
        "title": title,
        "authors": ["Alex H. Raber"],
        "affiliation": "Decapod Labs",
        "version": "0.1.0-draft",
        "status": "draft",
        "peer_reviewed": False,
        "date": date_str,
        "source_repository": source_repo,
        "alphaxiv_url": None,
        "doi": None,
        "files": {},
    }
    (study_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return study_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, dest="study_id", help="Study ID (DL-RES-NNN)")
    parser.add_argument("--slug", required=True, help="URL-safe lowercase slug")
    parser.add_argument(
        "--kind",
        default="empirical_study",
        choices=[
            "foundational_position",
            "empirical_companion",
            "empirical_study",
            "formal_study",
            "portfolio_dossier",
            "protocol",
        ],
    )
    parser.add_argument("--title", required=True)
    parser.add_argument("--source-repo", default="https://github.com/DecapodLabs/research")
    parser.add_argument("--date", default=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))
    args = parser.parse_args(argv)
    created = scaffold_study(ROOT, args.study_id, args.slug, args.kind, args.title, args.source_repo, args.date)
    print(f"Created study package: {created}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
