---
name: ui-breakdown
description: >-
  use this when a GitHub candidate has been kept by the maintainer and needs a
  full UI visual + interaction breakdown: clone read-only outside this kit and
  the output directory, pin the commit, run the app or demo where feasible,
  capture screenshots and accessibility trees with tools/capture.mjs, drive
  cursor-agent in auto mode to fill SPEC-TEMPLATE.md into <out>/specs/<spec_id>.md,
  then run 2-3 fresh-context review rounds with Codex CLI and lint. Never copy
  large code, icons or brand assets.
---

# 拆解 Skill（ui-breakdown）

把一个「留下」的开源仓库拆成一份规格，写入输出目录的 `specs/<spec_id>.md` + 证据 `evidence/<spec_id>/`。拆解方法在本工具包。成品可以再由维护者自行放进自己的知识库。

**工作根目录**：本工具包根（`SPEC-TEMPLATE.md` 所在目录）。命令在这里运行，并用 `--out` 指向输出目录。
**你（编排 Agent）是导演，不亲自写规格**：写作和审核都交给下面的模型规则，你负责准备环境、发提示词、检查结果、记账。

## 0. 前提

- 只处理 `state/candidates.json` 里 `decision: kept` 且 `breakdown_status` 为 `none` / `queued` 的仓库。
- 一次只拆 1～4 个；同一个规格同一时间只能有一个 Agent 在写。
- 源码克隆放在 `$UI_SPEC_SRC/<name>`（默认 `~/ui-spec-src/<name>`），永远不要放进工具包或输出目录。操作图形界面时，不要抢使用者的鼠标；先打开带自己名字的光标浮层。

## 1. 模型规则

| 角色 | 默认模型 | 要求 |
| --- | --- | --- |
| 写作 writer | Cursor `auto`（`cursor-agent --model auto`） | **只准 auto**，绝不指定 GPT / Claude / 其他命名模型（命名模型会消耗 Cursor「其他模型」额度） |
| 审核 reviewer | Codex CLI：`codex exec -m gpt-6.2-sol -c model_reasoning_effort=xhigh`（用当时 Codex 提供的最新 sol 模型） | effort 只能 high 或 xhigh；至少 2 轮、最多 3 轮；每轮全新会话 |

- 写作经 cursor-agent：`cursor-agent -p --trust --force --model auto --workspace <本工具包根> --add-dir <输出目录> --add-dir <源码目录> "<提示词>"`（工作区 = 本工具包根，里面有 AGENTS.md、`.cursor/rules`、`.cursor/skills`）。
- 审核经 Codex CLI：`codex exec -m <sol 模型> -c model_reasoning_effort=xhigh -s workspace-write -C <输出目录> "<审核提示词>"`。模型和 effort 由本次命令传入，网络权限沿用运行环境。
- `tools/run_breakdown.py` 固定用 cursor-agent 写作、Codex CLI 审核。写作固定 auto（`--model` 只接受 `auto`）；审核用 `--model` 传 Codex 型号，用 `--effort high|xhigh` 选择 effort。
- 审核不准降到小模型或 low/medium effort 来省时间；写作不准换成任何非 auto 的模型。
- auto 额度也用完时，先停下问维护者，不要自行换成别的模型或 Codex 写作；也不要打开 on-demand。

## 2. 准备

1. 读候选卡（`candidates/<日期>.md` 对应条目）和仓库 README、LICENSE。
   - 许可不明（NOASSERTION / 无 LICENSE / 自定义限制）→ 只读公开 README 和截图，规格里写清限制；有商用限制的在 `license_notes` 写明。
2. `git clone --depth 1` 到源码目录，记下 commit（`git rev-parse HEAD`）。
3. 能跑就跑（不需要登录、不需要付费、不需要真实密钥的前提下）。规格进入审核前，确认源码克隆仍指向锁定的 commit，且源码文件没有本地改动。
   - Node 项目：按 lockfile 用对应包管理器装依赖（`pnpm install --frozen-lockfile` 等），用开发服务器起在一个固定端口。
   - 有官方在线演示：可以直接截官方演示（只读浏览，不登录）。
   - 原生 App（SwiftUI/Android）：本机有对应 SDK、模拟器和构建配置时可本地运行。条件不齐就读代码、链接 README 官方截图，并在规格记录缺口。
   - 跑起来要钱、要账号、要大资源（>4GB 内存、GPU）→ 不跑，规格里如实写。
4. 准备候选说明一句话（为什么留下），传给 writer。

## 3. 截图计划（`tools/capture.mjs` 的输入）

