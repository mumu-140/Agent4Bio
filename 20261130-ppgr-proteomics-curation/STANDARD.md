# 蛋白组策展规范（STANDARD v2，2026-11-30）

## 1. 产物

每物种一份 `proteomics-metadata.json`（+ `EVIDENCE.md` + source TSV）。JSON 顶层键：`schema_version`（=1）、`source_sha256`、`source_label`、`rows`。每行一个 project（研究）。顶层结构与转录组 agent 对齐。

## 2. Schema（11 键，与转录组共用核心键）

| 键 | 含义 | 规则 |
|---|---|---|
| study_accession | 研究登录号（PXD / MSV / IPX 等来源原生号） | 必填，来源记录原文 |
| tissue | 组织/部位 | organismParts / sampleAttributes 的 organism part；多值 `;` 连接；通用细胞词有真实部位时丢弃；无证据填默认 whole_plant 并记 default_used |
| treatment | 处理 | 受控词表逐词匹配（胁迫词表 + 病原 binomial 感染式）；无证据填默认 control 并记 default_used |
| genotype | 基因型/品种 | cultivar/cv./variety + 大写词组（大小写敏感）；无证据填默认 WT 并记 default_used |
| growth_time | 生长时间/阶段 | 文本证据中的时间或阶段词；无证据留空（不设默认） |
| platform | 质谱平台（仪器） | instruments 字段，多值 `;` 连接；无则留空 |
| quantification | 定量方式 | quantificationMethods + 方案文本词表（TMT/iTRAQ/label-free/SILAC/DIA 等归一）；无则留空 |
| experiment_type | 实验类型 | experimentTypes 字段；无则留空 |
| default_used | 用过的默认值 | `;` 分隔，treatment 在前；无默认填空字符串 |
| confidence | 置信度 | H = tissue/treatment/genotype 都有直接证据；其余 M |
| assay | 组学类型 | 固定 `proteomics` |

与转录组 bulk 的关系：8 键同名同义（study_accession、tissue、treatment、genotype、growth_time、default_used、confidence、assay）；experiment/run/sample_accession 蛋白组 project 级无对应物，不设；platform 与单细胞同位；quantification、experiment_type 为蛋白组特有。缺失一律空字符串，不记 0/null。

## 3. 来源与枚举（按序，逐源枚举、逐条核实）

1. **PRIDE**：EBI Search（domain=pride）拉丁名检索 + PRIDE 关键词检索枚举；/projects/{PXD} 核实 organism（NEWT taxid）。注意 PRIDE 只覆盖自家托管（PITFALLS #11）。
2. **ProteomeCentral**（ProteomeXchange 总门户）：补 MassIVE/jPOST/iProX/Panorama/PASSEL 托管的 PXD 数据集；GetDataset XML 逐条核实（SpeciesList 带 NCBI TaxID）。
3. **MassIVE 原生**：无 PXD 号的 MSV 数据集。
4. **iProX 原生**：IPX 数据集（与 PXD 互引的去重）。
5. **jPOST / Panorama / PASSEL**：量小，顺带覆盖。
6. **植物专门库**：只对名单内对应物种逐个核，不做全量枚举。
7. **SDRF 样本层**（bigbio/sdrf-annotated-datasets）：补字段证据用，不作枚举源。

枚举只是线索；organism 核实（taxid 与接受名一致）后才策展。同一数据集在多源出现时以 PXD 号去重，无 PXD 的以原生号记行并在 EVIDENCE 注明来源。

## 4. 字段提取（分层证据，互不混用）

- tissue：organismParts > sampleAttributes(organism part) > 标题/描述文本。
- treatment/genotype/growth_time：标题、projectDescription、sampleProcessingProtocol、sampleAttributes（非 organism part 键值）；treatment 词表化、genotype 大小写敏感（PITFALLS #9）。
- platform/quantification/experiment_type：结构化字段优先；quantification 可由方案文本补词表内词。
- 每行字段来源记 trace。

## 5. 默认值与置信度

默认值仅 genotype=WT、tissue=whole_plant、treatment=control，记 default_used（`;` 分隔，treatment 在前）。confidence=H 要求三者均有直接证据；否则 M。organism 核实不过的不建行，进 excluded 并记原因与去向。

## 6. 校验

verify_proteomics.py 校验：11 键齐全、assay 固定、default_used 规范形、study_accession 不重复、source_sha256 与 source TSV 一致、顶层结构齐全。
## 7. 扩库批次增补（2026-12-24）

- **0 行多通道定义**：查过为零须 PRIDE + ProteomeCentral + iProX 等
  多通道交叉（§3 来源顺序逐源查过），source_label 写明通道清单；
  只查 PRIDE 的零记「没查到」。覆盖缺口（无 PXD 号的 MSV、SDRF 样本层）
  明示，不声称全覆盖（PITFALLS #15）。
- **待裁决单独计**：多 organism 面板行、杂种/属级/描述直证但 organism
  阶元不足的 project，保留与否逐案裁决，计数与签署时单独列、进例外清单，
  不与专属研究混报、无先例不推广（PITFALLS #16、#17）。
- **超时关闭纪律**：通道超时/500 的物种记没查到并补查，带阳性对照；
  补查关闭前不记零（PITFALLS #18）。
- **签署纪律**：G4 签前逐文件复数对账，例外清单随签。
