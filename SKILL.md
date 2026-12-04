---
name: ui-spec-breakdown
description: >-
  use this when collecting GitHub UI candidates, breaking down a product's UI
  and interaction into a design spec, reviewing that spec with Codex, or
  writing a finished, source-cited spec into a configurable output directory
---

# UI / interaction spec breakdown

You produce finished UI and interaction specs and write them to a configurable output directory. How to break a product down lives in this kit. A knowledge base or wiki, if you use one, is separate: copy finished specs there yourself.

## Where this runs

- This kit: the repository root (run commands from here).
- Output directory: `./output` by default. Override with `--out` or `UI_SPEC_OUT`. Specs go to `<out>/specs/`, evidence to `<out>/evidence/`.
- Source clones: `$UI_SPEC_SRC/<name>` (default `~/ui-spec-src/<name>`). Never put source code inside this kit or the output directory.
- If you use a GUI: never take the user's mouse. Enable a labeled cursor overlay with your name first.

## Flow

1. **Collect candidates.** Run `python3 tools/collect_github.py`. Judge the pool, write at most 8 entries to `candidates/YYYY-MM-DD.md`, update `state/candidates.json`, and ask the maintainer 留 / 扔. Do not break down anything that has not been kept.
2. **Run the app and capture.** Clone outside the kit and the output directory. If it can run, start it and capture screenshots plus accessibility trees with `node tools/capture.mjs <plan.json>`. Set `outDir` to an absolute path under `<out>/evidence/<spec_id>/`.
3. **Write the spec.** Drive cursor-agent through the kit:

   `python3 tools/run_breakdown.py write --spec-id <id> --repo owner/name --title "..." --license MIT --src <clone> --out ./output`

   Writer model: Cursor `auto` only (`cursor-agent --model auto`); never a named GPT/Claude/other model. Follow `SPEC-TEMPLATE.md`. Every spec must cite its original source (for GitHub: repo name, URL, locked 40-character commit, license, access date). Mark unknown facts as unknown; do not invent.
4. **Review.** Use `codex exec` through the kit, one new session per round:

   `python3 tools/run_breakdown.py review --spec-id <id> --src <clone> --out ./output --round N --model gpt-6.2-sol --effort xhigh`

   Set model and effort on that command only. Never change the global Codex config. At least two rounds; run a third if round 2 still has serious issues or more than 10 edits.
5. **Lint.** After writing and after each review:

   `python3 tools/lint_spec.py ./output/specs/<id>.md --src <clone> --out ./output`
6. **Optional: publish into your own knowledge base.** When lint passes and serious issues are gone, set `status: reviewed`. The kit stops at the output directory. If you keep a wiki or other knowledge base, copy or publish the finished spec and evidence there yourself.

## Source citation

A spec without an original source citation is not finished. Locators that point at source code must be permalinks to the locked commit.

## Red lines

- Do not break down a product the maintainer has not kept.
- Do not copy large stretches of code, icons, logos, or brand assets. Code quotes in a spec are at most three lines.
- Do not log in, pay, or fill real API keys.
- Do not change Codex global config or model routing.
