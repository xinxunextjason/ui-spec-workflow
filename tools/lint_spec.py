#!/usr/bin/env python3
"""规格机械检查。用法：python3 tools/lint_spec.py <out>/specs/<id>.md [--src <克隆目录>] [--out <输出目录>]"""
import argparse
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

import yaml

from kitlib import (
    KIT_ROOT, CONFIDENCES, GIT_SHA, SPEC_ID, add_output_argument, github_permalink,
    headings, iso_date, load_yaml, markdown_parts, origin_errors, parse_github_blob,
    parse_locator, primary_github, read_markdown, resolve_output, tag_errors, taxonomy,
)

REQUIRED = ("spec_id", "spec_version", "title", "one_liner", "platforms", "source_path", "style_tags",
            "type_tags", "pattern_tags", "tech_stack", "sources", "breakdown", "evidence_dir", "confidence", "status")
EVIDENCE_TYPES = {"code", "screenshot", "a11y", "readme-media", "doc", "demo"}
EVIDENCE_ID = r"E-[0-9]{3,}"
OBSERVED = re.compile(r"\[O:([^\]\n]*)(\]|$)", re.M)
LOCATOR = re.compile(r"([^#]+)#L([1-9][0-9]*)(?:-L?([1-9][0-9]*))?")
METHODS = {"code-read", "runtime-screenshot", "a11y-tree", "official-demo", "readme-media"}
SECRET = re.compile(r"(?<![\w-])(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                    r"|AKIA[A-Z0-9]{16}|xox[baprs]-[A-Za-z0-9-]{12,}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----)")


def contained_path(root, value):
    path = Path(value)
    if not value or not path.parts or path.is_absolute() or ".." in path.parts:
        raise ValueError("expected a relative path without parent traversal")
    path = (root / path).resolve()
    if not path.is_relative_to(root):
        raise ValueError("path resolves outside its evidence root")
    return path


def check_frontmatter(fm, path, errs):
    errs.extend(f"frontmatter missing `{key}`" for key in REQUIRED if key not in fm)
    if fm.get("spec_id") != path.stem or not SPEC_ID.fullmatch(path.stem):
        errs.append("spec_id must be kebab-case and match the filename")
    version = fm.get("spec_version")
    if type(version) is not int or version < 1:
        errs.append("spec_version must be a positive integer")
    errs.extend(tag_errors(fm, taxonomy()))
    for key in ("title", "one_liner"):
        if not isinstance(fm.get(key), str) or not fm[key].strip():
            errs.append(f"{key} must be a nonempty string")
    for key in ("style_tags", "type_tags"):
        if isinstance(fm.get(key), list) and not 1 <= len(fm[key]) <= 3:
            errs.append(f"{key} must have one to three tags")
    if fm.get("platforms") == []:
        errs.append("platforms must contain at least one platform")
    if not isinstance(fm.get("tech_stack"), list) or not all(isinstance(item, str) for item in fm["tech_stack"]):
        errs.append("tech_stack must be a list of strings")
    if fm.get("confidence") not in CONFIDENCES:
        errs.append("confidence must be high|medium|low")
    status = fm.get("status")
    if status not in ("draft", "reviewed", "approved"):
        errs.append("status must be draft|reviewed|approved")
    errs.extend(origin_errors(fm.get("sources")))
    github = primary_github(fm)
    commit = github.get("commit") if github else None
    if commit and not GIT_SHA.fullmatch(str(commit)):
        commit = None
    breakdown = fm.get("breakdown")
    if not isinstance(breakdown, dict):
        errs.append("breakdown must be a mapping")
    else:
        try:
            iso_date(breakdown.get("date"))
        except ValueError as exc:
            errs.append(f"breakdown.date: {exc}")
        rounds = breakdown.get("review_rounds")
        if type(rounds) is not int or not 0 <= rounds <= 3:
            errs.append("breakdown.review_rounds must be an integer from 0 to 3")
        elif status in ("reviewed", "approved") and rounds < 2:
            errs.append(f"{status} spec needs at least two review rounds")
        keys = ("writer_model", "reviewer_model") if type(rounds) is int and rounds else ("writer_model",)
        for key in keys:
            if not isinstance(breakdown.get(key), str) or not breakdown[key].strip():
                errs.append(f"breakdown.{key} must record the model")
        methods = breakdown.get("methods")
        if (not isinstance(methods, list) or not methods
                or any(not isinstance(item, str) or item not in METHODS for item in methods)):
            errs.append("breakdown.methods must list methods from SPEC-TEMPLATE.md")
        if type(breakdown.get("ran_locally")) is not bool:
            errs.append("breakdown.ran_locally must be a boolean")
    evidence_dir = ROOT / "evidence" / path.stem
    if str(fm.get("evidence_dir", "")).rstrip("/") != evidence_dir.relative_to(ROOT).as_posix():
        errs.append(f"evidence_dir must be {evidence_dir.relative_to(ROOT)}/")
    if evidence_dir.resolve() != evidence_dir:
        errs.append("evidence_dir must not resolve through a symlink")
    return commit, evidence_dir, github


