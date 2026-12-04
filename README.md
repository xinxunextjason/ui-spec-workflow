# UI Spec Workflow

一套把优秀开源界面，拆成可复用「UI / 交互规格」的工作流。

每天从 GitHub 收集候选，人只做一件事：留下或扔掉。留下的产品由 AI 按固定模板拆解：令牌、组件、页面、流程、动效都写成可核对的规则，并且**必须写明原文出处**（GitHub 要带仓库链接、锁定提交和许可）。写作用 Cursor 的 auto 模式，再用 Codex 多轮审核，最后用脚本做机械检查。成品写到你指定的输出目录；之后可以自行放进自己的知识库或 Wiki。

本仓库只包含「怎么拆」：方法、模板、规则、技能和工具。不包含任何已拆好的产品规格，也不包含知识库本身。

## 流程

```mermaid
flowchart LR
  A[每日 GitHub 收集] --> B[人：留下或扔掉]
  B --> C[运行产品并截图取证]
  C --> D[Cursor auto 按模板写规格]
  D --> E[Codex 审核至少两轮]
  E --> F[lint 检查]
  F --> G[写入输出目录]
  G --> H[可选：自行放入知识库]
```

1. **收集候选**：`python3 tools/collect_github.py` 做机械预筛，编排 Agent 再语义挑选，每天最多推荐 8 条。
2. **人来决定**：回复「留 1 3，扔 2」即可。没被留下的不拆。
3. **运行并取证**：源码克隆放在工具包外面。能跑就截图并保存无障碍树；网页、桌面、iPhone 也可用可选的取证工具。
4. **写规格**：`cursor-agent --model auto` 按 `SPEC-TEMPLATE.md` 写到输出目录的 `specs/`。每份规格必须带引用源。
5. **审核**：`codex exec` 至少 2 轮、最多 3 轮，每轮新会话。
6. **检查**：`python3 tools/lint_spec.py` 核对结构、出处、证据和标签。
7. **入库（可选）**：检查通过后，把 `output/specs/` 与 `output/evidence/` 里的成品拷进你自己的知识库或 Wiki。

## 使用前需要

- Python 3.10+ 和 PyYAML
- 已登录的 [GitHub CLI](https://cli.github.com/)（`gh`）
- [Cursor Agent CLI](https://cursor.com/)（`cursor-agent`），写作只用 auto 模式
- [Codex CLI](https://github.com/openai/codex)（审核）
- 截图还需要 Node.js 20+，以及本机 Chrome / Chromium
- 可选：`agent-browser`（网页）、`agent-desktop`（桌面 App）、`iphone-use`（iPhone 真机）

日期默认按 `Asia/Taipei`。可用环境变量 `UI_SPEC_TZ` 修改。

## 快速开始

```bash
git clone <本仓库地址>
cd ui-spec-workflow
python3 -m pip install pyyaml
npm --prefix tools ci

# 收集今天的候选池（需已登录 gh）
python3 tools/collect_github.py

# 检查一份已写成的规格（把路径换成你的成品）
python3 tools/lint_spec.py ./output/specs/<id>.md --src ~/ui-spec-src/<name> --out ./output

# 预览写作提示词，不真正调用模型
python3 tools/run_breakdown.py write --spec-id <id> --repo owner/name --title "..." \
  --license MIT --src ~/ui-spec-src/<name> --out ./output --dry-run
```

常用路径都可以改，不必写死：

| 用途 | 配置 | 环境变量 | 默认 |
| --- | --- | --- | --- |
| 成品规格与证据 | `config/output.yaml` 的 `output_root`，或 `--out` | `UI_SPEC_OUT` | `./output` |
| 源码克隆根目录 | `config/output.yaml` 的 `src_root` | `UI_SPEC_SRC` | `~/ui-spec-src` |
| 标签词表 | `config/output.yaml` 的 `taxonomy` | `UI_SPEC_TAXONOMY` | `./config/taxonomy.md` |
| 时区 |  | `UI_SPEC_TZ` | `Asia/Taipei` |

完整流程见 [SKILL.md](SKILL.md)。Cursor 工作区规则见 [AGENTS.md](AGENTS.md)。

## 怎么改标签词表

规格里的风格、类型、平台、来源路径、交互模式，必须使用 `config/taxonomy.md` 里的词。界面风格和产品类型可以按需直接加一行（写上别名和判定要点，不要和已有词重复）。其他维度建议先想清楚再改。改完的词表立刻对检查脚本生效。

## 引用源（硬性要求）

没有原文出处的规格，不能算完成。GitHub 来源必须同时写出：

- 仓库全名（`owner/name`）
- 仓库 URL
- 锁定的 40 位 commit
- SPDX 许可
- 查阅日期

正文「原文引用源 / Sources」要和 frontmatter `sources` 一致。指向源码的定位必须是该提交的永久链接。

## 红线

- 尊重各项目许可。只学设计和交互，**不复制代码、图标、Logo 或品牌素材**。规格里引用代码每段最多 3 行。
- 截图只当作证据，并注明来源与许可。
- 不登录、不付费、不填写真实密钥或账号。
- 写作只用 Cursor `auto`；不要改用命名模型去写。auto 额度用尽时先停下来问维护者，不要自己换成别的工具，也不要打开付费的 on-demand。
- 不要修改 Cursor 或 Codex 的全局配置。

## 本仓库没有放入什么

- 没有已拆好的产品规格，也没有第三方产品截图。那些属于具体项目的派生内容，许可需要逐份核对，因此不随工作流一起发布。
- 没有知识库或 Wiki 骨架。本工具只把成品写到输出目录，知识库怎么组织由你自己决定。

## English

This repository is a **workflow kit** for turning well-designed open-source UIs into reusable, source-cited interaction specs. A daily collector proposes GitHub candidates; a human only keeps or drops them. Cursor CLI in `auto` mode writes each kept product against a fixed template; Codex reviews it for at least two rounds; a linter checks structure, citations, and evidence. Finished specs are written to a configurable output directory (`./output` by default, or `$UI_SPEC_OUT`). You can then copy them into your own knowledge base or wiki.

Writing must use Cursor `auto` only. Every spec must cite its origin (for GitHub: repo, URL, locked 40-character commit, license, access date). Do not copy substantial code, icons, or brand assets. This repo ships the method, template, rules, skills, and tools — not a library of finished product specs.

See the Chinese sections above for prerequisites, commands, path configuration, taxonomy, and red lines.

## License

[MIT](LICENSE)
