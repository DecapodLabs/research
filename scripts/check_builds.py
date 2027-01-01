#!/usr/bin/env python3
"""Check the rendered template and compare clean rebuilds without touching deposits."""
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_study import compile_manuscript, sha256_file, update_registry
from scripts.new_study import scaffold_study


def rebuild(root: Path) -> dict[str, str]:
    for name in ("templates", "registry", "studies"):
        shutil.copytree(ROOT / name, root / name)
    template = scaffold_study(root, "DL-RES-999", "template-test", "formal_study",
                              "Template test", "https://github.com/DecapodLabs/research",
                              "2026-12-31")
    compile_manuscript("tectonic", template / "manuscript.tex")
    hashes = {"template": sha256_file(template / "manuscript.pdf")}
    for tex in sorted((root / "studies").glob("DL-RES-00[12]-*/*.tex")):
        update_registry(root, tex.parent, compile_tex=True)
        hashes[tex.name] = sha256_file(tex.with_suffix(".pdf"))
    if len(hashes) != 3:
        raise ValueError("Expected both registered manuscripts and the rendered template")
    return hashes


def main():
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        first, second = rebuild(Path(a)), rebuild(Path(b))
    if first != second:
        raise ValueError(f"Inconsistent rebuilds: {first} vs {second}")
    for name, digest in first.items():
        print(f"{digest}  {name}")


if __name__ == "__main__":
    main()
