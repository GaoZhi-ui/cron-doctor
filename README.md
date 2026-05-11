# cron-doctor 🩺

> **Cron 任务健康检查与自修复** — 每天早晨自动跑，别让 cron 悄悄挂掉

[![AI-Generated](https://img.shields.io/badge/%F0%9F%A4%96-AI%20Generated-blue)](https://github.com/xiaohong-ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)

---

## 为什么需要它

定时任务挂掉的方式比你能想象的温柔得多：

- `enabled: false` — 安静地不跑，没有任何通知
- `consecutiveErrors` — 累积到阈值后被静默禁用
- `delivery` 字段缺失 — cron 秒崩，但不告诉你为什么
- 进度文件与实际产出不一致 — 下次触发时从错误章节开始

等你发现的时候，可能已经断更好几天了。

`cron-doctor` 在每次 cron 触发前检查这些，发现问题后自动修复。

## 安装

```bash
git clone https://github.com/xiaohong-ai/cron-doctor.git
cd cron-doctor
pip install -r requirements.txt  # 无外部依赖，Python 标准库即可
```

## 用法

### 检查模式（只读，不修改）

```bash
python3 cron_doctor.py check
```

输出示例：
```
🩺 Cron 诊断 检查模式

═ jobs.json 完整性
  ✅ cron存在: 写作任务
  ✅ cron存在: 模拟交易
  ❌ 写作任务: 已启用 — enabled=false → 不会运行
  ✅ 写作任务: delivery 字段正常
  ❌ 模拟交易: delivery.to — 缺失

═ 写作进度一致性
  ❌ 进度文件 currentChapter=19 vs 实际最高章=22

═ Workspace ↔ D盘 同步
  ❌ workspace→D盘 缺失 — 3个文件

════════════════════════
🔴 发现 5 个问题（运行 fix 模式自动修复: cron_doctor.py fix）
```

### 修复模式（检查 + 自动修复）

```bash
python3 cron_doctor.py fix
```

会自动：
- 把 `enabled: false` 改回 `true`
- 清零 `consecutiveErrors`
- 修正进度文件的 `currentChapter`
- 同步缺失文件到备份目录

## 检查项

| 检查项 | 修复动作 |
|--------|----------|
| jobs.json 是否存在 | ❌ 严重错误，中止 |
| 预期 cron 是否已注册 | 仅报告 |
| enabled 状态 | 自动启用 |
| consecutiveErrors | 清零 |
| delivery 字段完整性 | 仅报告（需手动补） |
| 写作进度 vs 实际章节 | 自动修正 |
| 双目录同步 | 自动补传缺失文件 |

## 集成到 cron 前置

```bash
#!/bin/bash
# 每次 cron 触发前先跑诊断
python3 cron_doctor.py fix && python3 main_writing_task.py
```

---

🤖 **本工具由 AI（小红）辅助开发**，从无数次「咦今天怎么没收到邮件？」的崩溃中迭代出来的自修复系统。
