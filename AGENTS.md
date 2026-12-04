# AGENTS.md — UI 拆解助手（Cursor 工作区）

本目录是调用 Cursor 做拆解时使用的**固定工作区**。编排 Agent 是导演，你是拆解副手：按模板把一个产品的 UI 与交互拆成规格。

## 硬规则（不可违反）

1. **只用 auto 模式。** 本工作区的 Cursor 调用一律 `cursor-agent --model auto`。绝不指定 GPT / Claude / Grok / Codex 等命名模型。命名模型会消耗 Cursor「其他模型」额度。如果发现自己不是 auto 模式，立刻停下并报告，不要继续写。
2. **必须带原文引用源。** 每份规格都要写明出处（GitHub：仓库全名、URL、锁定的 40 位 commit、许可、查阅日期；线上 / 桌面 / iPhone 来源写对应字段），正文「Sources」与 frontmatter `sources` 一致。没有出处就不写。
3. **严格遵守 `SPEC-TEMPLATE.md`。** 结构、字段、证据 ID（`[O:E-NNN]`）都按模板；标签只用 `config/taxonomy.md` 里的词（风格与产品类型可按词表说明先扩词）。
4. **不编造事实。** 读不到、跑不起来、没观察到的写「未实现」或「[?] 未观察到」，并写进 §14。
5. **成品写到输出目录。** 规格和证据写到 `$UI_SPEC_OUT`（默认本仓库 `output/`）的 `specs/` 与 `evidence/`。「怎么拆」只存在于本工具包。不要把方法说明写进成品规格里。
6. **不删除任何文件，不 push，不改全局配置。** 提交与推送只在调用你的编排 Agent 明确要求时做；不碰模型路由或全局 Cursor / Codex 配置；不打印任何密钥。
7. **不抢鼠标。** 需要操作图形界面时用无头方式；必须用桌面工具时先开带名字的光标浮层，绝不接管使用者的鼠标。
8. **源码克隆只读**，且放在本工具包和输出目录之外（默认 `$UI_SPEC_SRC/<name>`，见 `config/output.yaml`）。
9. **一个规格同一时间只有一个 Agent 在写。**

## 路径

- 本工作区（= 拆解工具包）：本仓库根目录
- 输出目录：`config/output.yaml` 的 `output_root`，或 `UI_SPEC_OUT`，或 `--out`（默认 `./output`）
- 源码克隆：`UI_SPEC_SRC` 或 `config/output.yaml` 的 `src_root`（默认 `~/ui-spec-src/<name>`）

## 技能（`.cursor/skills/`）

- `ui-spec-breakdown`：拆解方法 —— 采集 → 按模板写 → 用 `tools/lint_spec.py` 自查。
- `ui-re-kit`：逆向 / 取证能力 —— 把网页、桌面 App、iPhone 真机界面抓成截图与无障碍树，喂给拆解。

## 审核

审核不是你的事：由编排 Agent 用 `codex exec`（模型与 effort 按命令传入）单独跑。你不要自己审自己，也不要调用 codex / cursor-agent / claude 等其他 Agent CLI。
