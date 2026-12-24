# 坑表（PITFALLS）

继承自 bulk 转录组与蛋白组 agent 的通用教训，表观组特有项在后。

1. NCBI esearch 的 Count 是 experiment 数不是 run 数，须 efetch runinfo 展开。
2. 先解析接受名再查 taxid：总表 taxid 可能指向异名/错物种。
3. SAMD 号不要走 NCBI efetch（会返回无关数据），用 ENA sample 接口。
4. NCBI taxonomy efetch retmode=json 只回裸 id，查名字用 esummary。
5. ENA portal 按表头解析，不按列序；`result=sample` 给 title/alias/description。
6. GSA 页面有 JS cookie 验证，curl 被拦；不重写/不绕验证 token，走浏览器。
7. 接口间歇 5xx：验证与拉证据带重试（3 次退避），一次失败不等于不存在。
8. 来源分歧以来源顺序靠前者为准，分歧记 EVIDENCE，不静默删行。
9. treatment 必须词表化，不自由正则；genotype 正则大小写敏感。
10. 默认值（control/WT/whole_plant）与样本文本矛盾是语义错误，机械 verify 查不出来，须抽查裁定。
11. 【表观】library_strategy 为提交者自标：Bisulfite-Seq 混有 WGBS/RRBS/EM-seq 亚型，未细分前不拆 assay。
12. 【表观】ChIP 的 input 对照常与 ChIP 样本同 study 出现，target 记 `input`，不要当普通 ChIP 行混报。
13. 【表观】GEO-only 的 ChIP/ATAC 数据集常无 SRA run（只有处理后峰文件），不建行，只记 EVIDENCE 线索。
14. 【表观】runinfo 的 `Sample` 列是 SRS 号，BioSample 属性按 `BioSample` 列（SAMN/SAME/SAMD）查；用错列会让属性层整体落空（试点实测：修前属性层整体落空，修后恢复）。
15. 【表观】esearch 按 [Library Strategy] 枚举只是线索：返回的 experiment 在 runinfo 里可能标成 RNA-Seq/WGS/Hi-C，建行前须以 runinfo 的 LibraryStrategy 复核并排除（试点实测）。
16. 【表观】BioSample 属性名不统一：`chip antibody`（带空格）与 `chip_antibody` 并存，`dev_stage` 比 `developmental_stage` 常见；pick 列表须覆盖变体。
17. 【表观】组蛋白标记正则别用 `\b`：下划线是单词字符，`L_H3K27ac_1` 这类标题里 `\bH3` 匹配不到；用 `(?<![A-Za-z0-9])` / `(?![A-Za-z0-9])` 界定（试点实测）。
18. 【表观】邻近策略排除须留痕：Hi-C 不在本规范五类策略内，枚举命中直接排除；
    strategy=OTHER 且 selection 含 DNase 字样的记录，实测可为线粒体系统发育
    数据而非 DNase-seq——OTHER 不一刀切、也不凭 selection 词建行，
    逐条看 design 定性，排除裁定写 EVIDENCE。
19. 【表观】属级补收判据同转录组：单型属（或等价排他依据）+ 标题与品种/样本
    双证据才补收，标记 `GENUS_VERIFIED` 并在 source_label 记行数；
    无先例不推广。属级行 sample_accession 等字段缺失时先换源补查
    （ENA 超时改走 NCBI runinfo），补不齐的在 default_used 标 unresolved，
    不编号、不静默留空。
20. 【表观】0 行口径标注：扩库批次约八成物种表观为零是常态。0 行 source_label
    写明查过来源（INSDC+GEO+文献，及 GSA 公开检索是否做过）与未查通道
    （GSA 站内浏览器枚举未做时明示）；「查过为零 / 没查到」分开计数。
21. 【表观】先计数后策展，ChIP 物种补真试点：批量先全跑五类策略计数，
    0 行物种使 target 提取与 confidence 分级无从实测；含 ChIP 的物种在
    策展前补一个真试点验证 target 直证提取，再批量。ChIP target 以标题/
    样本描述直证为准，直证率单独报，不用推断补齐。
22. 【表观】基因组文数据可用性必查：INSDC 近零的基因组文驱动物种，
    表观数据可能只在 GSA 或文献补充材料；定零前查基因组文数据可用性，
    文献有数据但登录号未定位的记未决，不写查过为零。
