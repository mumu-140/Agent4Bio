# 20261202-ppgr-metabolomics-curation

植物代谢组 study 级元数据策展 Agent。

- 规范：STANDARD.md（v1）
- 踩坑：PITFALLS.md
- 门控与授权：tasks.yaml
- 试点物种：data/pilot_species.tsv
- 脚本：scripts/（count / pull_evidence / curate / verify / run_batch）
- 输出：pilot/<slug>/ 与 batch/<slug>/（metabolomics-metadata.json + EVIDENCE.md + source/）
- 落盘：<元数据目录>/<物种>/metabolomics/metadata/
