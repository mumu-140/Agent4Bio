# 批量计划 BATCH_PLAN（单细胞）

版本：v1（2026-11-25）。分组须等试点计数出来后再定；本文件先定流程与晋升规则。

## §1 分组原则

按试点计数的单细胞规模分组：大户单独立组，其余按计数贪心均衡；0 行物种不拉证据、不跑提取。分组表由试点计数生成后补进本文件。

## §2 每物种 6 步

1. 计数：NCBI esearch 单细胞口径 + 平台词口径（见 scripts/count_singlecell.py），记两数。
2. 拉取：NCBI runinfo 展开到 run 级；ENA 按 BioProject 补拉；GSA / GEO / CNSA 按 STANDARD §2 核查；逐物种 diff 逐项解决。
3. 策展：按 STANDARD §4 填 14 键；平台与分辨率有证据才填，无证据留空不晋升。
4. 校验：scripts/verify_singlecell.py 须 PASS。
5. 抽查：抽样核对原始记录（SRA / ENA / GEO 页面），平台与分辨率逐项对。
6. 拟用：写 `pilot/<slug>/expression-metadata.proposed.json` + `trace.json`；不直接写 output/。

## §3 晋升规则

output/<slug>/ 放 expression-metadata.json + EVIDENCE.md + source/<slug>.tsv；晋升用 mv，先备份到 backup/ 再替换，sha256 逐个断言；晋升段追加到 EVIDENCE.md。agent 不直接写 output/。

## §4 报告

批量报告须列：物种数、总行数、单细胞行 / 单细胞空间行 / spot 空间行（分开列）、平台分布、GEO-only 行数、verify 结果、抽查结论。总数亲手重算。
