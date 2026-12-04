---
name: ui-re-kit
description: Reverse-engineering / evidence capture for web, macOS desktop and iPhone apps, to feed a UI spec breakdown with screenshots and accessibility trees. Use when a product has no source code, or the running UI must be observed.
---

# ui-re-kit（逆向取证）

用途：没有源码、或必须看真实运行界面时，把**网页、桌面 App、iPhone 真机**的界面抓成截图 + 无障碍树，作为拆解证据（写进输出目录的 `evidence/<spec_id>/`），并在规格里按「线上 / 桌面 / iPhone」来源字段登记出处。

## 可用工具

优先使用本机已经安装、且在 `PATH` 里能找到的工具。没有安装的就跳过，并在规格 §14 写明。

| 目标 | 工具 | 说明 |
| --- | --- | --- |
| 网页 / 线上站点 | `agent-browser`（无头 Chrome，快照 + 元素引用） | 若已安装，先读它自带的说明再调用 |
| 桌面 App | `agent-desktop`（无障碍树、截图） | 若已安装，先读它自带的说明再调用 |
| iPhone 真机 | `iphone-use` 或同类真机操控工具 | 需插线并且手机已解锁；解锁或验证码交给维护者处理 |
| 本地跑起来的开源产品 | `node tools/capture.mjs <plan.json>`（本工具包） | 见 `skills/ui-breakdown/SKILL.md`「截图计划」 |

## 规矩

- **先读对应工具的说明再用**，按它的命令来；不要凭记忆猜参数。
- **网页优先无头**（agent-browser / capture.mjs），不占用使用者的屏幕与鼠标。
- **桌面 App 与 iPhone 只在编排方明确要求时用**。桌面操作必须先开带名字的光标浮层、绝不接管使用者的鼠标；需要密码 / 生物识别 / 解锁时停下，交还维护者处理。
- 不登录使用者的账号、不输入任何凭据、不改系统权限、不改任何 MCP / 全局配置。
- 取证只读：不点会发送、购买、删除、提交的东西。
- 每张图记：来源（URL / App 名 + 版本）、视口或设备、时间、对应的页面与状态；截图与无障碍树成对保存，写进规格 §1 证据表。
- 逆向得来的是**可观察的事实**（布局、值、行为），推断出来的要标 `[?]`，不要写成事实。
- 做不到的（比如被登录墙挡住）如实写进规格 §14，不要绕。
