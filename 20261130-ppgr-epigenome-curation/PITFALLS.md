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
