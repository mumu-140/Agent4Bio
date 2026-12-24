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
## 7. 扩库批次增补（2026-12-24）

- **GSA 通道**：公开 RunInfo 枚举优先于浏览器路线（不绕校验）；
  GSA-only 物种存在，只查 INSDC 假零，定零前查基因组文数据可用性
  （PITFALLS #16）。
- **双投去重**：GSA/INSDC 合并前识别双投只留一份，计数分段报
  （PITFALLS #17）。
- **属级/杂种行**：单型属+双证据才补收，否则不落盘单独计待裁决
  （PITFALLS #18）。
- **漏检与补证**：纯代码标题漏检风险写入 0 行口径，重点物种 facet 补查；
  组织/处理待原文补证时留空标待补，不推断（PITFALLS #19、#20）。
- **0 行口径**：source_label 写明查过来源与未查通道，分开计数
  （PITFALLS #21）；G4 签前逐文件复数，例外清单随签。
