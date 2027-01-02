#!/usr/bin/env python3
"""Fail-closed deterministic validator for DecapodLabs/research corpus and registry."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ALLOWED_STATUSES = {
    "draft",
    "portfolio_formalized",
    "planned_not_executed",
    "ready_for_author_review",
    "reviewed",
    "submitted",
    "published",
    "revised",
    "withdrawn",
}
ALLOWED_KINDS = {
    "foundational_position",
    "empirical_companion",
    "empirical_study",
    "formal_study",
    "portfolio_dossier",
    "protocol",
}

# Public-corpus hygiene guardrails: secret tokens, private repositories,
# local workstation paths, and placeholder publication identifiers.
FORBIDDEN_PUBLIC_PATTERNS = [
    (re.compile(r"\b(?:ghp_|gho_|rk_live_|sk_live_|sb_secret_)[A-Za-z0-9_]+\b"), "secret_token_leak"),
    (re.compile(r"\b10\.1234/|\b10\.0000/|TBD_DOI|PLACEHOLDER_DOI", re.I), "placeholder_doi"),
    (re.compile(r"alphaxiv\.org/abs/(?:0000|XXXX|placeholder|tbd)", re.I), "placeholder_alphaxiv_url"),
    (re.compile(r"PRIVATE_INTERNAL_ONLY|DO_NOT_PUBLISH_PUBLICLY"), "internal_only_marker"),
    (re.compile(r"\bpropodus\b", re.I), "private_repository_reference"),
    (
        re.compile(r"(?:/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|/private/var/folders/)"),
        "workstation_path_leak",
    ),
]


# Frozen historical nested archives retained verbatim to preserve sealed archive SHA-256s;
# any NEW recursive archive/<ver>/archive/ directory is rejected fail-closed.
LEGACY_NESTED_ARCHIVE_DIRS = frozenset({
    "studies/DL-RES-007-context-preserving-composition/archive/v0.2/archive",
    "studies/DL-RES-007-context-preserving-composition/archive/v0.3/archive",
    "studies/DL-RES-007-context-preserving-composition/archive/v0.3/archive/v0.2/archive",
})


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_text_hygiene(label: str, text: str, errors: list[str], allow_em_dash: bool = False) -> None:
    if not allow_em_dash and "\u2014" in text:
        errors.append(f"{label}: contains forbidden U+2014 em-dash")
    for pat, code in FORBIDDEN_PUBLIC_PATTERNS:
        if pat.search(text):
            errors.append(f"{label}: selective disclosure violation ({code})")


def check_active_sources(root: pathlib.Path, errors: list[str]) -> None:
    from scripts.verify_reproduction import digests

    for path in sorted((root / "studies").rglob("*")):
        rel_parts = path.relative_to(root / "studies").parts
        if not path.is_file() or "archive" in rel_parts or "__pycache__" in rel_parts:
            continue
        if path.name.upper().startswith("AI_DISCLOSURE"):
            errors.append(f"Unexpected disclosure file: {path}")
        if path.suffix.lower() not in {".json", ".cff", ".md", ".bib", ".tex", ".txt", ".py"}:
            continue
        text = path.read_text(encoding="utf-8")
        rel_label = path.relative_to(root).as_posix()
        check_text_hygiene(rel_label, text, errors, allow_em_dash=(path.suffix.lower() == ".tex"))
        if path.suffix.lower() == ".py":
            continue
        if path.name == "REPRODUCIBILITY_MANIFEST.json":
            try:
                digests(json.loads(text), str(path))
            except ValueError as error:
                errors.append(str(error))
        emails = re.findall(r"[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
        if any(email != "ahr@decapodlabs.ai" for email in emails) or (
            path.name == "CITATION.cff" and not re.search(
                r"""(?m)^\s*email:\s*["']?ahr@decapodlabs\.ai["']?\s*$""", text)
        ):
            errors.append(f"{path}: expected the canonical research contact")


