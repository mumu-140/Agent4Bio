# 小 RNA 策展 Agent（20261201-ppgr-smallrna-curation）

把一批植物物种的公开小 RNA（miRNA-Seq）元数据策展成一物种一份
`smallrna-metadata.json` + `EVIDENCE.md`，run 级，与转录组/表观组共用核心 schema。

## 怎么做

1. 枚举：NCBI SRA esearch 按 taxid + `miRNA-Seq`[Library Strategy] 拉 experiment 列表（只作线索）。
2. 拉证据：efetch runinfo + BioSample 属性（按 BioSample 列查）+ ENA experiment_title。
3. 策展：逐 run 核 organism（runinfo TaxID）与 strategy（runinfo LibraryStrategy），
   按 STANDARD v1 提取 tissue / treatment / genotype / growth_time。
4. 校验：verify_smallrna.py 机械校验（结构只证明结构，数字仍须亲自复算）。

## 门禁

G1 试点 → G2 批量 → G3 落盘 → G4 发布，每级须用户明确授权。
数据与运行记录不进 git 仓库；落盘位置由 G3 授权时确认。

## 脚本

- `scripts/count_smallrna.py`：计数（esearch）。
- `scripts/pull_smallrna_evidence.py`：拉 runinfo / BioSample 属性 / ENA 标题。
- `scripts/curate_smallrna.py`：策展出 JSON + EVIDENCE.md。
- `scripts/verify_smallrna.py`：校验。
- `scripts/run_batch.py`：批量断点续跑。
