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
