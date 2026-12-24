# PITFALLS — 小 RNA 策展坑

通用坑（与转录组/单细胞/蛋白组/表观组共用，细节见各 agent）：

1. esearch Count 是 experiment 数不是 run 数；展开必须 efetch runinfo。
2. 先按接受名解析 taxid 再查询；名录表里的 taxid 是未核起点。
3. 接口间歇 500 是常态：重试 3 次、退避；单次失败不等于不存在。
4. 枚举只作线索，逐条核 organism 后才策展。
5. runinfo 的 Sample 列是 SRS；BioSample 属性要按 BioSample 列（SAMN/SAME/SAMD）查。
6. esearch [Library Strategy] 命中与 runinfo LibraryStrategy 可不符，以 runinfo 为准排除。
7. BioSample 属性名有变体（空格版、下划线版并存），pick 时多名并查。
8. 机械 verify 只证明结构；汇报数字必须亲自复算。
9. 缺失记空不记 0；默认值必须在 default_used 里留痕。
10. GEO-only 数据集不建行。
11. GSA 页面有 JS cookie 验证，curl 过不去；走浏览器路线，不绕过验证。
12. 来源之间 organism 结论可分歧：按来源顺序裁定并留痕，不静默丢行。
13. 落盘目录是小写 slug；杂交种 slug 与 design 目录名可能不同，落盘时映射。

小 RNA 特有：

14. strategy 自标不可信：bulk 策展时曾剔除混入的 miRNA 行，说明 miRNA-Seq
    枚举里也会混进非小 RNA 的 run，runinfo 复核不可省。
15. sRNA 文库常混 tRNA/rRNA 片段研究：试点时看 experiment_title 与样本描述，
    若标题明确是 tRNA/rRNA 片段而非 miRNA，记 EVIDENCE 并按口径裁定是否收。
扩库批次增补（2026-12-24）：

16. GSA 公开 RunInfo 可枚举：浏览页 JS 校验仍在（#11），但公开搜索 RunInfo
    下载可按精确名/TaxID 过滤枚举 run 级清单；整物种小 RNA 可全为 GSA-only，
    只查 INSDC 会假零。定零前必查基因组文数据可用性与 GSA 通道。
17. GSA 与 INSDC 双投去重：同一批 run 双投两库时合并前按样本/文库特征
    识别只留一份；计数分「共有/独有/GSA 净增」报，不直接相加。
18. 属级/杂种行待裁决单独计：属级登记、杂交后代（如 F1）的小 RNA 行
    物种归属证据弱于种级登记；补收须单型属+标题与品种/样本双证据
    （同转录组判据），不满足者不落盘、单独计数待裁决，无先例不推广。
19. 纯代码标题漏检风险：GSA 记录标题可为纯项目代码、无物种名与策略词，
    按名/词过滤枚举会漏检。0 行结论须注明此风险，签署前对重点物种
    做浏览器 facet 补查；补查前记「没查到」而非查过为零。
20. 字段待原文补证不编：GSA-only 行的组织/处理常不在 RunInfo 里，
    须回原文补证；补证前字段留空并标待补证，confidence 不给 H，
    不得从研究标题整批下放推断。
21. 0 行口径标注：source_label 写明查过来源（INSDC+GSA 公开枚举+GEO+文献
    等实际范围）与未查通道；「查过为零 / 没查到」分开计数。
