# STANDARD — 代谢组策展规范 v1（2026-12-02）

## 1. 策展单位
study 级：一行 = 一个 MetaboLights study（MTBLS 登录号）。
样本级信息只在 ISA 样本表完整时才有，本规范不做样本级展开。

## 2. Schema（11 键，与蛋白组同构）
| 键 | 含义 | 取值 |
|---|---|---|
| study_accession | MetaboLights 登录号 | MTBLS* |
| tissue | 组织/器官 | 直证文本规范化；无直证走默认 |
| treatment | 处理 | 受控胁迫词表 + 病原拉丁名感染模式；无直证走默认 |
| genotype | 基因型/品种 | 品种名正则（大小写敏感、Title-Case）；无直证走默认 |
| growth_time | 生育期/时间点 | 直证文本；无则空 |
| platform | 检测平台 | ISA 协议文本中的仪器/平台名（如 LC-MS、GC-MS、NMR 具体型号）；无则空 |
| measurement_type | 测量类型 | targeted / untargeted（ISA assay measurementType）；无则空 |
| technology | 技术类型 | mass spectrometry assay / NMR spectroscopy 等（ISA technologyType）；无则空 |
| default_used | 默认值留痕 | "treatment;genotype;tissue" 顺序，分号分隔，空串=无默认 |
| confidence | 置信度 | H 仅当 tissue/treatment/genotype 三者皆直证；M 其他；空=无行 |
| assay | 组学类型 | 固定 "metabolomics" |

顶层：schema_version=1、source_sha256（对 source/source.tsv）、
source_label="MetaboLights study records (EBI Search + ISA)"、rows。

## 3. 来源与证据层
1. 枚举：EBI Search metabolights 域，organism:"<拉丁名>"。
2. 物种核实：EBI Search organism 字段须与接受名一致（同物异名经
   NCBI taxonomy 接受名映射核实后才收）。
3. 证据：EBI Search 字段（name/description/organism/technology_type）
   + MetaboLights ws ISA（title/description/factors/assays/protocols）
   + ISA 样本表（s_*.txt，经 ws files/download 接口）：Characteristics
   [Organism part/Variant] 与 Factor Value[Treatment/Timepoint] 为
   tissue/genotype/treatment/growth_time 的直证层（2026-12-02 加入）。
4. 枚举只是线索；物种核实不过的一律排除并在 EVIDENCE.md 记原因。

## 4. 默认值纪律（同 bulk/蛋白组）
- 默认仅三项：treatment=control、genotype=WT、tissue=whole_plant，
  且必须在 default_used 留痕（treatment 在前）。
- 缺失 = 空串，永不填 0/null。
- H 仅当 tissue/treatment/genotype 全部直证。

## 5. 字段提取口径
- tissue：标题/摘要/ISA 因子与协议文本中的器官词（leaf/root/fruit/
  seed/flower/stem/bark/berry/grain 等词表）。
- treatment：胁迫词表（drought/salt/cold/heat/pathogen/infection/
  UV/ozone/nutrient 等）+ 病原拉丁双名感染模式。
- genotype：品种正则，大小写敏感，仅 Title-Case 命中。
- growth_time：发育阶段词（seedling/flowering/ripening/days after 等）。
- platform：协议文本中的 LC-MS/GC-MS/UPLC/NMR 及仪器型号原文。

## 6. 门控
G1 试点（6 物种）→ G2 批量（数百物种）→ G3 落盘 → G4 发布，
逐级等用户授权；tasks.yaml 记录授权状态。
## 7. 扩库批次增补（2026-12-24）

- **只计 study**：策展单位为 MTBLS study；MTBLC 化合物记录不建行、
  单独报数。基线混有 MTBLC 的单独计、列签署例外，口径裁决前不改基线
  （PITFALLS #6）。
- **超时补查关闭**：EBI/MetaboLights 超时记没查到，限速补查+阳性对照
  关闭后才记零（PITFALLS #7）。
- **多源定零与 0 行口径**：MetaboLights 与 NGDC OMIX 交叉查过才记
  查过为零，source_label 写明来源范围与未查通道（PITFALLS #8）。
- **子类/杂种待裁决**：脂质组计入与否、杂种 study 归属逐案裁决，
  单独计数、例外清单明示（PITFALLS #9）。
- **签署纪律**：G4 签前逐文件复数对账，例外清单随签，未落盘不计行数。
