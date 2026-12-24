# 表观组策展 Agent（20261130-ppgr-epigenome-curation）

为 PPGR 物种清单策展公开表观组研究元数据：一物种一份 `epigenome-metadata.json` + `EVIDENCE.md`，策展单位为 run 级。方法、规范与脚本见本目录；数据不进仓库。

| 文件 | 说明 |
|---|---|
| AGENT.md | agent 定义、口径、硬规则、门禁 |
| STANDARD.md | 策展规范 v1（schema、来源、方法、字段规则） |
| PITFALLS.md | 坑表 |
| BATCH_PLAN.md | 批量计划 |
| tasks.yaml | 任务与门禁（G1–G4） |
| scripts/count_epigenome.py | 试点计数（按 library_strategy 枚举） |
| scripts/pull_epigenome_evidence.py | 拉取 runinfo + 样本描述证据 |
| scripts/curate_epigenome.py | 按规范策展建行 |
| scripts/verify_epigenome.py | 校验每物种 JSON |
| scripts/run_batch.py | 断点续跑批量（计数→拉取→策展→校验） |
| data/ | 物种清单与计数（本地输入，只读，不进仓库） |

## 门禁

四级门禁：G1 试点（少数物种跑通全流程）→ G2 批量 → G3 落盘 → G4 发布，每级须明确授权后执行。落盘位置：`design/data/analysis/<slug>/epigenome/metadata/`（G3 执行时须先确认落盘路径）。
## 更新（2026-12-24）

扩库批次经验已补入：PITFALLS #18–22（Hi-C/OTHER+DNase 邻近排除、
属级补收判据、0 行口径标注、先计数后策展与 ChIP 补试点、基因组文必查），
STANDARD §6 为对应规范增补。