def validate_corpus(root: pathlib.Path = ROOT) -> tuple[bool, list[str], dict]:
    errors: list[str] = []
    reg_path = root / "registry" / "publications.json"
    if not reg_path.is_file():
        return False, [f"missing registry file: {reg_path}"], {}

    raw_reg = reg_path.read_text(encoding="utf-8")
    check_text_hygiene("registry/publications.json", raw_reg, errors)
    try:
        reg = json.loads(raw_reg)
    except Exception as exc:
        return False, [f"registry/publications.json invalid JSON: {exc}"], {}

    if reg.get("schema_version") != "1.0.0":
        errors.append("registry/publications.json: schema_version must be '1.0.0'")
    if reg.get("repository") != "https://github.com/DecapodLabs/research":
        errors.append("registry/publications.json: repository must be 'https://github.com/DecapodLabs/research'")

    studies = reg.get("studies")
    if not isinstance(studies, list) or len(studies) == 0:
        errors.append("registry/publications.json: studies must be a non-empty array")
        return False, errors, {}

    check_active_sources(root, errors)
    seen_ids: set[str] = set()
    verified_pdfs = 0
    verified_manifests = 0

    for study in studies:
        sid = study.get("study_id", "<missing>")
        if not re.fullmatch(r"DL-RES-[0-9]{3}", str(sid)):
            errors.append(f"{sid}: invalid study_id format")
        if sid in seen_ids:
            errors.append(f"{sid}: duplicate study_id")
        seen_ids.add(sid)

        kind = study.get("kind")
        if kind not in ALLOWED_KINDS:
            errors.append(f"{sid}: invalid kind {kind!r}")

        status = study.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"{sid}: invalid status {status!r}")

        if study.get("peer_reviewed") is not False:
            errors.append(f"{sid}: peer_reviewed must stay false unless independently peer-reviewed venue acceptance is verified")

        alphaxiv_url = study.get("alphaxiv_url")
        if status in {"published", "submitted", "revised"}:
            if not isinstance(alphaxiv_url, str) or not alphaxiv_url.startswith("https://www.alphaxiv.org/"):
                errors.append(f"{sid}: status '{status}' requires verified https://www.alphaxiv.org/ URL")
            if not study.get("alphaxiv_receipt_id"):
                errors.append(f"{sid}: status '{status}' requires alphaxiv_receipt_id")
        else:
            if alphaxiv_url is not None:
                errors.append(f"{sid}: status '{status}' must keep alphaxiv_url=null until actually submitted/published")

        doi = study.get("doi")
        if doi is not None and not re.fullmatch(r"10\.[0-9]{4,9}/[-._;()/:A-Za-z0-9]+", str(doi)):
            errors.append(f"{sid}: malformed DOI {doi!r}")

        cpath = study.get("corpus_path")
        if not isinstance(cpath, str) or not (root / cpath).is_dir():
            errors.append(f"{sid}: missing corpus_path directory {cpath!r}")
            continue

        artifacts = study.get("artifacts") or {}
        pdf_rel = artifacts.get("pdf_path")
        if pdf_rel:
            pdf_file = root / pdf_rel
            if not pdf_file.is_file() or pdf_file.stat().st_size == 0:
                errors.append(f"{sid}: missing or empty PDF {pdf_rel}")
            else:
                header = pdf_file.read_bytes()[:5]
                if header != b"%PDF-":
                    errors.append(f"{sid}: {pdf_rel} does not begin with %PDF- magic header")
                expected_sha = artifacts.get("pdf_sha256")
                actual_sha = sha256_file(pdf_file)
                if not expected_sha or expected_sha != actual_sha:
                    errors.append(f"{sid}: PDF sha256 mismatch for {pdf_rel}: expected {expected_sha}, got {actual_sha}")
                else:
                    verified_pdfs += 1

        manifest_rel = artifacts.get("manifest_path")
        if manifest_rel:
            mfile = root / manifest_rel
            if not mfile.is_file():
                errors.append(f"{sid}: missing manifest {manifest_rel}")
            else:
                mtxt = mfile.read_text(encoding="utf-8")
                try:
                    mdata = json.loads(mtxt)
                except Exception as exc:
                    errors.append(f"{sid}: invalid manifest JSON ({exc})")
                    mdata = {}
                files_map = mdata.get("files") or {}
                for rel_item, expected in files_map.items():
                    target = (mfile.parent / rel_item).resolve()
                    if not target.is_file():
                        errors.append(f"{sid}: manifest listed missing file {rel_item}")
                    else:
                        exp_hash = expected.get("sha256") if isinstance(expected, dict) else expected
                        if exp_hash and sha256_file(target) != exp_hash:
                            errors.append(f"{sid}: manifest sha256 mismatch for {rel_item}")
                if files_map:
                    listed_norm = {pathlib.PurePosixPath(k).as_posix() for k in files_map}
                    for candidate in sorted(mfile.parent.rglob("*")):
                        if not candidate.is_file() or candidate == mfile:
                            continue
                        rel_parts = candidate.relative_to(mfile.parent).parts
                        if (
                            any(part.startswith(".") for part in rel_parts)
                            or "archive" in rel_parts
                            or "__pycache__" in rel_parts
                        ):
                            continue
                        rel_posix = candidate.relative_to(mfile.parent).as_posix()
                        if rel_posix not in listed_norm:
                            errors.append(f"{sid}: unsealed file missing from MANIFEST.json: {rel_posix}")
                verified_manifests += 1

        for key in ("tex_path", "bib_path", "reproducibility_manifest_path", "citation_cff_path", "author_review_path"):
            rel = artifacts.get(key)
            if rel:
                f = root / rel
                if not f.is_file() or f.stat().st_size == 0:
                    errors.append(f"{sid}: missing or empty artifact {key}={rel}")

        for arch in study.get("archival_predecessors") or []:
            ap = arch.get("archive_path")
            if not ap:
                continue
            arch_file = root / ap
            try:
                resolved = arch_file.resolve()
                in_root = root.resolve() in resolved.parents
            except OSError:
                in_root = False
            if not in_root or arch_file.is_symlink() or not arch_file.is_file():
                errors.append(
                    f"{sid}: archival predecessor path must be a regular file inside corpus: {ap}"
                )
                continue
            if arch_file.suffix.lower() == ".pdf":
                if arch_file.stat().st_size == 0 or arch_file.read_bytes()[:5] != b"%PDF-":
                    errors.append(f"{sid}: archival predecessor PDF invalid or missing %PDF- header: {ap}")
                    continue
            expected_arch_sha = arch.get("pdf_sha256")
            if expected_arch_sha is not None:
                actual_arch_sha = sha256_file(arch_file)
                if actual_arch_sha != expected_arch_sha:
                    errors.append(
                        f"{sid}: archival predecessor sha256 mismatch for {ap}: expected {expected_arch_sha}, got {actual_arch_sha}"
                    )

        archive_dir = root / cpath / "archive"
        if archive_dir.is_dir():
            for nested in sorted(archive_dir.rglob("archive")):
                if nested.is_dir():
                    rel_nested = nested.relative_to(root).as_posix()
                    if rel_nested not in LEGACY_NESTED_ARCHIVE_DIRS:
                        errors.append(
                            f"{sid}: forbidden recursive archive nesting detected at {rel_nested}"
                        )

    summary = {
        "scope": "decapodlabs_research_corpus",
        "studies": len(studies),
        "verified_pdfs": verified_pdfs,
        "verified_manifests": verified_manifests,
        "errors": len(errors),
    }
    return len(errors) == 0, errors, summary


def main() -> int:
    ok, errors, summary = validate_corpus(ROOT)
    print(json.dumps(summary))
    if not ok:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
