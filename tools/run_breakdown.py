#!/usr/bin/env python3
"""生成 UI 拆解提示词并调度 writer 或 reviewer。--dry-run 只输出提示词。"""
import argparse
from datetime import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from kitlib import (
    KIT_ROOT, SPEC_ID, add_output_argument, primary_github, read_markdown,
    resolve_output, today, timezone,
)

# 硬规则：Cursor 写作只用 auto 模式，绝不指定 GPT / Claude / 其他命名模型（会烧「其他模型」额度）。
WRITER_MODEL = "auto"
DEFAULT_CODEX_MODEL = "gpt-6.2-sol"
REVIEW_EFFORTS = ("high", "xhigh")


def source_head(src, *forbidden):
    for root in forbidden:
        if src.is_relative_to(root) or root.is_relative_to(src):
            raise ValueError("--src must be a clone outside the wiki and this kit")
    git = ["git", "-C", str(src), "rev-parse"]
    top = subprocess.run([*git, "--show-toplevel"], capture_output=True, text=True)
    if top.returncode or Path(top.stdout.rstrip("\n")).resolve() != src:
        raise ValueError(f"--src must point to the root of a Git clone: {src}")
    head = subprocess.run([*git, "--verify", "HEAD^{commit}"], capture_output=True, text=True)
    if head.returncode:
        raise ValueError(f"source repo has no commit at HEAD: {src}")
    return head.stdout.strip()


def make_prompt(step, values):
    template = KIT_ROOT / "skills/ui-breakdown/prompts" / f"{step}-spec.md"
    lines = template.read_text(encoding="utf-8").splitlines()
    while lines and (lines[0].startswith(("#", ">")) or not lines[0].strip()):
        lines.pop(0)
    prompt = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: str(values[m[1]]), "\n".join(lines))
    return (prompt + "\n\n你就是执行者本人：直接完成任务，不要再调用 codex、cursor-agent、claude 或其他 Agent CLI，"
            "也不要运行本工具包里的 tools/run_breakdown.py。\n")