```json
{
  "baseUrl": "http://localhost:5301",
  "outDir": "evidence/<spec_id>",
  "format": "jpg",
  "viewports": [
    { "name": "1440", "width": 1440, "height": 900 },
    { "name": "390", "width": 390, "height": 844, "mobile": true, "dpr": 2 }
  ],
  "schemes": ["light", "dark"],
  "settle": 800,
  "pages": [
    { "id": "01-dashboard", "path": "/" },
    { "id": "02-cmdk", "path": "/", "actions": [{ "press": "Control+k", "wait": 400 }] },
    { "id": "03-users", "path": "/users", "fullPage": true, "viewports": ["1440"] }
  ]
}
```

- 在本工具包运行 `node tools/capture.mjs <plan.json>`。`outDir` 请写成输出目录下的绝对路径（`<out>/evidence/<spec_id>/…`）。含 `path` 的图位各用一个新上下文，省略 `path` 则接续上一个成功图位。首张从 `baseUrl` 开始，失败后用显式 `path` 重新建立上下文。导航默认等到 `domcontentloaded`，可用 `waitUntil` 覆盖。
- 每个图位产出 `<id>-<视口>-<明暗>.jpg`（也可选 PNG）、同名 `.a11y.yaml` 和本次 `manifest.json`。采集失败时清单记录失败阶段，命令返回非零。有意采集 HTTP 错误页时用 `expectedStatus` 声明最后一次显式导航的预期状态。重跑和补拍一律使用新的 `outDir` 子目录。
- 动作支持 `click` / `hover`（CSS 或 Playwright 选择器）、`press`（按键）、`type`、`mouse`（[x,y]）、`goto`、`localStorage`（预置字符串键值）与 `wait`（毫秒）。
- 依赖：`npm --prefix tools ci`（按锁文件装 playwright-core），本机 Chrome/Chromium（`CHROME_PATH` 可指定）。
- 体积：默认 jpg 质量 82；每个产品控制在 60 张以内、总大小 15MB 以内。

## 4. 写作（1 次）

```bash
python3 tools/run_breakdown.py write --spec-id <id> --repo owner/name --title "<名>" --out ./output \
  --license <SPDX> --src <克隆目录> --run-url "<地址或无>" --candidate-note "<一句话>"
```

writer 会自己写截图计划、跑截图、看图、读代码、按模板写满规格。完成后你检查：

- 文件存在、frontmatter 能被 YAML 解析、「原文引用源 / Sources」和 §0～§15 都在；`sources` 列表必须写清原文出处（GitHub：仓库全名、链接、40 位提交、许可、查阅日期）。
- `python3 tools/lint_spec.py ./output/specs/<id>.md --src <克隆目录> --out ./output` 通过。没有有效出处、或源码定位不是该提交的永久链接，检查会失败。再人工抽查代码引用及采集内容。补拆原有产品时，已审核规格的 `spec_version` 递增。
- 标签以 `config/taxonomy.md` 为准。界面风格或产品类型没有合适的旧词时，先在词表对应表里追加一行（别名 + 判定要点，避免近义重复），再用新词。其他维度不要自行加词，除非维护者同意改词表。

不通过时，把 lint 输出和问题清单交回原 writer 会话修复。

## 5. 审核（2～3 轮，Codex CLI）

```bash
python3 tools/run_breakdown.py review --spec-id <id> --src <克隆目录> --out ./output --run-url "<地址或无>" --round 1
python3 tools/run_breakdown.py review --spec-id <id> --src <克隆目录> --out ./output --run-url "<地址或无>" --round 2
# 第 2 轮仍有「严重」问题，或第 2 轮改动超过 10 处 → 跑第 3 轮
```

- 每轮是新会话，审核员直接改规格并在 §15 记一行。
- 每轮后跑 `python3 tools/lint_spec.py ./output/specs/<id>.md --src <克隆目录> --out ./output`。调度器校验写回的规格版本、commit、轮次和模型，审核期间保持 `status: draft`。本地运行日志按次保存在 `state/runs/`；加 `--dry-run` 可只预览提示词。
- 完成所需轮次、检查通过且严重问题已解决后，由编排方将规格标为 `reviewed`，用同一条 lint 命令复核最终状态。第 3 轮后仍有严重问题时保留 `draft`，记下问题，继续处理其他产品。

## 6. 收尾

1. `state/candidates.json`：`breakdown_status: reviewed`，填 `spec_id`。
2. 成品已在输出目录。如需纳入自己的知识库或 Wiki，由维护者自行拷贝或发布。
3. 汇报：一句话说拆了什么、最值得学的一点、规格文件路径。

## 红线

- 不改源码，不把源码目录放进输出目录或本工具包；规格里代码引用每段 ≤ 3 行。
- 不搬运图标、Logo、插画、品牌素材；截图只作为证据存档，注明来源仓库与许可。
- 不登录、不付费、不填真实 API Key；需要这些的功能只看代码和界面。
- 不用小模型或低 effort；不跳过审核轮。
- 资源：同时最多 4 个写作/审核 Agent；开发服务器按可用内存开（每个约 0.5～1.5GB）；跑完关掉自己起的服务器。
