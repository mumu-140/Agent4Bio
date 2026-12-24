# 单细胞转录组策展规范 STANDARD

版本：v4（2026-11-29，平台不作门槛：有单细胞证据但建库方案未写平台名时，platform 记 `unknown` 可晋升，confidence 上限 M；v3 为 2026-11-26 G2 批量复核后修订）。与批量转录组策展规范共用底层规则（来源、默认值、置信度），单细胞部分是新增。

## §0 口径：单细胞分辨率

收录标准是分辨率，不是方法名。

- **单细胞**：一次实验解析到单个细胞或单个核。assay 为 `scRNA-seq` 或 `snRNA-seq`；resolution 为 `single-cell`。
- **单细胞空间**：带空间坐标且分辨率到单个细胞或亚细胞。assay 为 `spatial`；resolution 为 `single-cell` 或 `subcellular`。平台词表：Stereo-seq、MERFISH、Xenium、CosMx、Slide-seq（以及同类单细胞分辨率方法）。
- **spot 级空间**：一个 spot 里混了多个细胞。assay 为 `spatial`；resolution 为 `spot`；spatial 为 true。收进同一份 JSON，但**不计入单细胞**，统计时单独列。平台词表：Visium、GeoMx（以及同类 spot 方法）。
- **时空转录组**：空间加时间，不是独立类型。assay 与 resolution 按上面的空间规则定；时间记在 `growth_time` 里；不在 assay 里另造值。
- **不收**：bulk RNA-seq；scATAC、scDNA、单细胞蛋白组。

平台词表是开放的：新方法出现时按“分辨率是否到单个细胞”归类，词表扩展示例写进 PITFALLS，不改口径。

## §1 Schema：每行 14 个键

`{"schema_version": 1, "source_sha256": ..., "source_label": ..., "rows": [...]}`，每行恰好 14 个键，缺失为空字符串，不写 0、不写 null：

| 键 | 含义 | 取值 |
| study_accession | 研究登录号（BioProject / GSE / GSA 项目号） | 原文 |
| experiment_accession | 实验登录号（SRX / GSM） | 原文 |
| run_accession | 运行登录号（SRR / DRR / CRR）；GEO-only 数据无 run，留空 | 原文或空 |
| sample_accession | 样本登录号（SAMN / SAMD / SAMC / GSM） | 原文 |
| tissue | 组织 | 规范化后小写（见 §4） |
| treatment | 处理 | 规范化后（见 §4） |
| genotype | 基因型 | 规范化后（见 §4） |
| growth_time | 生长时间 / 时间点；时空数据的时间轴记在这里 | 带单位的时间量，无则空 |
| platform | 平台 / 方法 | 受控词表（见下），未知填原文 |
| resolution | 分辨率 | `single-cell` / `subcellular` / `spot` |
| spatial | 是否带空间坐标 | `true` / `false` |
| default_used | 用过的默认值（`;` 分隔，treatment 在前、genotype 在后） | 空或 `treatment` / `genotype` |
| confidence | 置信度 | `H` / `M` / 空 |
| assay | 数据类型 | `scRNA-seq` / `snRNA-seq` / `spatial` |

约束（校验脚本强制执行）：
- `resolution=spot` 的行，assay 必须是 `spatial`；`resolution=single-cell` 或 `subcellular` 的行，assay 不得是 `spatial` 以外的非单细胞值——即 assay 与 resolution 必须自洽（`scRNA-seq`/`snRNA-seq` 对 `single-cell`；`spatial` 对 `single-cell`/`subcellular`/`spot`）。
- `spatial=true` 当且仅当数据带空间坐标；`resolution=spot` 的行 spatial 必为 true。
- `platform` 为空的行不得晋升。`platform=unknown` 是合法值（见 §3.12 与 §4）：有单细胞证据但建库方案未写平台名时记 `unknown`，不得留空冒充。

## §2 来源

