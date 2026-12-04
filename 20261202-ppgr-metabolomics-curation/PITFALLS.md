# PITFALLS — 代谢组策展踩坑记录

（继承 bulk/蛋白组通用 #1–#13：重试、来源顺序、枚举是线索等，此处只记代谢组特有。）

## #1 EBI Search organism 字段可能含同物异名
organism 字段是提交者写法，与接受名不一致时须经 NCBI taxonomy
接受名映射核实，不能直接排除也不能直接收。

## #2 MetaboLights ISA 样本表常为空
ws 接口返回的 ISA 里 samples/sources 可能为空（样本表在独立文件），
不能据此判定 study 无样本信息；本规范只做 study 级。

## #3 加工过程研究混入植物本体代谢
标题/摘要含 wine/winemaking/fermentation 的 study 属于加工过程研究，
与植物本体代谢的口径需用户定夺；试点阶段先统计占比、如实收录并标记，
批量前请用户定范围。

## #4 MassIVE/GNPS 的 MSV 数据集不在覆盖内
无可用枚举 API（同蛋白组 MSV 缺口），不得声称全联盟覆盖。

## #5 Metabolomics Workbench 以人类研究为主
植物命中极少，枚举后逐项核实 organism，不能按标题关键词直接收。
