#!/usr/bin/env python3
"""Audit the deposited corpus, then replay and optionally retrieve immutable evidence."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
VERSION = "omnigent-v0.199.0"
RAW = "https://raw.githubusercontent.com/DecapodLabs"
# Logical aliases omit the source client session identifiers. Bind the actual
# observation to its transcript so two otherwise valid records cannot be swapped.
TRANSCRIPTS = {
    "profile_B_omnigent_codex_decapod": "runs/decapod/profile_B_omnigent_codex_decapod.jsonl",
    "profile_C_omnigent_codex_no_decapod": "runs/decapod/profile_C_omnigent_codex_no_decapod.jsonl",
    "profile_B2_omnigent_codex_decapod_approve_for_me": "runs/decapod/profile_B2.jsonl",
    "decapod_trial": "runs/decapod/profile_B_opencode2032.jsonl",
    "profile_D_native_agy_decapod": "runs/decapod/profile_D_agy.log",
    "writer1_omnigent_codex": "runs/memoria/writer1_omnigent_codex.jsonl",
    "reader3_fresh_omnigent_codex_correction": "runs/memoria/reader3_omnigent_codex.jsonl",
}
LOCAL = re.compile(
    r"(?i)file:/{1,3}|(?:^|[\s`({\"'=<>])(?:~[/\\]|[a-z]:[/\\](?:users|documents and settings|temp)[/\\]|"
    r"/(?:users|home|root|tmp|private/tmp|private/var|var/folders)/)|"
    r"(?:\]\(|href=['\"]?|src=['\"]?)/tmp/", re.M)
LINK = re.compile(r"\]\(<?([^\s)>]+)")
HEX = re.compile(r"[0-9a-f]{64}")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def record(data, expected, label):
    check(sha(data) == expected["sha256"] and len(data) == expected["bytes"],
          f"{label}: digest or byte count mismatch")


def digests(node, where):
    if isinstance(node, dict):
        for name, value in node.items():
            if re.search(r"(^|_)sha256(_|$)", name, re.I) and value is not None:
                check(isinstance(value, str) and HEX.fullmatch(value)
                      and not re.fullmatch(r"(.{1,8})\1+", value), f"{where}/{name}: invalid SHA-256")
            digests(value, f"{where}/{name}")
    elif isinstance(node, list):
        for i, child in enumerate(node):
            digests(child, f"{where}/{i}")


def local(root, path):
    target = path.resolve()
    check(root.resolve() in target.parents and target.exists() and not path.is_symlink(),
          f"Missing or external artifact: {path}")
    return target


def audit_document(root, path):
    text = path.read_text(encoding="utf-8")
    # One historical loss disclosure in the frozen paper is a pattern, not a target.
    if path.relative_to(root).as_posix() == "studies/DL-RES-002-authority-is-not-intelligence/Authority_Is_Not_Intelligence.tex":
        text = text.replace(r"Dec 23 ephemeral \code{/tmp/qual-*}", "", 1)
    check(not LOCAL.search(unquote(text)), f"{path}: workstation reference")
    if path.suffix == ".json" and path != root / "registry" / "schema.json":
        digests(json.loads(text), str(path))
    if path.suffix.lower() == ".md":
        for ref in LINK.findall(text):
            url = urlsplit(ref)
            if not url.scheme and not url.netloc and url.path:
                local(root, path.parent / unquote(url.path))


def audit_corpus(root):
    for folder in [root / "docs", root / "studies", root / "templates", root / "registry"]:
        for path in folder.rglob("*"):
            if path.suffix.lower() in {".md", ".json", ".tex", ".bib", ".cff", ".html", ".txt", ".yml", ".yaml"}:
                audit_document(root, path)
    for path in (root / "README.md", root / "CITATION.cff"):
        audit_document(root, path)
    for entry in load(root / "registry/publications.json")["studies"]:
        folder = local(root, root / entry["corpus_path"])
        index = folder / "MANIFEST.json"
        files = load(index)["files"]
        actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*")
                  if p.is_file() and p != index and not any(
                      x.startswith(".") for x in p.relative_to(folder).parts)}
        check(set(files) == actual, f"{index}: file inventory differs: {actual ^ set(files)}")
        for rel, spec in files.items():
            record(local(folder, folder / rel).read_bytes(), spec, rel)
        for version in entry.get("archival_predecessors", []):
            check(sha(local(root, root / version["archive_path"]).read_bytes()) == version["pdf_sha256"],
                  f"{entry['study_id']}: archived PDF mismatch")


def provenance(manifest, originals, bundle):
    by_name = {a["logical_name"]: a for a in originals}
    check(len(originals) == len(by_name) == manifest["archive_records_verified"] == 33, "Archive inventory")
    for item in manifest["artifacts"]:
        name = item["path"]
        origin = by_name[name]
        check(all(item["original"][k] == origin[k] for k in ("bytes", "sha256")), f"Original: {name}")
        record(local(bundle, bundle / name).read_bytes(), item["public"], name)
        check((not item["changes"]) == (item["original"] == item["public"]), f"Provenance: {name}")
        if name.endswith(".json"):
            for pointer in item["changes"]:
                obj = load(bundle / name)
                for key in pointer.lstrip("/").split("/"):
                    obj = obj[int(key)] if isinstance(obj, list) else obj[key]
                check(obj is None, f"Unsanitized: {name}{pointer}")

    bindings = set()
    seen = set()
    for link in manifest["private_transcript_bindings"]:
        raw = link["transcript"]
        check(raw["name"].endswith((".log", ".jsonl")) and raw["sha256"] not in seen,
              "Missing or repeated transcript")
        source = by_name[raw["name"]]
        check(source["category"] == "raw_transcript_log"
              and all(raw[k] == source[k] for k in ("sha256", "bytes")), "Transcript does not match archive")
        expected = TRANSCRIPTS.get(link["record"])
        if link["record"] == "profile_A_native_codex_decapod":
            expected = {"runs/decapod/minimal_results.json": "runs/decapod/profile_A_stdout.log",
                        "runs/decapod/matched_results.json": "runs/decapod/profile_A_matched.log"}.get(link["summary"])
        check(raw["name"] == expected,
              f"Incorrect transcript for {link['record']}")
        seen.add(raw["sha256"])
        bindings.add((link["summary"], link["record"]))
    summaries = {(k, key) for k, rows in manifest["summary_only"].items() for key in rows}
    measured = set()
    for f in (bundle / "runs").glob("*/*.json"):
        for key, row in load(f).items():
            if isinstance(row, dict) and {"elapsed_s", "usage_by_model", "total_cost_usd"} & row.keys():
                measured.add((f.relative_to(bundle).as_posix(), key))
    check(len(bindings) == 9 and len(summaries) == 3 and not summaries & bindings
          and measured == bindings | summaries, "Transcript binding or documented absence required")


def companions(spec, readme):
    expected = {
        ("decapod", "docs/conformance/observed-omnigent-host-qualification-v0.199.md"),
        ("decapod", "docs/book/src/workflows/clean-clone-continuity.md"),
        ("memoria", "docs/benchmarks/issue-212-omnigent-qualification.md"),
    }
    for item in spec["companion_documents"]:
        match = re.fullmatch(re.escape(RAW) + r"/([a-z-]+)/([a-f0-9]{40})/(.+)", item["url"])
        check(match, "Companion document needs a pinned URL")
        repo, commit, path = match.groups()
        check((repo, path) in expected, "Duplicate or unexpected companion document")
        expected.remove((repo, path))
        page = f"https://github.com/DecapodLabs/{repo}/blob/{commit}/{path}"
        check(f"]({page})" in readme, f"README missing {page}")
    check(not expected, "Missing companion document")


def check_sources(first, study, archive, citation):
    sources = {item["url"]: item for item in first["reproduction_sources"]}
    reports = {item["url"] for item in study["recovered_public_repository_artifacts"]}
    a = first["apparatus_versions_cited"]
    for subject in a.values():
        if "report_path" in subject or "reports" in subject:
            repo = subject["repo"].rsplit("/", 1)[-1]
            paths = subject["reports"] if "reports" in subject else [subject["report_path"]]
            for path in paths:
                url = f"{RAW}/{repo}/{subject['report_commit']}/{path}"
                check(url in reports or url in sources, f"Unbound report: {url}")
    original = first["artifacts"]["archival_v1_pdf"]
    expected = first["canonical_corpus_path"] + original["path"]
    pdf = next((url for url in sources if url.endswith("/" + expected)), None)
    check(pdf and f'url: "{pdf}"' in citation, "Missing pinned archival citation")
    check(sources[pdf]["sha256"] == original["sha256"], "Different archival edition")
    base = archive["source_commit_sha"]
    check(first["build_toolchain"]["python_verification_root"] ==
          f"https://github.com/DecapodLabs/accountable-agentic-execution/tree/{base}", "Fixture root")
    check(f"{RAW}/accountable-agentic-execution/{base}/context-pilot/README.md" in sources,
          "Missing context pilot")
    check(len(sources) == 4 and any(url.endswith("/tests/verification_qualification_2703/contracts.v1.json")
          and item["sha256"] == a["decapod_assurance_report"]["contracts_sha256"]
          for url, item in sources.items()), "Missing contract inventory")


def inspect(root):
    audit_corpus(root)
    first = next((root / "studies").glob("DL-RES-001-*"))
    study = next((root / "studies").glob("DL-RES-002-*"))
    foundation = load(first / "REPRODUCIBILITY_MANIFEST.json")
    archive = load(first / "archive/v1/ARCHIVE_MANIFEST.json")
    for row in foundation["artifacts"].values():
        for item in row if isinstance(row, list) else [row]:
            record(local(first, first / item["path"]).read_bytes(), item, item["path"])
    data = load(study / "REPRODUCIBILITY_MANIFEST.json")
    article = data["manuscript_artifacts"]
    for kind in ("tex", "bib", "pdf"):
        path = local(study, study / article[kind + "_path"])
        record(path.read_bytes(), {k: article[kind + "_" + k] for k in ("bytes", "sha256")}, path)
    spec = data["public_reproduction"]
    companions(spec, (root / "README.md").read_text(encoding="utf-8"))
    bundle = study / "reproduction" / VERSION
    check(spec["path"] == bundle.relative_to(study).as_posix(), "Bundle path mismatch")
    guide = f"https://github.com/DecapodLabs/research/blob/{spec['commit']}/{bundle.relative_to(root)}/README.md"
    check(spec["guide"] == guide, "Bundle guide URL mismatch")
    for file, key in [("manifest.json", "manifest_sha256"), ("SHA256SUMS", "checksums_sha256")]:
        check(sha((bundle / file).read_bytes()) == spec[key], f"Unsealed {file}")
    provenance(load(bundle / "manifest.json"), data["recovered_operator_retained_local_archive_receipts"], bundle)
    check_sources(foundation, data, archive, (first / "CITATION.cff").read_text(encoding="utf-8"))
    return bundle, data, archive, foundation


def fetch(url):
    check(re.fullmatch(re.escape(RAW) + r"/[a-z-]+/[a-f0-9]{40}/[a-zA-Z0-9_./-]+", url)
          and ".." not in url, f"Expected a pinned public URL: {url}")
    # No curl configuration, credentials, API token or checkout transport.
    return subprocess.check_output(["curl", "-q", "--fail", "--silent", "--show-error",
                                    "--retry", "2", "--max-time", "45", "--proto", "=https", url])


def download(bundle, study, archive, foundation):
    prefix = f"{RAW}/research/{study['public_reproduction']['commit']}/{bundle.relative_to(ROOT)}"
    manifest = load(bundle / "manifest.json")
    historical = fetch(manifest["source_manifest"])
    check(sha(historical) == manifest["source_manifest_sha256"], "Historical index digest")
    key = "recovered_operator_retained_local_archive_receipts"
    def pairs(rows):
        return sorted((a["bytes"], a["sha256"]) for a in rows)
    prior = json.loads(historical)[key]
    check(pairs(prior) == pairs(study[key]), "Archive differs from original deposit")
    for before, now in zip(prior, study[key]):
        name = re.sub(r"_[a-f0-9]{32}(?=\.jsonl$)", "", before["logical_name"])
        alias = re.sub(r"(opencode2032_probe)-[1-4]\.", r"\1.", now["logical_name"])
        check(name == alias and before["sha256"] == now["sha256"], "Historical identity changed")

    reports = study["recovered_public_repository_artifacts"]
    check(len(reports) == 8 and len(archive["files"]) == archive["file_count"] == 20, "Citation coverage")
    cited = {}
    for row in reports:
        url = f"https://raw.githubusercontent.com/{row['repository']}/{row['pinned_commit_sha']}/{row['path']}"
        check(row["url"] == url, f"Report URL mismatch: {url}")
        cited[url] = row
    for row in archive["files"]:
        url = f"{RAW}/accountable-agentic-execution/{archive['source_commit_sha']}/{row['original_path']}"
        cited[url] = row
    check(len(cited) == 28, "Missing or duplicate citation")
    spec = study["public_reproduction"]
    annotated = {row["url"]: row for row in spec["companion_documents"]}
    check(not cited.keys() & annotated.keys(), "Historical and annotated editions must be distinct")
    cited.update(annotated)
    cited.update({item["url"]: item for item in foundation["reproduction_sources"]})
    check(len(cited) == 35, "Duplicate reproduction source")
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)
        def retrieve(url):
            contents = fetch(url)
            if url in cited:
                record(contents, cited[url], url)
                if url in annotated:
                    check(f"]({spec['guide']})".encode() in contents, f"Missing replay link in {url}")
            else:
                name = url[len(prefix)+1:]
                check((bundle / name).read_bytes() == contents, f"Public bytes differ: {name}")
                dest = fresh / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(contents)
        links = [f"{prefix}/{p.relative_to(bundle)}" for p in bundle.rglob("*") if p.is_file()]
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(retrieve, links + list(cited)))
        print(f"Anonymous readback matched {len(links)} bundle files, {len(cited)} citations and the original index")
        subprocess.run([sys.executable, "replay.py"], cwd=fresh, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Also compare anonymous downloads")
    args = parser.parse_args()
    bundle, study, archive, foundation = inspect(ROOT)
    subprocess.run([sys.executable, "replay.py"], cwd=bundle, check=True)
    if args.download:
        download(bundle, study, archive, foundation)
