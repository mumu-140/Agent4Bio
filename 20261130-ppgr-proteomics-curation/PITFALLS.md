# 坑表（PITFALLS）

- **#1 接受名先行**：查 taxid 前先解析接受名；清单 taxid 可能是异名或错种，organism 核实以接受名 taxid 为准。
- **#2 全文检索命中只是线索**：EBI Search 拉丁名命中包括摘要提及、对比物种、综述引用；必须拉 project 记录看 organisms 字段（NEWT taxid）核实，不核实不策展。
- **#3 PRIDE 列表接口的 query/filters 不按 organism 过滤**：/projects 的 query 与 filters 参数实测不生效（返回未过滤列表）；枚举走 EBI Search + /search/projects 关键词接口，核实走 /projects/{PXD} 单条记录。
- **#4 近缘种冒名**：同属近缘种的研究会被拉丁名检索带回（如同属不同种）；NEWT taxid 不一致即排除，记去向（属哪个物种），不并入本物种。
- **#5 PARTIAL 提交字段缺失**：submissionType=PARTIAL 的 project 常缺 quantificationMethods 等字段；缺失留空，不从标题猜仪器/定量方式之外的信息；quantification 可由方案文本补词表内词。
- **#6 样本级细节不在 project 记录里**：v2 接口无 assays/samples 端点（404）；样本级信息只在 SDRF 文件（新提交才有）。本 agent 策展到 project 级，不下载原始文件解析 SDRF（另行授权才做）。
- **#7 多 organism 项目**：organisms 含多个物种时（如互作研究），本物种在其中才建行，EVIDENCE.md 记明共存物种。
- **#8 杂交种枚举**：杂交种拉丁名（如「A x B」形式）全文检索常 0 命中；须另查亲本名与杂交名变体，再以 NEWT taxid 核实——亲本种或另一杂交组合的研究不算本杂交种的（实测某试点杂交种以亲本名检索只带回另一杂交组合与模式植物研究，本种确为 0）。
- **#9 自由文本提取必须词表化**：treatment 用「X stress」式宽正则会抓到句子碎片（如「…related to stress」整段）；改受控词表逐词匹配，值只取词本身。genotype 的 cultivar 正则必须大小写敏感（re.I 会让 [A-Z] 失效抓到普通词组），且只接受大写开头的词组。
- **#10 organismParts 混通用细胞词**：「plant cell / cell」常与真实部位并列出现；有真实部位时丢弃通用词，只有通用词时保留。
- **#11 PRIDE 只覆盖自家托管**：PRIDE API 与 EBI Search（pride 域）只索引 PRIDE 托管的数据集；MassIVE/jPOST/iProX/Panorama/PASSEL 托管的 PXD 号在 PRIDE 查不到（实测 404）。枚举必须多源并行，ProteomeCentral 的 GetDataset XML 覆盖全联盟、可逐条核实。
- **#12 ProteomeCentral 无现成按物种枚举接口**：GetDataset 只有逐 ID 的 XML；按物种枚举要走 UI 底层接口或各成员原生检索，探通前不得声称已覆盖全联盟。
- **#13 PRIDE API 间歇性 500**：同一记录时好时坏（2026-11-30 实测 PRD 旧号与个别 PXD 号反复 500）。验证与拉证据必须带重试（3 次退避）；单次失败不得当作"不存在"或"他物种"。
- **#14 来源间 organism 不一致**：同一数据集 PRIDE 与 ProteomeCentral XML 的物种标注可能不同。按来源顺序以 PRIDE 为准（PRIDE 托管的记录）；XML 兜底只用于 PRIDE 查不到的伙伴托管数据集。补枚举时旧登录号在新枚举中"丢失"先查是不是来源分歧或接口故障，不得直接删行。
- **#15 只查 PRIDE 会假零：0 行须多通道交叉**：扩库批次绝大多数物种蛋白组
  为零，但「零」必须经 PRIDE、ProteomeCentral、iProX、MassIVE/jPOST 等
  多通道交叉查过才成立（#11、#12）；只查 PRIDE 的零是没查到。
  0 行 source_label 写明查过的通道清单，汇报时「查过为零（注明通道数）/
  没查到」分开计数，未覆盖通道（如无 PXD 号的 MSV 数据集、SDRF 样本层）
  明示为覆盖缺口，不声称全联盟覆盖。
- **#16 多 organism 面板行待裁决单独计**：过敏原/比较面板类 project 的
  organisms 含多个物种、本物种只是面板成员之一时（见 #7），是否保留
  属口径裁决：保留则在 EVIDENCE 与签署例外清单明示「多 organism 面板行」，
  计数时单独列，不与本物种专属研究混报；未裁决前不擅自删行或扩收同类。
- **#17 杂种/近缘归属不类推**：杂交种、属级登记、近缘种 project 的归属
  逐案核 organism（#4、#8）；某案的保留裁决不构成先例推广到其他物种，
  新情形先报裁决。描述文本直证本种但 organism 字段只到更高分类阶元的
  project，同样待裁决单独计，不直接建行。
- **#18 接口超时/500 不是零**：任一通道超时或间歇 500（#13）时该物种记
  「没查到」并排补查，补查关闭前不得记零、不得进入签署的查过为零计数；
  补查时带阳性对照（已知有数据的物种同通道应命中）证明通道恢复。
