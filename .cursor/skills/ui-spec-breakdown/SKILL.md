---
name: ui-spec-breakdown
description: Break one product's UI and interaction down into a design spec that follows SPEC-TEMPLATE.md, with mandatory source citation. Use when asked to capture, write, or self-check a UI/interaction spec into the output directory.
---

# UI / 交互拆解（Cursor 副手版）

只在 **auto 模式**下工作（见 `AGENTS.md` 与 `.cursor/rules/`）。完整流程与提示词在 `SKILL.md`、`skills/ui-breakdown/SKILL.md`、`skills/ui-breakdown/prompts/write-spec.md`；调度器已把具体参数填进提示词，这里是你要遵守的方法骨架。

## 流程

1. **摸清结构**：读 README、包管理文件、路由、主题与样式（CSS 变量 / Tailwind 配置 / SwiftUI Theme）、组件目录、状态管理、动画代码。用 `rg` 定位，记「文件:行号」（对应锁定 commit 的永久链接）。
2. **采集**（能跑起来时）：写截图计划，`node tools/capture.mjs <plan.json>`，`outDir` 指向输出目录 `evidence/<spec_id>/<新子目录>/`；逐张看图并读 `.a11y.yaml`。桌面 App / iPhone 真机 / 线上站点用 `ui-re-kit` 技能补充。失败最多重试 3 次，做不到的写进 §14。
3. **按模板写**：`SPEC-TEMPLATE.md` 逐节写满——令牌（抄值并标证据）、组件（总表要全，关键组件详解）、页面、流程（含失败 / 边界分支）、动效（时长与曲线）、空 / 加载 / 出错态、复用指南。每个 `[O:E-NNN]` 都要在 §1 证据表里。
4. **自查**：`python3 tools/lint_spec.py <out>/specs/<id>.md --src <克隆> --out <out>` 必须通过；再人工抽查证据（路径、行号对得上 commit，截图文件存在）。
5. **交还**：frontmatter `breakdown.writer_model` 写 `auto (via cursor-agent)`（调度器会校验）。不要自己 push，不要自己审核。

## 引用源（必须）

- 正文开头「原文引用源 / Sources」写清出处并与 frontmatter `sources` 一致。
- GitHub：仓库全名、URL、40 位 commit、许可、查阅日期，加若干关键源文件永久链接。
- 线上 / 桌面 / iPhone：来源名称、版本或访问时间、取证方式。

## 不要做

- 不编造；不复制对方代码（只记设计事实：值、结构、意图）。
- 不把方法写进成品规格；不删文件；不 push；不换模型。
