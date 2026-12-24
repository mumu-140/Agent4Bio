# PPGR 单细胞转录组策展 Agent

给一批植物物种做单细胞与单细胞分辨率空间转录组的检索与策展，产出每物种一份元数据 JSON（14 键 schema）。

## 口径

单细胞分辨率口径（用户 2026-11-25 定）：scRNA-seq、snRNA-seq 与单细胞 / 亚细胞分辨率的空间数据算单细胞；spot 级空间数据（Visium、GeoMx）另标空间、不计入单细胞；时空转录组是空间加时间，时间记在 growth_time 里。

## 文件

| 文件 | 说明 |
| AGENT.md | agent 定义、口径、硬规则、门禁 |
| STANDARD.md | 策展规范 v4（schema、来源、方法、字段规则） |
| PITFALLS.md | 坑表（至 #38） |
| BATCH_PLAN.md | 批量计划 |
| tasks.yaml | 任务与门禁（G1–G4） |
| scripts/verify_singlecell.py | 校验每物种 JSON（14 键 + assay/resolution 自洽） |
| scripts/count_singlecell.py | 试点计数（NCBI esearch 单细胞口径） |
| scripts/curate_singlecell_v4.py | 按 v4 规范策展建行 |
| scripts/pull_singlecell_evidence.py | 拉取来源证据 |
| data/ | 物种清单与计数（本地输入，只读，不进仓库） |

## 门禁

四级门禁：G1 试点（少数物种跑通全流程）→ G2 批量 → G3 落盘 → G4 发布，每级须明确授权后执行。落盘位置：`design/data/analysis/<Genus_species>/expression/singlecell/metadata/`（与批量元数据分开，G3 执行时须先确认落盘路径）。

## 与批量 agent 的关系

批量转录组 agent（20261123）按用户决定排除了单细胞；这个 agent 专门收单细胞。两者共用工作规范与门禁模型，schema 在批量 11 键上加了 platform、resolution、spatial 三个单细胞字段。
## 更新（2026-12-24）

扩库批次经验已补入：PITFALLS #39–43（证据冲突降 unresolved 不落盘、
属级 Chromium 多为连锁读长 WGS、0 行阳性对照、0 行口径标注、近空不凑行），
STANDARD §6 为对应规范增补。
