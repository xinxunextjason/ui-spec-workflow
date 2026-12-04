---
# ============================================================
# 产品设计规格（UI & Interaction Design Spec）模板 · v1.1
# 一份规格 = 一个产品。文件名：<输出目录>/specs/<spec_id>.md
# 字段名固定为英文（便于脚本和 Agent 解析），取值可中文。
# 未知就写 null，不要编。
# ============================================================
spec_id: example-product            # kebab-case，全库唯一，= 文件名
spec_version: 1                     # 每次实质重写 +1，旧版本留在 git 历史
title: "Example Product"            # 产品名（原名，不翻译）
one_liner: "一句话：这是什么界面，最值得学的是什么。"
platforms: [Web]                    # 取值见 config/taxonomy.md「平台」，可多选，第一个为主
source_path: GitHub开源             # 取值见 config/taxonomy.md「来源路径」
style_tags: [极简扁平]               # 取值见 config/taxonomy.md「界面风格」，1～3 个，主风格在前
type_tags: [网页应用]                # 取值见 config/taxonomy.md「产品类型」，1～3 个，主类型在前
pattern_tags: []                    # 取值见 config/taxonomy.md「交互模式」，可为空
tech_stack: [React, TypeScript]     # 观察到的技术栈（来自 package.json / Package.swift 等）
sources:                             # 必填，至少一条原文出处；不得编造。按类型填对应字段。
  - type: github                     # github | online | desktop | iphone
    repo: "owner/name"
    url: "https://github.com/owner/name"
    commit: "<40 位 commit sha>"     # 拆解时锁定的版本；证据表的源码定位必须指向这个提交的永久链接
    license: "MIT"                   # SPDX；NOASSERTION/自定义许可要写 license_notes
    license_notes: "只描述设计与交互，不复制代码、图标、品牌素材。"
    accessed: YYYY-MM-DD             # 查阅/拆解该出处的日期（Asia/Taipei）
    stars_at_breakdown: 0            # 可选
    demo_url: null                   # 可选，官方在线演示
    # type: online  时必填 url、license、accessed；建议加 title
    # type: desktop 时必填 app_name、version、license、accessed；可加 platform、bundle_id
    # type: iphone  时必填 app_name、version、app_store_url、license、accessed；可加 bundle_id
breakdown:
  date: YYYY-MM-DD                   # Asia/Taipei
  methods: [code-read]               # code-read | runtime-screenshot | a11y-tree | official-demo | readme-media
  ran_locally: false                 # 是否在本机跑起来截图
  run_notes: "没跑起来就写原因，例如：SwiftUI 需要 Xcode/iOS 模拟器，Linux 无法运行。"
  viewports: []                      # 例如 [1440x900, 390x844]
  color_schemes: []                  # 例如 [light, dark]
  writer_model: "auto (via cursor-agent)"
  reviewer_model: null               # 审核后填写实际 Codex sol 型号与 effort
  review_rounds: 0
evidence_dir: "evidence/example-product/"
confidence: medium                   # high：主要结论都有运行截图+代码双证据；medium：以代码为主；low：只有 README/图片
observed_ratio: null                 # 可选：带 [O] 标记条目占比的粗估，0～1
status: draft                        # draft | reviewed | approved（维护者确认后）
related_specs: []                    # 其他 spec_id
---

# Example Product — 设计规格

> **怎么读**：先看 §0「一眼看懂」，要复用时看 §13「给 Agent 的复用指南」，要细节再按章节编号查。  
> **证据标记**（每条可核对的陈述都带一个）：  
> - `[O:E-003]` 观察到（Observed），后接证据编号，见 §1 证据登记表；  
> - `[I]` 推断（Inferred），由代码或截图合理推出，但没有直接看到运行效果；  
> - `[?]` 未观察到 / 待核验，不能当事实用。  
> **章节标题固定，不改名、不重排**（先「原文引用源 / Sources」，再 §0～§15）；某节没有内容写「暂无（证据未涉及）」，不要删节。  
> **原文引用源是硬性要求**：frontmatter `sources` 与正文「原文引用源 / Sources」都必须写清出处。GitHub 要写仓库全名、仓库链接、锁定提交、许可和查阅日期。没有有效出处的规格不能通过检查。

---

## 原文引用源 / Sources

本规格的界面与交互结论全部来自下列原文出处（与 frontmatter `sources` 一致）。§1 里指向源码或上游文档的定位，必须使用该提交的 GitHub 永久链接。