def verify_output(spec, spec_id, version, commit, expected_round, label):
    fm, _ = read_markdown(spec)
    origin, breakdown = primary_github(fm), fm.get("breakdown")
    if (fm.get("spec_id") != spec_id or fm.get("status") != "draft"
            or type(fm.get("spec_version")) is not int or fm["spec_version"] != version):
        raise ValueError("output must keep the expected spec_id, draft status and spec_version")
    if not origin or origin.get("commit") != commit:
        raise ValueError("output did not record the locked source commit in sources")
    model_field = "reviewer_model" if expected_round else "writer_model"
    if (not isinstance(breakdown, dict) or type(breakdown.get("review_rounds")) is not int
            or breakdown["review_rounds"] != expected_round or breakdown.get(model_field) != label):
        raise ValueError("output did not record the expected round and model")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["write", "review"])
    parser.add_argument("--spec-id", required=True)
    parser.add_argument("--src", required=True, type=Path, help="仓库外的只读克隆根目录")
    parser.add_argument("--repo")
    parser.add_argument("--title")
    parser.add_argument("--license")
    parser.add_argument("--run-url", default="无")
    parser.add_argument("--round", type=int, choices=(1, 2, 3))
    parser.add_argument("--candidate-note", default="（未提供）")
    parser.add_argument("--model")
    parser.add_argument("--effort", choices=REVIEW_EFFORTS, help="仅用于 Codex 审核")
    parser.add_argument("--engine", choices=("cursor", "codex"), help="须符合对应步骤的模型规则")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    add_output_argument(parser)
    args = parser.parse_args()

    OUT_ROOT = resolve_output(args.out)

    if not SPEC_ID.fullmatch(args.spec_id):
        parser.error("--spec-id must be kebab-case")
    engine = "cursor" if args.step == "write" else "codex"
    if args.engine and args.engine != engine:
        parser.error(f"{args.step} must use --engine {engine}")
    if args.step == "write":
        if not all(value and value.strip() for value in (args.repo, args.title, args.license)):
            parser.error("write requires --repo, --title and --license")
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", args.repo):
            parser.error("--repo must use GitHub owner/name")
        if args.effort or args.round is not None:
            parser.error("--effort and --round are only used for review")
        model = args.model or WRITER_MODEL
        if model != WRITER_MODEL:
            parser.error("writer must run in Cursor auto mode only (--model auto); named models are forbidden")
        label = "auto (via cursor-agent)"
    else:
        args.round = args.round or 1
        if any(value is not None for value in (args.repo, args.title, args.license)):
            parser.error("--repo, --title and --license are only used for write")
        model = args.model or os.environ.get("UI_SPEC_CODEX_MODEL", DEFAULT_CODEX_MODEL)
        effort = args.effort or os.environ.get("UI_SPEC_CODEX_EFFORT", REVIEW_EFFORTS[-1])
        if not re.fullmatch(r"gpt-[0-9]+(?:\.[0-9]+)?-sol", model):
            parser.error("review requires a Codex sol model")
        if effort not in REVIEW_EFFORTS:
            parser.error("Codex reasoning effort must be high or xhigh")
        label = f"{model} reasoning={effort} (via codex exec)"

    src = args.src.resolve()
    spec = OUT_ROOT / "specs" / f"{args.spec_id}.md"
    evidence = OUT_ROOT / "evidence" / args.spec_id
    runs = KIT_ROOT / "state/runs"
    lock = None
    try:
        commit = source_head(src, OUT_ROOT, KIT_ROOT)
        if spec.resolve() != spec or evidence.resolve() != evidence:
            raise ValueError("spec and evidence paths must not resolve through symlinks")
        if not args.dry_run:
            if runs.resolve() != runs:
                raise ValueError("state/runs must not resolve through symlinks")
            runs.mkdir(parents=True, exist_ok=True)
            lock_path = runs / f"{args.spec_id}.lock"
            try:
                with lock_path.open("x", encoding="utf-8") as handle:
                    lock = lock_path
                    handle.write(f"pid={os.getpid()} at={datetime.now(timezone()).isoformat()}\n")
            except FileExistsError as exc:
                raise ValueError(f"spec is locked by another run: {lock_path}") from exc
        version = 1
        if args.step == "review" or spec.exists():
            fm, _ = read_markdown(spec)
            version = fm.get("spec_version")
            if type(version) is not int or version < 1:
                raise ValueError("spec_version must be a positive integer")
            if fm.get("spec_id") != args.spec_id or fm.get("status") not in ("draft", "reviewed", "approved"):
                raise ValueError("existing spec needs the matching spec_id and a valid status")
            if args.step == "review":
                origin = primary_github(fm)
                if not origin or origin.get("commit") != commit:
                    raise ValueError("source HEAD does not match the commit recorded in sources")
                if not args.dry_run:
                    breakdown = fm.get("breakdown")
                    rounds = breakdown.get("review_rounds") if isinstance(breakdown, dict) else None
                    if fm.get("status") != "draft" or type(rounds) is not int or args.round != rounds + 1:
                        raise ValueError("live review requires a draft and the next review round")
            elif fm.get("status") in ("reviewed", "approved"):
                version += 1
            elif isinstance(fm.get("breakdown"), dict) and fm["breakdown"].get("review_rounds", 0) != 0:
                raise ValueError("writer cannot reset a draft with recorded review rounds")
        prompt = make_prompt(args.step, {
            "TITLE": args.title, "REPO": args.repo, "COMMIT": commit, "LICENSE": args.license,
            "SRC_DIR": src, "RUN_URL": args.run_url, "KIT_ROOT": KIT_ROOT, "OUT_ROOT": OUT_ROOT,
            "EVIDENCE_DIR": evidence, "EVIDENCE_DIR_REL": evidence.relative_to(OUT_ROOT),
            "SPEC_PATH": spec, "SPEC_VERSION": version, "CANDIDATE_NOTE": args.candidate_note,
            "WRITER_MODEL": label, "REVIEWER_MODEL": label, "ROUND": args.round, "DATE": today(),
        })
        if args.dry_run:
            print(prompt, end="")
            return 0

        dirty = subprocess.run(["git", "-C", str(src), "status", "--porcelain", "--untracked-files=no"],
                               check=True, capture_output=True, text=True)
        if dirty.stdout.strip():
            raise ValueError("tracked source files differ from the locked commit")

        binary = "codex" if engine == "codex" else "cursor-agent"
        override = os.environ.get("CODEX_BIN" if engine == "codex" else "CURSOR_AGENT_BIN")
        executable = shutil.which(override or binary)
        if not executable and not override:
            executable = shutil.which(str(Path.home() / ".local/bin" / binary))
        if not executable:
            raise ValueError(f"{binary} executable not found")
        executable = str(Path(executable).resolve())
        step_name = "write" if args.step == "write" else f"review{args.round}"
        started = datetime.now(timezone())
        run_id = started.strftime("%Y%m%d-%H%M%S-%f")
        log = (args.log or runs / f"{args.spec_id}-{step_name}-{run_id}.log").absolute()
        last_log = log.with_suffix(".last.txt")
        for log_file in (log, last_log):
            target = log_file.resolve()
            if target.is_relative_to(src) or ((log_file.is_relative_to(KIT_ROOT) or target.is_relative_to(KIT_ROOT)
                                              or log_file.is_relative_to(OUT_ROOT) or target.is_relative_to(OUT_ROOT))
                                             and not target.is_relative_to(runs)):
                raise ValueError("log paths must stay under this kit's state/runs and outside the source clone")
            if log_file.is_symlink() or log_file.exists():
                raise ValueError(f"log path already exists: {log_file}")
        evidence.mkdir(parents=True, exist_ok=True)
        log.parent.mkdir(parents=True, exist_ok=True)
        if engine == "codex":
            cmd = [executable, "exec", "-m", model, "-c", f"model_reasoning_effort={effort}",
                   "-s", "workspace-write", "-C", str(OUT_ROOT),
                   "--add-dir", str(KIT_ROOT), "-o", str(last_log), prompt]
        else:
            # 固定工作区 = 本工具包根目录（带 AGENTS.md、.cursor/rules、.cursor/skills）；输出目录和源码作为附加目录。
            cmd = [executable, "-p", "--trust", "--force", "--model", "auto", "--workspace", str(KIT_ROOT),
                   "--add-dir", str(OUT_ROOT), "--add-dir", str(src), "--output-format", "text", prompt]
        previous = spec.read_bytes() if spec.exists() else None
        with log.open("x", encoding="utf-8") as output:
            output.write(f"# {started.isoformat()} engine={engine} model={label} step={step_name}\n")
            output.flush()
            result = subprocess.call(cmd, stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    cwd=str(KIT_ROOT if engine == "cursor" else OUT_ROOT))
            output.write(f"\n# exit={result}\n")
        print(f"{step_name} {args.spec_id} exit={result} log={log}")
        if result == 0:
            verify_output(spec, args.spec_id, version, commit, 0 if args.step == "write" else args.round, label)
            if spec.read_bytes() == previous:
                raise ValueError("agent exited successfully without updating the spec")
        return result if result >= 0 else 128 - result
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    finally:
        if lock:
            lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
