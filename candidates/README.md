# 候选队列格式（candidate queue）

github-ui-collector 每天写一份 `candidates/YYYY-MM-DD.md`（Asia/Taipei 日期），同时更新账本 `state/candidates.json`。  
维护者只做一件事：**留下**或**扔掉**。

## 每日文件结构

```markdown
---
date: YYYY-MM-DD
collector_run: YYYY-MM-DDTHH:MM+08:00
count: N
status: pending        # pending：等维护者；decided：全部有结论
---
# 候选 YYYY-MM-DD

> 回复方式：「留 1 3，扔 2 4」或「全留」「全扔」。3 天后将仍未决定的候选记为 expired。从过期日算满 30 天可再提一次。

## 1. owner/name
- 链接：https://github.com/owner/name
- 是什么：一句话（来自 README / 描述，不夸大）
- 为什么值得拆：1～3 条看得到的理由（截图/在线演示/交互特色），没有就不推荐
- 可拆程度：能跑（有在线演示或 `pnpm dev` 可起）/ 只能读代码 / 只有截图
- 预计标签：风格 [..]；类型 [..]（只用 taxonomy.md 里的词）
- 数据：⭐ 星数｜最近提交 YYYY-MM-DD｜许可 SPDX｜主要语言
- 来源：trending / gh search「查询词」/ awesome 列表名
- 决定：待定        <!-- 留下 / 扔掉 / 过期；由编排 Agent 根据维护者回复改写，并写 decided_at -->
```

## 账本 `state/candidates.json`

```json
{
  "repos": {
    "owner/name": {
      "first_seen": "YYYY-MM-DD",
      "last_seen": "YYYY-MM-DD",
      "candidate_file": "candidates/YYYY-MM-DD.md",
      "decision": "pending | kept | dropped | expired",
      "decided_at": "YYYY-MM-DD 或 null",
      "reproposed": false,
      "spec_id": "kebab-case 或 null",
      "breakdown_status": "none | queued | written | reviewed"
    }
  }
}
```

规则：
- `dropped` 的仓库永不再提。过期候选再次列入队列时保留原 `first_seen`，更新 `last_seen` 和 `candidate_file`，将 `decision` 设回 `pending`、`decided_at` 设为 `null`、`reproposed` 设为 `true`。旧账本省略 `reproposed` 时视为 `false`。
- `kept` → ui-breakdown 排队；拆完并把检查通过后，把 `breakdown_status` 推进到 `reviewed`。
- 每天最多推荐 8 条；宁少勿滥。
