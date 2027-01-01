#!/usr/bin/env python3
"""Check the rendered template and compare clean rebuilds without touching deposits."""
import argparse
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


# Independent Ubuntu builds on PR #10 and its merge. These identify rebuilds only.
REFERENCE = {
    "template": "a35163b180b5af2d263593d60ccc954effdd3886724123f2a400b9cd87ec4d3e",
    "Accountable_Agentic_Engineering.tex": "30485ff51a15f0b868667018f35ace1efeaae73f4cdc2fb3844255a1eda3d19c",
    "Authority_Is_Not_Intelligence.tex": "ea7089373d0e994279b29933fd43a10e1e5e38de451a606a7f45cc709d4e656f"
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", action="store_true",
                        help="Require the Linux x86-64 reference PDF hashes")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        first, second = rebuild(Path(a)), rebuild(Path(b))
    if first != second:
        raise ValueError(f"Inconsistent rebuilds: {first} vs {second}")
    if args.reference and first != REFERENCE:
        raise ValueError(f"Reference PDF mismatch: expected {REFERENCE}, got {first}")
    for name, digest in first.items():
        print(f"{digest}  {name}")


if __name__ == "__main__":
    main()
