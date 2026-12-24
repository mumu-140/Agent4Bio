# GFF 标准化 Agent 流程包

植物基因组库 GFF3 规范化专项的可复用 Agent 流程包。汇总 2026-12-03～12-24 一整轮全库标准化工作的标准、决策、经验与流程：从入库配对验证、预统计档案、分类裁决、候选生成、C1–C9 检查、正式版四步、发布，到派生 CDS/PEP 生成落盘与存档定格。后续新物种、新批次、新注释版本直接照本包跑。

本包是**汇总入口**：方法与口径以本包为准，逐包证据仍在原处（各 run 目录、汇总 JSON/MD、存档 JSON），不搬家、不改写。既有 `STANDARD.md`（唯一规范原文）与证据文件保持原样；本包与原文冲突时，先停下来报告，再以用户最新裁决为准并回写本包。

## 文件索引

| 文件 | 内容 | 什么时候读 |
|---|---|---|
| `AGENT.md` | 角色、授权分级、硬规则、工作节奏 | 每次启动先读 |
| `WORKFLOW.md` | 端到端流程：每步输入/输出/门槛/异常停步 | 执行任何一步前读对应节 |
| `STANDARD.md` | ID 规范、结构补全、seqid 修法、序列口径、例外记录 | 做裁决与修复时查 |
| `DECISIONS.md` | 全部已签决策清单（结构类、C4 逐类、三堆、处置类） | 遇到已知形态直接套用，不重议 |
| `PITFALLS.md` | 实测教训：现象/成因/处置 | 动手前扫一遍，异常时对照 |
| `CHECKER.md` | C1–C9 含义、白名单规则、回归与存档格式 | 改 checker 或解读结果时读 |
| `README.md` | 本文件：包说明与复用入口 | — |

## 复用入口

- **新物种/新组装进来**：从 `WORKFLOW.md` 第 0 步（入库配对验证）开始，逐级走 G0 审计 → G1 审签 → G2 候选 → G3 验证 → 正式版四步 → G4 发布 → 派生序列。不得跳过配对验证直接标准化。
- **已有物种换新注释版本**：视为新工作单元，从 G0 重进；旧版决策只作证据，不自动继承许可。
- **批量处理同类包**：先代表包试点全程，再另一不同包回归，之后才批量；批量仍逐包过门禁（见 `AGENT.md` 节奏与 `WORKFLOW.md` 批量节）。
- **只修一类问题**（如某类 ID 形式）：查 `DECISIONS.md` 是否已有签决；有则试点一包验证修法、再批量；无则先出形态统计与真实例子，逐项请用户裁决，不自创口径。
- **发布**：永远单独授权。正式版先落 staging，写正式目录 + 更新索引选中项即发布，未经用户明确授权不做。

## 证据来源

本包内容汇总自以下证据（文件名即出处，逐包细节查原文）：

- 规范原文：`STANDARD.md`（合并版）、`AGENT.md`、`PITFALLS.md`、`tasks.yaml`（门禁授权状态）
- 决策记录：`C4_DECISIONS_20261207.md`、`DECISIONS_AND_TESTS_20261204.md`、`EXAMPLES_GLOSSARY_20261204.md`、`SEQ_CONSISTENCY_PLAN_20261204.md`
- 正式版与发布汇总：`formal_pilot_report.md`、`formal_batch_summary_20261208.md`、`formal_seqid_fix_summary_20261209.md`、`formal_filtered_fix_summary_20261209.md`、`litsea_formal_final_summary_20261209.md`、`formal_batch67_summary_20261209.md`、`publish_summary_20261209.md`
- 处置类汇总：`peony_md5_check_20261209.md`、`peony_literature_check_20261209.md`、`ostii_swap_summary_20261209.md`、`species_removal_dendrocalamus_20261209.md`
- 收尾与序列：`gff_closeout_summary_20261209.md`、`derived_seq_summary_20261209.md`、发布版存档 `c1c9_archive_published_20261209.json`

## 脱敏约定

方法文档不记录具体物种名与登录号；案例一律抽象化描述（如“环状细胞器基因组跨原点”“deposit 注释与组装不配对”），数字只保留量级。逐包证据 JSON 是字段清单与实测记录，不受此限，仍在原 run 目录。

## 2026-12-14 更新（审计修复轮）

补入发布后外部审计一轮的经验：独立语法验证（GenomeTools）与内部 checker 互补、P1 无损格式修复、链方向翻转、反式剪接部分序、负链反向互补 N 处理、跨 seqid 完整基因、跨度拉伸与终端填充、无 exon 层注释的 CDS=exon、exon 仅标 CDS 段时的 exon∪UTR 恢复、多蛋白同父级误并、仅 polypeptide 跨度派生 CDS 的求交重建、基因序列 FASTA、双名去重与收尾清理口径。案例全部抽象化，不记录物种名与登录号。

## 2026-12-24 更新（扩库与签署轮）

补入扩库批次与整库签署一轮的经验：READY 特征覆盖判据（防核组装配细胞器注释混过）与整包替换、全形态 ID 碰撞扫描与最小投影、gene 直连 CDS 改挂与派生 mRNA 补层代价、无 exon 层扣包与裁决派生标注、phase 两类例外与假基因 mRNA 口径、G4 签前复测防例外扩围与 gt 双口径明文、竖线 ID 保留规则、selected_gff 索引完整性、扩库筛选口径与新包签署隔离、入库后独立复审固定清单。案例全部抽象化，不记录物种名与登录号。
