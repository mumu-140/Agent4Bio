# 表观组策展规范（STANDARD v1）

## 1. 范围

- 收：library_strategy ∈ {ChIP-Seq, ATAC-seq, Bisulfite-Seq, DNase-Hypersensitivity, MNase-Seq} 的 run。
- 不收：RNA-Seq（bulk/单细胞另有 agent）、miRNA-Seq（小 RNA 另行）、WGS/WXS、AMPLICON、METAGENOMIC（微生物组另行）。
- 策展单位：run 级，一行一个 run。

## 2. Schema（12 键）

与 bulk 转录组统一 11 键 + 表观特有 1 键：

| 键 | 含义 |
|---|---|
| study_accession | BioProject（PRJNA/PRJEB/PRJDB…） |
| experiment_accession | SRX/ERX/DRX |
| run_accession | SRR/ERR/DRR |
| sample_accession | SAMN/SAME/SAMD |
| tissue | 组织（受控提取，无证据留空） |
| treatment | 处理（受控词表，无证据默认 control 并留痕） |
| genotype | 基因型/品种（无证据默认 WT 并留痕） |
| growth_time | 生长时期/时间点（无证据留空） |
| target | 表观特有：ChIP 靶标（组蛋白修饰/转录因子/5mC 等），非 ChIP 或无证据留空 |
| default_used | 用了哪些默认值（";" 分隔，treatment 在前） |
| confidence | H/M/空：tissue、treatment、genotype 三者都有直接证据才 H |
| assay | = library_strategy 原值（ChIP-Seq / ATAC-seq / Bisulfite-Seq / DNase-Hypersensitivity / MNase-Seq） |

顶层：`{"schema_version": 1, "source_sha256": <source TSV 的 sha256>, "source_label": "NCBI SRA runinfo (+ENA sample descriptions)", "rows": [...]}`。
缺失一律空字符串，永不 0/null。

## 3. 来源顺序

1. NCBI SRA（esearch 按 taxid + library_strategy 枚举 → efetch runinfo 拉取）；
2. ENA（按 BioProject 补、按物种差集补；`result=sample` 的 title/description 与 `result=read_experiment` 的 experiment_title 是高价值证据层——ChIP 靶标多在 experiment_title 里）；
3. NGDC GSA（浏览器路线，接口有机器人验证，不绕）；
4. GEO（线索层：GEO-only 无 SRA run 的数据集不建行，只记 EVIDENCE）；
5. 文献（线索层）。

枚举只是线索：建行前逐 run 核 organism（ScientificName/TaxID 与接受名 taxid 一致）。

## 4. 字段规则

- 默认值只许：genotype=WT、tissue=whole_plant、treatment=control，且须在 default_used 留痕（";" 分隔，treatment 在前）。无证据的 growth_time、target 一律留空，不设默认。
- treatment 只认受控胁迫词表 + 文本直接证据，不自由正则猜测。
- genotype 品种名正则大小写敏感（只认 Title-Case 形态），丢通用细胞词。
- target 只从 LibraryName / SampleName / 样本描述里直接出现的名字提取（组蛋白修饰如 H3K27me3、转录因子名、5mC、input 等）；input 对照记 `input`。
- confidence=H 仅当 tissue、treatment、genotype 三者都有直接证据；其余 M 或空（无任何直接证据时空）。

## 5. 计数纪律

枚举数（experiment）、核实后数、排除数（记原因）、run 行数四者分开报，不混报。机械 verify 只证明结构，汇总数字须亲手重算。
## 6. 扩库批次增补（2026-12-24）

- **邻近策略**：Hi-C 排除；OTHER+DNase selection 逐条定性，非 DNase-seq
  的排除留痕（PITFALLS #18）。
- **属级补收**：单型属+双证据才收，标记 `GENUS_VERIFIED`；字段缺失换源
  补查，补不齐标 unresolved 不编号（PITFALLS #19）。
- **0 行口径**：source_label 写明查过来源与未查通道，「查过为零 / 没查到」
  分开计数（PITFALLS #20）；定零前查基因组文数据可用性（PITFALLS #22）。
- **批量节奏**：先全物种计数，含 ChIP 物种补真试点验证 target 直证提取
  后再策展；target 直证率单独报（PITFALLS #21）。
- **签署纪律**：G4 签前逐文件复数对账，属级补收与未查通道列例外清单。
