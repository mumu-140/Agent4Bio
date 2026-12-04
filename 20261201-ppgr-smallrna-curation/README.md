# 小 RNA 策展

把一批植物物种的公开小 RNA（miRNA-Seq）元数据策展成一物种一份
`smallrna-metadata.json`，run 级，与转录组/表观组共用核心 schema。

四级门禁：G1 试点（少数物种跑通全流程）→ G2 批量 → G3 落盘 → G4 发布，
每级须明确授权后执行。落盘位置：`<元数据目录>/<物种>/smallrna/metadata/`
（G3 执行时须先确认落盘路径）。

规范见 STANDARD.md，坑见 PITFALLS.md，脚本在 scripts/。