- **NCBI SRA 为主**：esearch 计数，efetch runinfo 展开到 run 级。
- **ENA 按 BioProject 补拉**：ENA 与 NCBI 互为镜像但有滞后与漏项，每物种做 diff，逐项解决。ENA 样本（result=sample）的 title / alias / description 一并拉取（`ena_samples.json`）：SRA 记录为空时，描述里常写明基因型、组织、年龄与平台，是高价值证据层。
- **NGDC GSA**：部分数据只在这里（尤其国内空间数据）。GSA 页有 JS 校验，自动化访问会被拦，走浏览器路线；不绕过校验。GSA 无公开元数据查询 API，不编接口。
- **GEO**：空间数据常只有 GEO 有处理后矩阵。GSE 通过 GEO 的 SRA 链接找 run；找不到 run 的，按样本级（GSM）记行，run_accession 留空，EVIDENCE 里注明。
- **CNSA**：部分空间数据只在这里；SRA 查不到不等于没有。
- **文献**：数据可用性声明里的登录号只当线索，须到库里核实后才记。

## §3 方法

1. **NCBI 为主 + ENA 按 BioProject 补拉 + 逐物种 diff**：ENA tax_eq 不可靠（漏 tax_id 为空的提交、漏属级登记、滞后 NCBI），批量须以 NCBI 为主，ENA 按 BioProject 补拉，diff 逐项解决。
2. **先解析接受名再查 taxid**：表上 taxid 可能指到另一个物种（俗名直取第一个 taxid 会查错），批量前先解析接受名。
3. **NCBI esearch Count 计 experiment 不计 run**：须 runinfo 展开。
4. **SAMD 号勿走 NCBI efetch**（会返回无关记录），走 ENA sample API；SAMN 走 NCBI。
5. **单细胞识别**：平台按实验自身的建库方案定（SRA experiment XML 的 construction protocol / design description 为准，其次 ENA 实验标题，再次 BioSample 属性，再次 ENA 样本描述）。library_selection 含 "single cell" 只是线索之一，该值并不稳定；study 标题里的 "single cell" 是研究级描述，绝不能下放到单个实验（一个研究里可能同时有单细胞与空间实验）。文本里出现平台词不等于就是单细胞（见 PITFALLS #13），须有建库 / 样本描述佐证。
6. **snRNA-seq 与 scRNA-seq 分开**：assay 按材料定（核还是细胞），从样本描述判定，不猜。
7. **细胞类型不进元数据**：细胞类型是聚类分析得出的，不是样本元数据；不把文献里的 cluster 标签当样本组织填。
8. **长脚本须可续跑**：增量写、跳过已完成项。
9. **空 run 不策展**：runinfo 中 spots=0、bases=0、无下载路径的 run 是数据未加载的空登记，不得成行；记 excluded（empty run），注明待复查。须在平台判定之前先排除（见 PITFALLS #26）。
10. **跨库重复只留一份**：同一文库在多个库重复登记时（不同前缀登录号、spots/bases 完全一致），按 spots+bases 分组识别，RunHash/ReadHash 可得时用哈希确认（哈希不同则不是重复）；只保留样本元数据最完整的那份登记，其余记 excluded 并写清与哪条重复。规则必须落在脚本里，不能只写文档（见 PITFALLS #23、#27）。
11. **非转录组策略先排除**：LibraryStrategy 为 WGS / ATAC-seq / Hi-C 的 run 不是转录组（包括单细胞 CNV、REPLI-g 基因分型、scATAC），在平台判定之前记 excluded（not transcriptome / out of scope）。策略为 OTHER 的不一刀切，仍按建库方案证据判定（见 PITFALLS #30）。
12. **单细胞证据的判定**：单细胞证据须有文本佐证（建库方案 / 设计 / 标题 / 摘要 / 样本描述出现单细胞、核、原生质体、空间或 scRNA/snRNA 等词）；LibrarySource 为 SINGLE CELL 只是线索，单独出现不算证据（bulk 研究常被误标，见 PITFALLS #37），只有标签的记 unresolved 待人工裁定。文本与标签皆无才记 bulk。**平台不作门槛**（用户 2026-11-29 定）：有单细胞文本证据但建库方案未写平台名时，platform 记 `unknown` 并可晋升，confidence 上限 M，trace 须写清单细胞证据来源与平台缺失原因；无单细胞证据的仍记 unresolved 或 bulk，不得以 `unknown` 混入。空间数据同理：建库方案为空间建库但未写平台名时，assay 记 `spatial`、resolution 按证据定（slides 类记 `spot`），platform 记 `unknown`。

## §4 字段规则

