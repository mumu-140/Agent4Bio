# 20261202-ppgr-metabolomics-curation

植物代谢组 study 级元数据策展 Agent。

- 规范：STANDARD.md（v1）
- 踩坑：PITFALLS.md
- 门控与授权：tasks.yaml
- 试点物种：data/pilot_species.tsv
- 脚本：scripts/（count / pull_evidence / curate / verify / run_batch）
- 输出：pilot/<slug>/ 与 batch/<slug>/（metabolomics-metadata.json + EVIDENCE.md + source/）
- 落盘：<元数据目录>/<物种>/metabolomics/metadata/
## 更新（2026-12-24）

扩库批次经验已补入：PITFALLS #6–9（MTBLC 化合物≠MTBLS study、
超时不是零须补查关闭、多源交叉定零、脂质组/杂种待裁决单独计），
STANDARD §7 为对应规范增补。
