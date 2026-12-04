# STANDARD v1 — 小 RNA（miRNA-Seq）策展规范

## 1. 策展单位与范围

- 单位：run 级，一行一个 run。
- 范围：`library_strategy = miRNA-Seq` 的小 RNA 测序。esearch 命中只作线索，
  必须以 runinfo 的 LibraryStrategy 复核；organism 必须以 runinfo TaxID 复核。
- GEO-only 数据集（无 SRA run）不建行，只在 EVIDENCE.md 记线索。

## 2. Schema（11 键）

顶层：`schema_version=1`、`source_sha256`（source/source.tsv 的 sha256）、
`source_label="NCBI SRA runinfo + BioSample attributes"`、`rows`。

每行 11 键：study_accession、experiment_accession、run_accession、sample_accession、
tissue、treatment、genotype、growth_time、default_used、confidence、assay。

- `assay` 恒为 `miRNA-Seq`（与 runinfo LibraryStrategy 一致）。
- 缺失记空字符串，不记 0 / null。
- 与 bulk 转录组共用核心 11 键，无本组学特有键。

## 3. 证据层

按优先级：BioSample 属性（按 runinfo 的 BioSample 列查，不是 Sample 列）→
ENA experiment_title（result=read_experiment）→ SampleName / LibraryName / 样本描述。

## 4. 字段规则

- tissue：优先 BioSample 的 tissue / tissue_type / plant_structure / organism_part /
  body_site / source_name；无则在样本文本里按组织词表匹配。
- treatment：优先 BioSample 的 treatment / stress / condition / experimental_factor
  原文（提交者文本即直证）；无则按胁迫词表匹配。
- genotype：优先 cultivar / genotype / ecotype / variety / strain / isolate，
  去掉开头的 "genotype " 前缀。
- growth_time：age / dev_stage / developmental_stage / growth_stage / time_point。
- 默认值：无直证时 treatment=control、genotype=WT、tissue=whole_plant，
  并在 default_used 里以 ";" 记名（treatment 在前）。
- confidence：tissue / treatment / genotype 三者全有直证才 H；至少一者直证为 M；
  全靠默认则为空。

## 5. 排除规则

- runinfo TaxID 与目标 taxid 不一致 → 排除，记 EVIDENCE.md。
- runinfo LibraryStrategy 不是 miRNA-Seq → 排除（esearch 线索与 runinfo 不符）。

## 6. 落盘

G3 授权后落 `<元数据目录>/<物种>/smallrna/metadata/smallrna-metadata.json`
（目录名为小写 slug；路径以 G3 授权时确认为准）。temp + os.replace 写入，
回读 sha256 与行数复核，凭证写 agent review/landing-<date>/。
