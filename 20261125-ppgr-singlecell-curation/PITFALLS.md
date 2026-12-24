# 单细胞策展坑表 PITFALLS

从批量转录组策展继承的通用坑只列与单细胞相关的转述，全文见批量 agent 的 PITFALLS；本表只记单细胞特有的与已验证的条目。新增条目须写清：现象、怎么发现的、修复办法。

## 通用（与批量一致，简述）

- **#1 ENA tax_eq 不可靠**：漏 tax_id 为空的提交、漏属级登记、滞后 NCBI。批量以 NCBI 为主、ENA 按 BioProject 补拉、逐物种 diff。
- **#2 NCBI esearch Count 计 experiment 不计 run**：须 runinfo 展开。
- **#3 先解析接受名再查 taxid**：表上 taxid 可能指到另一个物种。
- **#4 SAMD 号勿走 NCBI efetch**：走 ENA sample API。
- **#5 GSA 无公开 API、页面有 JS 校验**：走浏览器路线，不绕过校验、不编接口。

## 单细胞特有

- **#6 library_selection 的 "single cell" 不稳定**：同一平台的数据，有的记录写 "single cell"，有的写常规值。只按该值筛会漏；须结合 study/sample 文本的平台词判定（见 STANDARD §3.5）。
- **#7 Visium spot 是多细胞混合物**：一个 spot 里混了多个细胞，绝不能标成单细胞。resolution=spot、assay=spatial，统计时单列。
- **#8 snRNA-seq 不是 scRNA-seq**：核与细胞是两种材料，assay 必须分开；样本描述没写清的，先留空查证，不猜。
- **#9 GEO-only 空间数据没有 run**：只有处理后矩阵与样本（GSM）时按样本级记行，run_accession 留空；绝不能编一个 run 登录号。
- **#10 SRA 查不到不等于没有**：部分空间数据只在 CNSA 或 GSA；单细胞结论须查过 NCBI、ENA、GSA、GEO、CNSA 后再下。
- **#11 细胞类型是分析产物**：cluster 标签是聚类得出的，不是样本元数据；不把文献里的细胞类型当 tissue 填。
- **#12 时空不是独立 assay**：时空转录组是空间加时间；时间记 growth_time，不在 assay 里另造值。
- **#13 平台词出现不等于单细胞**：文本里出现 "10x" 可能是其他含义（如覆盖度倍数，或 10x 关联读长的 WGS 数据）；须有建库或样本描述佐证单细胞上下文，才算。试点验证：平台词口径未加 RNA-Seq 过滤时混入 WGS 记录，加过滤后排除。
- **#14 组织名须按样本来源定**：单细胞实验的组织是取样组织；解离后分选出的细胞群不是组织，不改 tissue。
- **#15 空间坐标不等于单细胞**：带坐标但分辨率是 spot 的仍是 spot；spatial=true 与 resolution 单细胞是两个独立判断。
- **#16 平台不在 ENA 标题与 BioSample 属性里**：实验标题常只写测序仪与样本名、不写建库平台；平台的权威来源是 SRA experiment XML 的 construction protocol / design description。只查标题与样本属性会把全部实验判成未决。
- **#17 研究级文本不能下放到实验**：study 标题含 "single cell" 不等于该研究下每个实验都是单细胞——一个研究里可能同时有单细胞与空间实验。平台判定须按实验自身的建库方案逐个做。
- **#18 A 口径计数是上界，不是单细胞数**：esearch 的 "single cell" 文本匹配发生在研究级，一个单细胞研究下可能混有 bulk 实验（组织 RNA + bulk 建库试剂盒）。真单细胞数须逐实验按建库方案分类后才定。
- **#19 RiboAmp 是 LCM 的信号，NEBNext 不是 bulk 的充分条件**：LCM 样本先经 RiboAmp 扩增、再用 NEBNext 建库，同一份方案里两者并存。只看 NEBNext 会把 LCM 误判成 bulk；须先查 RiboAmp / microdissection。
- **#20 通用试剂盒说明书不是实验证据**：方案里出现试剂盒说明书原文（如 SMARTer 的通用描述含 "single cell"）不等于该实验就是单细胞；须看实际做了什么（样本是组织还是单细胞、研究本身是不是单细胞研究）。
- **#21 无单细胞证据即排除**：方案、设计描述、研究标题里都没有单细胞证据的实验，不进单细胞 JSON（记 excluded-bulk，写清理由）；有单细胞证据但平台未定的，记 unresolved，须查 GSA / 文献补平台。
- **#22 SRA 记录可能完全没有平台**：有些实验的 construction protocol 为空、design 只写测序仪（如 "ILLUMINA"），ENA 甚至还没有该实验的记录。此时平台只能从文献方法或 ENA 样本描述补，且必须能对应到具体实验（或按器官/样本对应），不能把研究级结论整批套上。同一图谱可能混用两个平台（如一部分器官用一个平台、另一部分用另一个），须逐样本定。
- **#23 同一文库可能在多个库重复登记**：作者把同一批数据分别提交到不同库时，会拿到不同前缀的 run 登录号（如 DRR 与 ERR），但 spots/bases 完全一致。按登录号去重抓不到，须用 runinfo 的 spots+bases 比对识别；重复的只保留一份（优先保留样本元数据更完整的那份登记），其余记 excluded 并写清与哪条重复。
- **#24 属性里的垃圾值不是真值**：cultivar/tissue 等字段可能填 "not applicable"、"not collected"、"missing" 这类占位词。直接用会生成垃圾基因型/组织；须先过滤（视同缺失，走默认值并在 default_used 里记账）。
- **#25 连字符年龄 clean_time 漏检**："5-month-old" 这类连字符写法，数字与单位之间的连字符会让时间正则匹配失败、growth_time 被误判为空。正则须允许数字与单位之间有连字符。
- **#26 空 run（spots=0）不得策展**：runinfo 里 spots=0、bases=0、无下载路径的 run，是数据尚未加载的空登记（常见于刚发布的研究）。直接成行会产出取不到数据的假行，校验也查不出来。须在平台判定之前排除，记 excluded（empty run）并注明待复查；数据加载后可重新策展。
- **#27 去重与空 run 规则必须落在脚本里**：#23 的跨库去重若只写进文档、脚本没实现，批量跑时镜像重复会被误标 bulk 或重复成行。试点复核实测：12 个 run 按 spots/bases/哈希构成 4 组三方镜像（只有 4 个真文库），脚本把其中 6 条误标为 bulk，EVIDENCE 计数也跟着错。去重按 spots+bases 分组、哈希可得时用哈希确认、保留样本元数据最完整的那份；规则写进文档后必须同步进脚本，并用试点数据回归验证（行数、排除构成、校验结果逐项对）。
- **#28 ENA 样本描述是高价值证据层**：SRA 记录为空（无建库方案、属性缺失或垃圾值）时，ENA sample API 的 description 常写明基因型、组织、年龄与平台。拉证据时须一并拉 ENA 样本描述；策展时在 BioSample 属性与标题回退之外用它补字段，trace 注明。描述里的引号可能编码损坏（值被 �� 包裹），提取正则须容忍值前的非字母数字字符，否则会漏检。
- **#29 品种名含平台词**：cultivar 等属性值可能形如 "10X-###-###"（育种编号），命中平台词计数口径。计数只是上界（#18）；策展按建库方案判定，这类记录方案里没有单细胞证据，自然排除——但不要因为计数高就预设该物种有单细胞数据。
- **#30 非转录组策略混入**：单细胞计数口径会命中 scATAC（Multiome 的 ATAC 文库）、单细胞 CNV/WGS、REPLI-g 全基因组扩增分型、Hi-C 等非转录组数据。须按 LibraryStrategy（WGS / ATAC-seq / Hi-C）在平台判定前排除；策略为 OTHER 的不能一刀切（部分单细胞数据登记为 OTHER），仍看建库方案。
- **#31 scRNA/snRNA 缩写与 LibrarySource 是单细胞证据**：方案与研究标题里只有 "scRNA-seq" 缩写、没有 "single cell" 全称时，按全称词表判 bulk 会误杀；证据词须含 scrna/snrna。LibrarySource 为 TRANSCRIPTOMIC SINGLE CELL 本身就是单细胞证据，有此标记的记录不得判 bulk（平台未定则记 unresolved）。
- **#32 DNBelab 与 BD Rhapsody 入词表**：国产单细胞平台（DNBelab C Series、BD Rhapsody）出现在建库方案或标题的 "BD Platform" 等写法里，词表缺失时会把真实单细胞留置 unresolved。已补入词表与平台规则；但平台归属仍须逐实验有证据——只有研究级提示、记录里查不到平台词的，不得凭推测填平台（见 #22）。
- **#33 Smart-seq 试剂盒不等于单细胞**：SMART-Seq Ultra Low Input 类试剂盒也用于低投入 bulk RNA-seq（组织总 RNA、无单细胞分离步骤）。仅凭 kit 名判 Smart-seq2 会把 bulk 策展成单细胞。须有单细胞佐证（LibrarySource 为 SINGLE CELL，或方案含单细胞/核分离、分选等词）才成行，否则记 bulk。
- **#34 "Chromium" 重金属假命中**：重金属铬胁迫研究的 design 里有 "Chromium stress"、"Chromium and Copper Stress" 等字样，会命中 "chromium" 平台词。匹配前须剔除重金属语境（stress/copper/treatment/toxicity 等），只在剩余文本里匹配 10x 的 Chromium。
- **#35 批量手工裁定必须回写脚本**：批量执行中靠人工/agent 手工修正的误判（移出、改判、剔除），若只留在当批文件里、不回写脚本与规范，下一批会原样重犯。每次批量后须把手工裁定的类别逐项编码进脚本并补进 PITFALLS，再用受影响物种回归验证（重跑后与手工版 diff，只允许预期的差异）。
- **#36 平台名缺失不等于非单细胞，但 `unknown` 不是兜底**：有些真实单细胞/空间数据的建库方案只写分离与测序流程、不写平台名（如只写原生质体提取后测序、或空间 slides 建库）。这类记录有单细胞证据（LibrarySource 为 SINGLE CELL、样本描述明示 scRNA/snRNA、或空间建库流程）时，platform 记 `unknown` 可晋升（confidence 上限 M，trace 写明证据）。反过来，没有单细胞证据的记录不得用 `unknown` 混入——证据判定（#31）仍是门槛，平台名只是不再单独作门槛。提交方把 bulk 误标为 SINGLE CELL 的情形存在（建库方案为组织总 RNA 提取），须以方案原文为准排除。
- **#37 LibrarySource=SINGLE CELL 标签单独不算证据**：批量 unresolved 逐 study 裁定实测（2026-11-29）：一批研究 library_source 标为 TRANSCRIPTOMIC SINGLE CELL，但研究摘要/设计/方案/样本描述全是普通 bulk RNA-seq（胁迫时间梯度、转基因株系、激素处理等），没有任何单细胞文本。这类标签多为提交方模板误填。判定须有文本佐证（方案/设计/标题/摘要/样本描述出现单细胞、核、原生质体、空间等词）；只有标签的记 unresolved 待人工裁定，不得直接成行。另：ENA 的 base_count/read_count 平均读长不能区分 bulk 与液滴单细胞（已确认的液滴数据同样显示 300），不要用它做判定。#31 中"LibrarySource 本身就是证据"一句以本条为准修正。
- **#38 混合研究逐实验裁定**：一个研究可同时含基因组、bulk 转录组与单细胞实验（研究标题带 single cell 也不例外）。留置裁定时须逐实验看 design description：单细胞试剂盒（如 PIPseq、10x）成行，poly(A) 普通建库、长读 cDNA 等 bulk 建库排除。研究级标题只能作线索，不能整研究打包判定（见 #13、#22）。
- **#39 证据冲突行降 unresolved，不落盘**：同一研究标题明示单细胞、但 design/
  建库描述是 bulk 式（组织总 RNA、无单细胞分离），或反之，属证据冲突而非
  证据不足。此类行不得凭标题成行、也不得直接判 bulk 删除：降 `unresolved`
  存管理区（不进落盘 JSON、不计入签署行数），附冲突证据原文，待裁决或
  原文补证后再定。签署时 unresolved 单独计数、列入例外清单。