- **tissue / treatment / genotype / growth_time**：与批量规范一致。tissue 逐字转小写、去重编号后缀；treatment 多因子 `;` 连接、主因子在前；genotype 默认 WT 须追踪；growth_time 只收带单位的时间量，词转数字。
- **platform**：归一化到受控词表（10x Chromium、GEXSCOPE、DNBelab、BD Rhapsody、Smart-seq2、Drop-seq、CEL-seq2、Stereo-seq、Visium、MERFISH、Xenium、Slide-seq、CosMx、GeoMx、LCM、MARS-seq2.0、sci-RNA-seq、SPLiT-seq、PIPseq）；词表外的填原文，不编造；有单细胞文本证据但方案未写平台名时填 `unknown`（见 §3.12）。判定顺序：SRA 建库方案 → ENA 实验标题 → BioSample 属性 → ENA 样本描述 / 文献（SRA 记录无平台时，须按实验或按器官对应，不猜）；研究标题不作平台证据。"chromium" 只在非重金属语境下算 10x（"chromium stress"、"chromium and copper" 等是重金属胁迫，须先剔除该语境再匹配）。Smart-seq 试剂盒也用于低投入 bulk：平台判为 Smart-seq2 时须有单细胞佐证（LibrarySource 为 SINGLE CELL，或方案/描述含单细胞分离词），否则记 bulk。
- **resolution**：由 platform 与证据定。单细胞方法 → `single-cell`；亚细胞空间方法 → `subcellular`；spot 方法（Visium、GeoMx、LCM） → `spot`。证据不足时留空，不得晋升。
- **spatial**：带空间坐标为 true，否则 false。
- **treatment / tissue 的标题回退**：BioSample 无该属性时，可从实验标题 / 样本标题按受控词表恢复（treatment：tension/opposite/vertical、oomycete、infected、mock 等；tissue：xylem、root、stem、leaf、fiber、vessel 等；数据集名不是组织，不入词表），trace 须记匹配词；词表外的不猜。treatment 值须清洗（去时间量与 replicate 后缀）；genotype 的 "wild type" 归一为 "WT"。
- **ENA 样本描述回退**：genotype / tissue / growth_time 仍空时，可从 ENA 样本描述补（genotype 按 "genotype X" 模式取，须容忍值前的引号等非字母数字字符；tissue 按受控词表；growth_time 按带单位时间量），trace 须注明来源。只补空字段，不覆盖已有证据。
- **growth_time**：只收带单位的时间量（dpi/hpi 按天/小时计）；标题里的 0h、1dpi 同样可取。
- **default_used**：规范形式，`;` 分隔，treatment 在前、genotype 在后；每个默认值必须可追踪。
- **confidence**：H 只给三字段（tissue、treatment、genotype）都有直接证据的行；其余为 M；无法判断的留空。置信度双向重算（升级与降级都要算）。

## §5 EVIDENCE.md

每物种 `output/<slug>/EVIDENCE.md` 须记：来源（库与查询口径）、计数（单细胞行、单细胞空间行、spot 空间行分开列）、平台 / 分辨率分布、GEO-only 行与 spot 行的说明、校验结果（verify 通过）、备份位置。晋升时追加晋升段（新旧 sha256、改动行数、备份路径）。
## §6 扩库批次增补（2026-12-24）

- **证据冲突处置**：标题与 design/建库描述互相矛盾的行降 `unresolved`，
  不落盘、不计入签署行数，冲突证据原文存管理区待裁决（PITFALLS #39）。
- **属级命中判定不放宽**：属级登记的 Chromium 等平台词命中逐实验核策略与
  建库方案，连锁读长 WGS 排除（PITFALLS #40）；属级补收判据（单型属+双证据）
  只解决物种归属，不替代单细胞证据判定，两道门都过才成行。
- **0 行证明**：记零前须阳性对照（同检索式对已知有数据物种命中）+
  全量 experiment 文本扫描；source_label 写明查过来源与未查通道
  （GSA/CNSA 站内枚举未做时明示），「查过为零 / 没查到」分开计数
  （PITFALLS #41、#42）。
- **近空不凑行**：无单细胞文本证据不以 `platform=unknown` 凑行，
  空表加口径标注即正确产出（PITFALLS #43）。
- **签署纪律**：G4 签前逐文件复数对账；unresolved、未查通道列例外清单
  带例外签署。