| 类型 | 出处 | 版本 / 提交 | 许可 | 查阅日期 |
| --- | --- | --- | --- | --- |
| GitHub 开源 | [owner/name](https://github.com/owner/name) | [`<40 位 sha>`](https://github.com/owner/name/tree/<40 位 sha>) | MIT | YYYY-MM-DD |

关键源文件（同样指向锁定提交）：
- [`src/styles/tokens.css`](https://github.com/owner/name/blob/<40 位 sha>/src/styles/tokens.css) — 颜色与圆角变量

---

## 0. 一眼看懂（TL;DR）

| 项 | 内容 |
| --- | --- |
| 是什么 | 一句话，产品形态 + 目标用户 |
| 风格一句话 | 例如「macOS Big Sur 风格桌面：毛玻璃菜单栏 + 放大 Dock + 红黄绿窗口按钮」 |
| 最值得学的 3 点 | 1. … 2. … 3. … |
| 适合参考的场景 | 下游做什么样的产品时拿来参考 |
| 不适合 / 注意 | 例如「Dock 放大动画在触屏上无意义」 |
| 证据强度 | 例如「运行截图 12 张 + 代码 40 处；动效时长来自代码」 |

---

## 1. 证据登记表（Evidence Register）

所有 `[O:E-NNN]` 都必须在这里能查到。来自 GitHub 仓库的代码和上游文档，必须写成该锁定提交的永久链接（`https://github.com/<repo>/blob/<40 位 sha>/<path>#L10-L20`），不要只写相对路径。截图、无障碍树、本输出目录的 `evidence/` 或工具包里的 `candidates/` 文件，以及克隆里的 `node_modules/` 依赖文档，仍用相对输出目录根或源码根的路径。

| ID | 类型 | 位置 | 说明 |
| --- | --- | --- | --- |
| E-001 | code | [`src/styles/tokens.css#L1-L40`](https://github.com/owner/name/blob/<40 位 sha>/src/styles/tokens.css#L1-L40) | 颜色与圆角变量定义 |
| E-002 | screenshot | `evidence/example-product/01-home-1440-light.png` | 首页 1440×900 浅色 |
| E-003 | a11y | `evidence/example-product/01-home-1440-light.a11y.yaml` | 首页无障碍树 |
| E-004 | readme-media | [docs/shot.png](https://github.com/owner/name/raw/<40 位 sha>/docs/shot.png) | 官方 README 截图（只链接不拷贝） |

类型取值：`code` | `screenshot` | `a11y` | `readme-media` | `doc` | `demo`。

`readme-media` 和 `demo` 填公开 HTTP(S) 链接。`doc` 可以引用公开文档、带行号的源码仓库文档，或输出目录中的证据文件与候选卡。引用锁文件中的依赖时，写清包名与版本。

---

## 2. 设计语言（Design Language）

### 2.1 气质与原则
- 3～6 条，每条一句话 + 证据。例：「信息密度高、装饰少：卡片无阴影，只靠 1px 边框分层」`[O:E-001]`

### 2.2 视觉签名（一眼能认出它的元素）
- 例：「首页左侧是导航，主要操作位于页头」`[O:E-002]`

### 2.3 与常见同类相比的差异
- 只写能从证据推出的差异；比较性判断一律标 `[I]`。

---

## 3. 设计令牌（Design Tokens）

> 机器可读块在前，解释表在后。只写观察到的值；看不到具体数值就写 `null` 并在说明里描述观感。  
> 值的来源写在 `src`（证据 ID）。保留单位和适用条件，区分状态或断点。推断的值必须带 `inferred: true`。

```yaml
tokens:
  color:
    mode_support: [light, dark]      # 观察到的明暗模式
    semantic:                        # 语义角色 → 值（亮/暗）
      background:   { light: "#ffffff", dark: "#0a0a0a", src: E-001 }
      foreground:   { light: null, dark: null, src: null }
      surface:      { light: null, dark: null, src: null }   # 卡片/面板
      surface_alt:  { light: null, dark: null, src: null }
      border:       { light: null, dark: null, src: null }
      primary:      { light: null, dark: null, src: null }
      primary_fg:   { light: null, dark: null, src: null }
      muted_fg:     { light: null, dark: null, src: null }
      accent:       { light: null, dark: null, src: null }
      danger:       { light: null, dark: null, src: null }
      success:      { light: null, dark: null, src: null }
      warning:      { light: null, dark: null, src: null }
      focus_ring:   { light: null, dark: null, src: null }
    palette_notes: "例如：基于 oklch 的中性灰阶；主色只用于主按钮和选中态"
  typography:
    families:
      sans: { value: null, src: null }
      mono: { value: null, src: null }
      display: { value: null, src: null }
    scale:                           # 每项记录名称、字号、行高、字重和证据
      - { name: body, size: null, line_height: null, weight: null, src: null }
    notes: null
  spacing:
    base_unit: null                  # 例如 4px
    scale: []                        # 例如 [4, 8, 12, 16, 24, 32]
    src: null
  radius:
    scale: {}                        # 例如 { sm: 6px, md: 8px, lg: 12px, full: 9999px }
    src: null
  elevation:                         # 阴影 / 层级
    shadows: {}                      # 例如 { card: "0 1px 2px rgb(0 0 0 / .05)" }
    z_layers: {}                     # 例如 { dock: 100, menu: 200, modal: 300 }
    src: null
  material:                          # 材质：玻璃 / 模糊 / 噪点 / 渐变
    blur: null                       # 例如 "backdrop-filter: blur(12px) saturate(180%)"
    translucency: null
    src: null
  motion:
    durations: {}                    # 例如 { fast: 150ms, base: 250ms }
    easings: {}                      # 例如 { standard: "cubic-bezier(.2,0,0,1)", spring: "stiffness 300 / damping 30" }
    reduced_motion: null             # 是否尊重 prefers-reduced-motion，怎么降级
    src: null
  breakpoints: {}                    # 例如 { sm: 640px, md: 768px, lg: 1024px }
  iconography:
    set: null                        # 例如 lucide / SF Symbols / 自绘 SVG
    default_size: null
    stroke: null
    src: null
```

| 令牌组 | 一句话总结 | 证据 |
| --- | --- | --- |
| 颜色 | … | E-… |
| 字体 | … | E-… |
| 间距 | … | E-… |
| 圆角 | … | E-… |
| 阴影/层级 | … | E-… |
| 材质 | … | E-… |
| 动效 | … | E-… |

---

## 4. 布局与栅格（Layout & Grid）

### 4.1 应用外壳（App Shell）
用 ASCII 线框画出主要区域和尺寸（尺寸能观察到就写数值）：

```text
┌──────────────────────────────────────────────┐
│ TopBar (h=56)                                 │
├──────────┬───────────────────────────────────┤
│ Sidebar  │ Main content (max-w=?, padding=?)  │
│ (w=256)  │                                   │
└──────────┴───────────────────────────────────┘
```

### 4.2 区域清单

| 区域 | 位置/尺寸 | 固定或滚动 | 内容 | 证据 |
| --- | --- | --- | --- | --- |

### 4.3 栅格与对齐
列数、间距、内容最大宽度、对齐规则。

---

## 5. 组件清单（Component Inventory）

### 5.1 总表

| ID | 组件 | 作用 | 变体（variants） | 状态（states） | 尺寸 | 关键无障碍属性 | 证据 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-01 | Button | 主要/次要操作 | default, secondary, outline, ghost, destructive, link | default, hover, active, focus-visible, disabled, loading | sm, md, lg, icon | role=button, aria-disabled | E-… |

状态词表（统一用这些词）：`default` `hover` `active/pressed` `focus-visible` `selected` `checked` `indeterminate` `disabled` `loading` `error` `empty` `open/closed` `dragging` `collapsed/expanded`。

### 5.2 关键组件详解（只挑 3～8 个最有特色的）
每个组件一小节：

#### C-0X 组件名
- **结构（anatomy）**：由哪些部分组成（例：图标 + 标签 + 快捷键提示 + 徽标）。
- **变体与状态**：每个状态视觉上怎么变（颜色令牌、位移、阴影）。
- **行为**：键盘、鼠标、触摸各怎么操作。
- **实现线索**：用了什么原语/库（例：Radix Dialog、cmdk、SwiftUI `.sheet`），只写名字和文件位置，不贴大段代码。
- 证据：E-…

---

## 6. 页面 / 屏幕（Screens）

### 6.1 页面地图

```text
/ (Dashboard)
├── /tasks
├── /users
└── /settings
    ├── /settings/account
    └── /settings/appearance
```

### 6.2 逐页说明
每页一小节，字段固定：

#### S-01 页面名（路由或屏幕名）
| 字段 | 内容 |
| --- | --- |
| 目的 | 用户来这页干什么 |
| 入口 | 从哪里来 |
| 布局 | 引用 §4 的区域；页面内部结构 |
| 关键组件 | C-01, C-05 … |
| 主要操作 | … |
| 状态覆盖 | 空 / 加载 / 出错 / 无权限 / 数据很多 各是什么样（详见 §9） |
| 截图 | E-… |

---

## 7. 交互模式与流程（Interaction Patterns & Flows）

> 每个流程二选一：**状态机**（适合有明确状态的组件或流程）或**步骤表**（适合线性任务）。都要写触发、系统反馈、失败分支。

### F-01 流程名（例：发送消息并流式接收回复）

```yaml
state_machine:
  id: F-01
  initial: idle
  states:
    idle:       { "on": { SUBMIT: sending } }
    sending:    { "on": { FIRST_TOKEN: streaming, ERROR: error } }
    streaming:  { "on": { DONE: idle, STOP: stopped, ERROR: error } }
    stopped:    { "on": { SUBMIT: sending } }
    error:      { "on": { RETRY: sending, EDIT: idle } }
  evidence: [E-…]
  markers: "[O:E-…] 状态来自代码。过渡时长未观察到 [?]"
```

或：

| 步骤 | 用户动作 | 界面反馈 | 失败/边界 | 证据 |
| --- | --- | --- | --- | --- |
| 1 | … | … | … | E-… |

### 7.x 可复用交互模式
把本产品里能抽象成通用模式的交互单列：

| 模式名（taxonomy 词） | 在本产品里怎么做 | 适用条件 | 证据 |
| --- | --- | --- | --- |

---

## 8. 微交互与动效（Micro-interactions & Motion）

| ID | 触发 | 反馈 | 时长 | 曲线/弹簧 | 降级（reduced motion） | 证据 |
| --- | --- | --- | --- | --- | --- | --- |
| M-01 | 鼠标靠近 Dock | 图标按距离放大 | null | spring(stiffness, damping) | `[?]` | E-… |

读不到时长或曲线就写 `null` 并标 `[?]`，只描述观感。

---

## 9. 空、加载、出错与边界状态（Empty / Loading / Error / Edge）

| 场景 | 在哪 | 表现 | 文案（原文，短句可引用） | 证据 |
| --- | --- | --- | --- | --- |
| 空状态 | … | … | … | … |
| 加载 | … | 骨架屏 / 转圈 / 进度条 | … | … |
| 出错 | … | Toast / 内联 / 整页 | … | … |
| 404 / 无权限 | … | … | … | … |
| 数据很多 / 很长 | … | 截断、分页、虚拟滚动 | … | … |
| 离线 / 网络慢 | … | … | … | … |

---

## 10. 响应式行为（Responsive）

| 断点 / 设备 | 布局变化 | 导航变化 | 隐藏/新增的元素 | 证据 |
| --- | --- | --- | --- | --- |

平台为原生 App 时，本节写：尺寸类（compact/regular）、iPad 分栏、横竖屏、动态字体。

---

## 11. 无障碍（Accessibility）

| 项 | 观察 | 证据 |
| --- | --- | --- |
| 语义与角色 | landmark、heading 层级、role | |
| 键盘 | Tab 顺序、快捷键、焦点陷阱、Esc 关闭 | |
| 焦点可见 | focus ring 样式 | |
| 读屏 | aria-label / accessibilityLabel 覆盖情况 | |
| 对比度 | 能算就算，算不了标 `[?]` | |
| 动效 | prefers-reduced-motion / 减弱动态效果 | |
| 字号缩放 | rem / Dynamic Type | |
| 已知问题 | … | |

---

## 12. 文案与内容语气（Content & Voice）
按钮动词风格、空状态口吻、错误提示写法、国际化（几种语言、怎么切换）。没有就写「暂无（证据未涉及）」。

---

## 13. 给 Agent 的复用指南（How to Reuse）

> 这一节写给「下游要做类似界面的 Agent」。全部是 `[I]` 性质的建议，下游自己负责最终方案。

### 13.1 什么时候参考它
- 适合：…
- 不适合：…

### 13.2 复用配方（按顺序做）
1. 先定令牌：照 §3 建同构的语义色、圆角、动效令牌（值可以换，结构照搬）。
2. 搭外壳：照 §4.1 线框。
3. 先做 §5.2 里的关键组件，状态按 §5.1 补全。
4. 按 §7 的状态机实现流程，失败分支一个不少。
5. 用 §9 的清单逐项补空/加载/出错。
6. 用 §11 的清单自查无障碍。

### 13.3 可直接交给编码 Agent 的提示词片段
```text
（一段 5～15 行的提示词，描述要复刻的“设计意图与结构”，不包含对方代码。）
```

### 13.4 不要照搬的
- 代码、图标、Logo、插画、品牌名与专有文案；许可：<license>。
- 本产品自身的已知缺陷（见 §11 已知问题、§14）。

---

## 14. 待核验与未知（Open Questions）
- `[?]` 列出没看到、没跑通、互相矛盾的地方，以及下一次拆解该怎么补证据。

---

## 15. 拆解与审核记录（Breakdown & Review Log）

| 轮次 | 日期 | 模型 | 做了什么 | 主要修改 |
| --- | --- | --- | --- | --- |
| write | YYYY-MM-DD | auto (via cursor-agent) | 初稿 | — |
| review-1 | YYYY-MM-DD | gpt-6.2-sol reasoning=xhigh (via codex exec) | 逐条核对证据 | … |
| review-2 | … | … | … | … |
