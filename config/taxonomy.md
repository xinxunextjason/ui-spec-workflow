# 标签词表（taxonomy）

> 规格 frontmatter 只能用这里的词。写入时用「标签」列的原词；「别名」只供搜索。
> **界面风格、产品类型可以按需扩词**：现有词都不合适时，直接在对应表里新增一行（必须写别名和判定要点，且不得与已有词近义重复）。
> **平台、来源路径、交互模式**：建议先想清楚再加；删改或合并已有词时也要谨慎，以免旧规格对不上。

本文件属于拆解方法，可按自己的产品线自由修改。路径可用 `UI_SPEC_TAXONOMY` 或 `config/output.yaml` 里的 `taxonomy` 覆盖。

## 1. 界面风格 `style_tags`（1～3 个，主风格在前）

| 标签 | 别名 | 判定要点（看到这些才打） |
| --- | --- | --- |
| 苹果风 | apple, macOS, iOS, HIG | 明显照着 Apple HIG / macOS / iOS 的布局与控件（交通灯按钮、Dock、SF 风格图标、大标题导航） |
| Material 风格 | material, material design, material you, material 3, m3, expressive | 遵循 Material You / Material 3 体系：表面色调阶梯分层、动态取色、大圆角胶囊与形变/波浪表达性控件 |
| 玻璃 | glass, glassmorphism, frosted, liquid glass | 大面积半透明 + 背景模糊（`backdrop-filter` / `.ultraThinMaterial`） |
| 极简扁平 | minimal, flat | 少装饰、靠留白与 1px 边框分层、阴影很弱或没有 |
| 深色质感 | dark, moody | 默认或主推深色，靠明度层次和细高光分层 |
| 杂志编辑 | editorial, magazine | 大字号标题、强排版对比、图文混排 |
| 温暖治愈 | warm, soft, cozy | 暖色、大圆角、柔和插画或拟物 |
| 系统原生 | native, platform-native | 主要用平台原生控件（SwiftUI List/Form、系统导航） |
| 数据仪表盘 | dashboard, data-dense | 卡片指标 + 图表 + 表格为主，高信息密度 |
| 组件库风 | shadcn, design-system, component-kit | 基于成套组件库（shadcn/ui、Radix 等）的中性风格 |

## 2. 产品类型 `type_tags`（1～3 个，主类型在前）

| 标签 | 别名 | 说明 |
| --- | --- | --- |
| 管理后台 | admin, back-office, 后台, CRM | 通用管理后台、数据表格、表单、权限；不是完整的 ERP 或车间录入系统 |
| ERP 系统 | ERP, 企业资源计划 | 企业资源计划：财务、进销存、人力资源等模块化业务系统，不只是一张管理仪表盘 |
| MES 录入系统 | MES, manufacturing execution, 车间录入, 工单, 报工 | 制造执行系统的录入界面：工单、报工、扫码、产线/车间表单 |
| AI 助手 | AI agent, chatbot, LLM chat | 对话、流式输出、工具调用、模型切换 |
| 手机应用 | mobile app, iOS app, Android app | 手机为主的原生或跨端 App |
| 桌面应用 | desktop app | Mac/Windows 原生或 Electron/Tauri |
| 网页应用 | web app | 浏览器里用的完整应用 |
| 设计工具 | design tool | 画布、图层、属性面板 |
| 内容社区 | social, community, feed | 信息流、发帖、评论、关注 |
| 作品集 / 展示 | portfolio, showcase, playground | 以展示和体验为主的站点（如网页版桌面） |
| 组件库 / 设计系统 | UI kit, component library | 本身就是组件或设计系统 |
| 低代码平台 | low-code, no-code, app builder, internal-tool builder | 可视化拖拽画布 + 组件面板 + 属性检查器 + 数据查询/JS 绑定，用于搭建内部工具或应用的工作台 |

## 3. 平台 `platforms`（可多选，第一个为主）

`iOS` · `iPadOS` · `Android` · `macOS` · `Windows` · `Linux` · `Web`

## 4. 来源路径 `source_path`（选一个）

| 标签 | 说明 |
| --- | --- |
| GitHub开源 | 开源仓库：读代码 + 能跑就跑起来截图 |
| 在线产品 | 网页产品：截图 + 页面结构 |
| 已装桌面应用 | 本机已安装的桌面应用：截图 + 界面结构 |
| iPhone真机 | 真机遍历截图 + 无障碍树 |

## 5. 交互模式 `pattern_tags`（可为空，可多选）

> 只有当规格里写清了这个模式怎么做时才打。

| 标签 | 别名 | 一句话 |
| --- | --- | --- |
| 命令面板 | command palette, ⌘K | 快捷键唤起的全局搜索/命令列表 |
| 可折叠侧栏 | collapsible sidebar | 侧栏可收成图标栏，状态记忆 |
| 数据表格 | data table | 排序、筛选、分页、列显隐、批量选择 |
| 流式输出 | streaming response | 逐字/逐块出现，可停止、可重试 |
| 会话列表 | conversation list | 多会话侧栏，新建/重命名/删除 |
| 模型/角色切换 | model switcher, persona | 在对话中切换模型或预设角色 |
| 窗口管理 | window management | 拖拽、缩放、最小化、层级、聚焦 |
| Dock 放大 | dock magnification | 按指针距离放大的启动栏 |
| 菜单栏 | menu bar | 顶部全局菜单与下拉 |
| 时间线信息流 | timeline feed | 无限滚动、下拉刷新、新内容提示 |
| 撰写面板 | composer | 输入区：附件、表情、字数、草稿 |
| 主题切换 | theme switching | 明暗/配色切换与持久化 |
| 表单校验 | form validation | 字段级校验、错误提示、提交状态 |
| 弹层与抽屉 | dialog/sheet/drawer | 模态、侧滑、底部弹出 |
| 通知反馈 | toast/notification | 轻提示、撤销 |
| 空状态 | empty state | 无数据时的引导 |
| 骨架屏 | skeleton loading | 占位加载 |
| 多标签导航 | tab navigation | 底部/顶部标签栏 |
| 手势操作 | gestures, swipe actions | 滑动、长按、捏合 |
| 快捷键 | keyboard shortcuts | 全局与局部快捷键 |
| 国际化 | i18n | 多语言与切换 |

## 6. 技术栈 `tech_stack`

自由填写但要用官方名（`React`、`Next.js`、`Svelte`、`SwiftUI`、`Tailwind CSS`、`shadcn/ui`、`Radix UI`…），只写在代码里观察到的。