def verify_register(reg, commit, evidence_dir, github, src, errs, warns):
    @lru_cache(maxsize=None)
    def source_line_count(file):
        blob = subprocess.run(["git", "-C", src, "cat-file", "blob", f"{commit}:{file}"], capture_output=True)
        if blob.returncode:
            raise ValueError(f"no source file at {commit[:7]}: {file}")
        return len(blob.stdout.split(b"\n")) - (not blob.stdout or blob.stdout.endswith(b"\n"))

    if src and commit:
        top = subprocess.run(["git", "-C", src, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if top.returncode or Path(top.stdout.strip()).resolve() != src:
            errs.append("--src must point to the root of a Git clone")
            src = None
        elif subprocess.run(["git", "-C", src, "cat-file", "-e", f"{commit}^{{commit}}"],
                            capture_output=True).returncode:
            errs.append(f"source commit {commit} not available in --src")
            src = None
    unavailable_dependencies = set()
    for eid, (kind, loc) in reg.items():
        try:
            label, href, _ = parse_locator(loc)
            if kind in ("readme-media", "demo") or (kind == "doc" and (href or loc).startswith(("http:", "https:"))):
                url = urlsplit(href or (label if label and label.startswith("http") else loc))
                if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
                    raise ValueError("expected an HTTP(S) URL without credentials")
                continue
            if kind in ("screenshot", "a11y"):
                file = contained_path(ROOT, loc)
                if not file.is_relative_to(evidence_dir) or not file.is_file():
                    raise ValueError(f"file not found inside evidence_dir: {loc}")
            elif kind in ("code", "doc"):
                label, url, _ = parse_locator(loc)
                file = label or ""
                start = end = None
                blob = parse_github_blob(url) if url else None
                if blob:
                    file, start, end = blob["path"], blob["start"], blob["end"]
                    if commit and blob["commit"] != commit:
                        raise ValueError(f"permalink commit does not match the locked source commit: {loc}")
                    if github and blob["repo"] != github["repo"]:
                        raise ValueError(f"permalink repo does not match sources: {loc}")
                    expected = github_permalink(blob["repo"], blob["commit"], file, start, end)
                    if url != expected:
                        raise ValueError(f"malformed GitHub permalink (use blob/<40-char sha>/path#Lstart-Lend): {loc}")
                    if label:
                        loc_match = LOCATOR.fullmatch(label)
                        if loc_match and loc_match[1] != file:
                            raise ValueError(f"permalink label path does not match URL path: {loc}")
                else:
                    match = LOCATOR.fullmatch(file) if file else None
                    if not match and (kind == "code" or "#" in file):
                        raise ValueError(f"expected source path#L10-L20 or a commit permalink: {loc}")
                    if match:
                        file, start, end = match.groups()
                relative = Path(file)
                if not relative.parts or relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"expected path relative to source root: {file}")
                last = int(end or start) if start else None
                if start and last < int(start):
                    raise ValueError(f"reversed line range: {loc}")
                local_root = relative.parts[0]
                if kind == "doc" and local_root in ("specs", "evidence", "docs"):
                    if url:
                        raise ValueError(f"local output-directory documents must use a relative path, not a permalink: {loc}")
                    local = contained_path(ROOT, file)
                    if not local.is_file():
                        raise ValueError(f"local document not found under the output directory: {file}")
                    count = len(local.read_bytes().splitlines()) if last else None
                elif kind == "doc" and local_root == "node_modules":
                    if url:
                        raise ValueError(f"dependency docs must use a path relative to the clone, not a permalink: {loc}")
                    local = contained_path(src, file) if src else None
                    if src and not local.is_file():
                        unavailable_dependencies.add(file)
                    count = len(local.read_bytes().splitlines()) if last and local and local.is_file() else None
                else:
                    if github and not blob:
                        raise ValueError(f"GitHub source files must use a commit permalink: {loc}")
                    count = source_line_count(file) if src and commit else None
                if last is not None and count is not None and last > count:
                    raise ValueError(f"line {last} exceeds file length: {file}")
        except (OSError, ValueError) as exc:
            errs.append(f"{eid}: {exc}")
    if unavailable_dependencies:
        warns.append(f"{len(unavailable_dependencies)} dependency docs unavailable in --src (install from the lockfile to check)")


def check_body(body, commit, evidence_dir, github, src, errs, warns):
    prose, blocks = markdown_parts(body)
    template, _ = markdown_parts(read_markdown(KIT_ROOT / "SPEC-TEMPLATE.md")[1])
    if list(headings(prose, 2)) != list(headings(template, 2)):
        errs.append("headings must match SPEC-TEMPLATE.md in order, including 原文引用源 / Sources then §0–§15")

    source_section = re.search(r"^## 原文引用源 / Sources\n(.*?)(?=^## |\Z)", prose, re.M | re.S)
    if not source_section:
        errs.append("missing section ## 原文引用源 / Sources")
    elif github:
        section = source_section[1]
        url = github.get("url", "").rstrip("/")
        if url.endswith(".git"):
            url = url[:-4]
        if url not in section or (github.get("commit") and github["commit"] not in section):
            errs.append("原文引用源 must include the GitHub URL and the locked 40-char commit")
        if github.get("license") and github["license"] not in section:
            errs.append("原文引用源 must include the license")

    evidence_section = re.search(r"^## 1\. [^\n]*\n(.*?)(?=^## |\Z)", prose, re.M | re.S)
    reg = {}
    for row in (evidence_section[1].splitlines() if evidence_section else []):
        if not re.match(r"^\|\s*E-", row):
            continue
        match = re.match(rf"^\|\s*({EVIDENCE_ID})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", row)
        if not match:
            errs.append(f"invalid §1 evidence row: {row[:80]}")
            continue
        eid, kind, loc = match.groups()
        if eid in reg:
            errs.append(f"duplicate §1 evidence id {eid}")
            continue
        if kind not in EVIDENCE_TYPES:
            errs.append(f"{eid}: unknown evidence type {kind!r}")
        reg[eid] = (kind, loc.strip("`"))
    marker_text = "\n".join([prose, *(block for lang, block in blocks if lang in ("yaml", "yml", "text"))])
    used_ids = set()
    for value, close in sorted(set(OBSERVED.findall(marker_text))):
        if close and value in {"E-NNN", "E-…", "E-*"}:  # 说明和历史审核记录中的记号示例
            continue
        if not close or not re.fullmatch(rf"{EVIDENCE_ID}(?:[,，]\s*{EVIDENCE_ID})*", value):
            errs.append(f"invalid observation marker [O:{value[:80]}{close}")
            continue
        used_ids.update(re.findall(EVIDENCE_ID, value))
    for eid in sorted(used_ids - reg.keys()):
        errs.append(f"{eid} used in [O:…] but missing from §1 register")
    prose_after_register = re.sub(r"^.*?^## 2\. ", "", prose, count=1, flags=re.M | re.S)
    evidence_references = "\n".join([prose_after_register, *(block for _, block in blocks)])
    unused = sorted(reg.keys() - used_ids - set(re.findall(EVIDENCE_ID, evidence_references)))
    if unused:
        warns.append(f"{len(unused)} evidence ids registered but never cited: {', '.join(unused[:10])}")
    verify_register(reg, commit, evidence_dir, github, src, errs, warns)

    for lang, block in blocks:
        if lang not in ("text", "yaml", "yml") and len(block.strip().splitlines()) > 3:
            errs.append(f"code block in {lang or 'an unlabelled fence'} longer than 3 lines")
        if lang in ("yaml", "yml"):
            try:
                load_yaml(block)
            except (ValueError, yaml.YAMLError) as exc:
                errs.append(f"invalid YAML block: {str(exc).splitlines()[0]}")
    return len(reg)


def bind_output(out):
    global ROOT
    ROOT = Path(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path)
    parser.add_argument("--src", type=Path)
    add_output_argument(parser)
    args = parser.parse_args()
    errs, warns = [], []
    try:
        bind_output(resolve_output(args.out))
        spec = args.spec.expanduser()
        if spec.is_absolute():
            spec = spec.resolve()
        else:
            cwd_candidate = (Path.cwd() / spec).resolve()
            root_candidate = (ROOT / spec).resolve()
            spec = cwd_candidate if cwd_candidate.is_file() or not root_candidate.is_file() else root_candidate
        fm, body = read_markdown(spec)
        commit, evidence_dir, github = check_frontmatter(fm, spec, errs)
        count = check_body(body, commit, evidence_dir, github, args.src.resolve() if args.src else None, errs, warns)
        if SECRET.search(spec.read_text(encoding="utf-8")):
            errs.append("possible secret in spec")
    except (OSError, ValueError) as exc:
        print("ERROR", exc)
        return 1
    for message in errs:
        print("ERROR", message)
    for message in warns:
        print("WARN ", message)
    result = "FAIL" if errs else "PASS"
    print(f"markers: observed={body.count('[O:')} inferred={body.count('[I]')} unknown={body.count('[?]')}; "
          f"evidence ids={count}; {result}")
    return int(bool(errs))


if __name__ == "__main__":
    sys.exit(main())
