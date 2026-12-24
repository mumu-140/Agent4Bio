# 蛋白组策展 Agent（20261130-ppgr-proteomics-curation）

为 PPGR 物种清单策展公开蛋白组研究元数据：一物种一份 `proteomics-metadata.json` + `EVIDENCE.md`，策展单位为 project（研究）级。方法、规范与脚本见本目录；数据不进仓库。

| 文件 | 说明 |
|---|---|
| AGENT.md | agent 定义、口径、硬规则、门禁 |
| STANDARD.md | 策展规范 v2（与转录组统一 schema、来源、方法、字段规则） |
| PITFALLS.md | 坑表 |
| BATCH_PLAN.md | 批量计划 |
| tasks.yaml | 任务与门禁（G1–G4） |
| scripts/count_proteomics.py | 试点计数（枚举 + organism 核实） |
| scripts/pull_proteomics_evidence.py | 拉取 project 证据 |
| scripts/curate_proteomics.py | 按规范策展建行 |
| scripts/verify_proteomics.py | 校验每物种 JSON |
| scripts/run_batch.py | 断点续跑批量（计数→拉取→策展→校验） |
| scripts/run_supplement.py | 补枚举（差集、逐条核实、重策展） |
| scripts/merge_supplement.py | 合并式补枚举（旧行保留原证据、只核新增候选） |
| data/ | 物种清单与计数（本地输入，只读，不进仓库） |

## 门禁

四级门禁：G1 试点（少数物种跑通全流程）→ G2 批量 → G3 落盘 → G4 发布，每级须明确授权后执行。落盘位置：`design/data/analysis/<slug>/proteomics/metadata/`（G3 执行时须先确认落盘路径）。
## 更新（2026-12-24）

扩库批次经验已补入：PITFALLS #15–18（只查 PRIDE 会假零、多通道交叉定零、
多 organism 面板待裁决单独计、杂种归属不类推、超时不是零），
STANDARD §7 为对应规范增补。
