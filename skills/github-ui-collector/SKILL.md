---
name: github-ui-collector
description: >-
  use this for the daily GitHub UI-case collection (default 10:00
  Asia/Taipei, or $UI_SPEC_TZ): run tools/collect_github.py (gh search on
  design/UI topics, GitHub trending, awesome lists) for a mechanically
  prefiltered pool, then judge semantically which repos have genuinely good,
  breakdown-worthy UI and interaction (runnable demo or screenshots, clear
  license, active), write at most 8 candidates to candidates/YYYY-MM-DD.md in
  the fixed queue format, update state/candidates.json, send the maintainer a
  short keep/drop list, and apply the reply (留 1 3，扔 2) to the ledger; never
  break down anything the maintainer has not kept
---

# GitHub 界面案例收集（第一层）

每天从 GitHub 找「界面和交互做得好、值得拆」的开源项目，写成候选队列，让维护者只回「留」或「扔」。
**不拆、不写规格。** 命令在本工具包根目录运行。留下的交给 `ui-breakdown`。

## 0. 什么算「好案例」（语义判断，不是关键词）

推荐前，每条都要能回答「是」：

1. **有真实界面**：完整应用、模板或设计系统，且能看到界面（在线演示 / README 截图或动图 / 能本地跑）。纯后端、纯工具函数、只有文字的列表不推荐。
2. **有可学的东西**：视觉有辨识度（风格统一、令牌清楚），或交互有特色（命令面板、流式输出、手势、动效、复杂表格…）。只是「又一个普通模板」不推荐。
3. **能合法参考**：有许可（MIT/Apache/BSD/GPL 系都行，AGPL/GPL 标注「只参考设计」；NOASSERTION 或自定义许可要写明）。
4. **还活着**：近 8 个月有提交，不是存档仓库。
5. **不重复**：和已经留下/拆过的产品风格类型高度重合的，除非明显更好，否则不推荐。
6. **多样性**：一天的推荐尽量覆盖不同风格（`config/taxonomy.md`）和不同类型（管理后台 / ERP 系统 / MES 录入系统 / AI 助手 / 手机应用 / 桌面 / 设计工具…）。风格与类型没有合适旧词时，预估标签可先用接近的现有词，扩词留给拆解时按规则处理。

## 1. 跑预筛脚本

```bash
python3 tools/collect_github.py            # 在本工具包根目录运行；输出 state/pool-YYYY-MM-DD.json（不进 git）
```

- 来源与阈值在 `config/sources.yaml`：主题搜索、trending（多语言）、精选清单（awesome-shadcn-ui、awesome-design-systems、open-source-ios-apps 等）。
- 脚本只做机械过滤：去掉已处理（kept/dropped/pending）、存档、fork、星数太低、无许可、非界面语言、太久没更新；最多 40 条进池子，并附 README 摘要前 600 字、图片数和演示链接信号。
- 来源是 GitHub 公开 API 与公开 Trending 页面。需已登录的 `gh`、`curl` 和 Python 的 PyYAML。脚本失败（限流、断网）→ 等 10 分钟重试一次，仍失败就跳过今天并在汇报里说明。

## 2. 语义挑选（你自己判断）

1. 逐条读池子里的描述、README 摘要、主题、主页链接。拿不准的，打开仓库 README 看截图（`gh api repos/<r>/readme`）或在线演示首页。
2. 按 §0 六条挑 **0～8 条**。宁少勿滥：一条都不够好，就写「今日无推荐」。
3. 每条预估标签（只用 `config/taxonomy.md` 的词）和可拆程度（能跑 / 只能读代码 / 只有截图）。

## 3. 写候选队列

- 文件：`candidates/YYYY-MM-DD.md`（默认 Asia/Taipei 日期，可用 `UI_SPEC_TZ` 修改），格式严格按 `candidates/README.md`。
- 「是什么」「为什么值得拆」只写看得到的事实，不夸大，不编星数。
- 账本 `state/candidates.json`：每条新增 `decision: pending`，`first_seen` / `last_seen` 为今天，`candidate_file` 指向今天文件，`spec_id: null`，`breakdown_status: none`。
- 满 30 天重新推荐过期条目时按 `candidates/README.md` 保留 `first_seen`，记录 `reproposed: true`。
- 提交：`candidates: YYYY-MM-DD (N)`。

## 4. 发给维护者（简短）

```text
今天 GitHub 界面候选 N 个，回「留 1 3，扔 2」就行：
1. owner/name — 一句话（风格｜类型｜能跑/只读代码）
2. …
完整理由：candidates/YYYY-MM-DD.md
```

没有发消息权限时，把这段交给上级转达。

## 5. 处理维护者的回复

- 「留 1 3」→ 对应条目「决定」改为 `留下（decided_at YYYY-MM-DD）`，账本 `decision: kept`、`breakdown_status: queued`，并给定 `spec_id`（kebab-case，全库唯一）。
- 「扔 2」→ `扔掉`，账本 `dropped`，永不再提。每次记下决定日期。
- 「全留」「全扔」同理。3 天后只将仍待定的条目标成 `过期`，账本记 `expired` 和过期日期。
- 全部有结论后把文件 frontmatter `status` 改为 `decided`。提交：`candidates: decisions YYYY-MM-DD`。
- 有 `queued` 的条目 → 触发 `ui-breakdown`（一次最多 4 个）。

## 红线

- 维护者没说「留」的，一律不拆。
- 不登录 GitHub 网页、不 star、不 fork、不提 issue、不给任何仓库发消息。
- 不花钱；不用付费 API。
- 不编造星数、许可、截图；数据以脚本输出和仓库页面为准。
