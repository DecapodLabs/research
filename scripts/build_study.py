#!/usr/bin/env python3
"""Compile (optional), hash, seal MANIFEST.json, and register a study in DecapodLabs/research."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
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
        subprocess.run([tectonic, str(tex_files[0])], cwd=str(study_dir), check=True)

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
    args = parser.parse_args(argv)

    sdir = pathlib.Path(args.study_dir)
    if not sdir.is_absolute():
        sdir = (ROOT / sdir).resolve()

    manifest = seal_study_manifest(sdir, compile_tex=args.compile)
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
