#!/usr/bin/env python3
"""Compile (optional), hash, seal MANIFEST.json, and register a study in DecapodLabs/research."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import tempfile
import pathlib
import re
import shutil
import subprocess
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_corpus import sha256_file, validate_corpus


def count_pdf_pages(pdf_path: pathlib.Path) -> int | None:
    """Deterministic PDF page counter supporting both plain and FlateDecode /ObjStm PDFs."""
    for tool, pattern in (
        (["pdfinfo", str(pdf_path)], r"Pages:\s+(\d+)"),
    ):
        if shutil.which(tool[0]):
            try:
                out = subprocess.check_output(tool, stderr=subprocess.DEVNULL, text=True)
                m = re.search(pattern, out)
                if m:
                    return int(m.group(1))
            except Exception:
                pass
    raw = pdf_path.read_bytes()
    # Direct /Count N on a /Pages tree dictionary is authoritative when uncompressed;
    # also scan FlateDecode streams (e.g. PDF 1.5+ /ObjStm from xdvipdfmx/Tectonic).
    chunks = [raw]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.DOTALL):
        try:
            chunks.append(zlib.decompress(m.group(1)))
        except Exception:
            pass
    combined = b"\n".join(chunks)
    counts = [int(n) for n in re.findall(rb"/Type\s*/Pages\b[^>]{0,200}/Count\s+(\d+)", combined)]
    counts += [int(n) for n in re.findall(rb"/Count\s+(\d+)[^>]{0,200}/Type\s*/Pages\b", combined)]
    if counts:
        return max(counts)
    matches = re.findall(rb"/Type\s*/Page\b(?!s)", combined)
    return len(matches) if matches else None


def check_tex_log(log: str) -> None:
    warning = re.search(
        r"(?:Citation|Reference) [^\n]*undefined|undefined (?:references|citations)|"
        r"didn.t find a database entry|multiply defined labels", log, re.I)
    if warning:
        raise ValueError(f"Unresolved LaTeX citation or reference: {warning.group()}")


def check_bibtex_log(log: str) -> None:
    # Tectonic can exit successfully even when BibTeX reports an error.
    if re.search(r"\b[1-9]\d* error messages?\b|I didn't find a database entry", log, re.I):
        raise ValueError("BibTeX failed or could not resolve a citation")


def compile_manuscript(tectonic: str, source: pathlib.Path) -> None:
    env = os.environ.copy()
    env.setdefault("SOURCE_DATE_EPOCH", "1798675200")
    with tempfile.TemporaryDirectory(dir=source.parent) as dest:
        subprocess.run([tectonic, "--keep-logs", "--outdir", dest, source.name],
                       cwd=source.parent, env=env, check=True)
        work = pathlib.Path(dest)
        check_tex_log((work / source.with_suffix(".log").name).read_text(errors="replace"))
        bib_log = work / source.with_suffix(".blg").name
        if bib_log.exists():
            check_bibtex_log(bib_log.read_text(errors="replace"))
        pdf = source.with_suffix(".pdf")
        (work / pdf.name).replace(pdf)


def write_json(path: pathlib.Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def update_registry(root: pathlib.Path, folder: pathlib.Path, compile_tex: bool) -> dict:
    """Validate a staged corpus before publishing the registry by atomic rename."""
    rel = folder.resolve().relative_to(root.resolve())
    if len(rel.parts) != 2 or rel.parts[0] != "studies":
        raise ValueError("Expected a study directly under studies/")
    registry = pathlib.Path("registry/publications.json")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = pathlib.Path(tmp)
        for name in ("registry", "studies"):
            shutil.copytree(root / name, stage / name, symlinks=True)
        if any(path.is_symlink() for path in stage.rglob("*")):
            raise ValueError("Registry updates require regular corpus files")
        data = json.loads((stage / registry).read_bytes())
        matches = [s for s in data["studies"] if s["corpus_path"].rstrip("/") == rel.as_posix()]
        if len(matches) != 1:
            raise ValueError("Expected exactly one registered study")
        art = matches[0]["artifacts"]
        pdf = pathlib.Path(art.get("pdf_path") or "")
        if pdf.parent != rel or pdf.suffix != ".pdf" or (stage / pdf).is_symlink():
            raise ValueError("Expected a registered PDF inside the study")
        work = stage / rel
        if compile_tex:
            if [p.stem for p in work.glob("*.tex")] != [pdf.stem]:
                raise ValueError("Expected one manuscript matching the registered PDF")
            compile_manuscript("tectonic", work / pdf.with_suffix(".tex").name)
        pages = count_pdf_pages(stage / pdf)
        if not pages:
            raise ValueError("Cannot determine PDF page count")
        digest = sha256_file(stage / pdf)
        size = (stage / pdf).stat().st_size
        art.update(pdf_sha256=digest, pdf_pages=pages)
        outputs = [pdf] if compile_tex else []
        index = rel / "REPRODUCIBILITY_MANIFEST.json"
        if (stage / index).is_file():
            spec = json.loads((stage / index).read_bytes())
            if "canonical_pdf" in spec.get("artifacts", {}):
                spec["artifacts"]["canonical_pdf"].update(bytes=size, sha256=digest, pages=pages)
            elif "manuscript_artifacts" in spec:
                spec["manuscript_artifacts"].update(pdf_bytes=size, pdf_sha256=digest, pdf_page_count=pages)
            write_json(stage / index, spec)
            outputs.append(index)
        manifest = seal_study_manifest(work)
        data["updated_at_utc"] = manifest["sealed_at_utc"]
        write_json(stage / registry, data)
        ok, errors, _ = validate_corpus(stage)
        if not ok:
            raise ValueError("\n".join(errors))
        outputs.extend([rel / "MANIFEST.json", registry])
        backups = {}
        try:
            for path in outputs:
                target = root / path
                backups[target] = target.read_bytes() if target.exists() else None
                (stage / path).replace(target)
        except OSError:
            for target, previous in backups.items():
                if previous is None:
                    target.unlink(missing_ok=True)
                else:
                    target.write_bytes(previous)
            raise
        return manifest


def seal_study_manifest(study_dir: pathlib.Path, compile_tex: bool = False) -> dict:
    """Optionally compile .tex via tectonic and write deterministic SHA-256 MANIFEST.json."""
    if not study_dir.is_dir():
        raise FileNotFoundError(f"study directory not found: {study_dir}")

    if compile_tex:
        tex_files = sorted(study_dir.glob("*.tex"))
        if not tex_files:
            raise FileNotFoundError(f"no top-level .tex file in {study_dir}")
        tectonic = shutil.which("tectonic")
        if not tectonic:
            raise RuntimeError("tectonic binary not found in PATH; install via `brew install tectonic`")
        compile_manuscript(tectonic, tex_files[0])

    manifest_path = study_dir / "MANIFEST.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {"schema_version": "1.0.0"}

    files_index: dict[str, dict[str, object]] = {}
    for p in sorted(study_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(study_dir).as_posix()
        if rel == "MANIFEST.json" or rel.startswith(".") or "/." in rel:
            continue
        entry: dict[str, object] = {
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
        if p.suffix.lower() == ".pdf":
            pages = count_pdf_pages(p)
            if pages is not None:
                entry["pages"] = pages
        files_index[rel] = entry

    manifest["files"] = files_index
    manifest["sealed_at_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study_dir", help="Path to study directory under studies/")
    parser.add_argument("--compile", action="store_true", help="Compile top-level .tex via tectonic first")
    parser.add_argument("--validate", action="store_true", help="Run validate_corpus after sealing MANIFEST.json")
    parser.add_argument("--update-registry", action="store_true", help="Validate and publish the PDF metadata and study inventory together")
    args = parser.parse_args(argv)

    sdir = pathlib.Path(args.study_dir)
    if not sdir.is_absolute():
        sdir = (ROOT / sdir).resolve()

    manifest = (update_registry(ROOT, sdir, args.compile) if args.update_registry
                else seal_study_manifest(sdir, compile_tex=args.compile))
    print(json.dumps({"sealed": str(sdir), "file_count": len(manifest["files"])}))

    if args.validate:
        ok, errors, summary = validate_corpus(ROOT)
        print(json.dumps(summary))
        if not ok:
            for e in errors:
                print(f"ERROR: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