- **#40 属级 Chromium 命中先查是不是连锁读长 WGS**：属级登记下搜到的
  Chromium 记录，实测可全部是 10x 连锁读长（linked-read）WGS 而非单细胞；
  「Chromium」词本身不构成单细胞证据（见 #13、#34）。属级命中逐实验核
  LibraryStrategy 与建库方案，WGS 一律排除并记去向，不得因属级登记
  证据弱就放宽判定。
- **#41 0 行须有阳性对照证明检索有效**：新物种单细胞候选为零时，先用同一
  检索式对已知有单细胞数据的近缘/模式物种跑阳性对照（应能命中数十行量级），
  再对目标物种全量 experiment 做文本证据扫描；对照命中而目标为零，才可记
  「查过为零」。无对照的零只是没查到。
- **#42 0 行口径与未查通道写进 source_label**：GSA/CNSA 无公开枚举接口、
  站内枚举未做时，0 行结论的来源范围只是 INSDC+GEO+文献。source_label
  必须写明该范围与未查通道，汇报时「查过为零 / 没查到」分开计数；
  定稿为零前，国内物种优先补浏览器站内枚举（见 #5、#10）。
- **#43 近空批次不凑行**：扩库批次中绝大多数物种单细胞为零、仅个别物种
  有行是真实格局（基因组文驱动物种公开数据以组装配套 bulk 为主）。
  `platform=unknown` 不是兜底（#36）：无单细胞文本证据不得凑行，
  空表 `rows: []` + 0 行口径标注即为正确产出。
