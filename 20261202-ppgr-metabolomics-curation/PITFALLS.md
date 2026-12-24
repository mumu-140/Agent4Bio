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
## #6 化合物记录不是 study：MTBLC ≠ MTBLS
EBI Search 的 metabolights 域的命中混有化合物记录（MTBLC 前缀）与 study
（MTBLS 前缀）；hitCount 大不等于有 study，阳性对照物种的命中可九成以上
是化合物。study 级策展只计 MTBLS，MTBLC 命中数单独报、不建行。
既有基线中若混有 MTBLC 行，属口径待裁决：单独计数、签署时列例外，
不擅自改基线、也不类推新收。

## #7 接口超时不是零：补查关闭才算查过
MetaboLights/EBI 通道超时或无响应时，该物种记「没查到」不记零；
须排补查（间隔限速、逐物种单次请求、带阳性对照证明通道可用，
对照的 MTBLS 数应与既往口径一致），补查全部返回后才可记查过为零。
签署前未关闭的超时项列例外清单，不得混入查过为零计数。

## #8 多源交叉定零
0 行须 MetaboLights（EBI Search）与 NGDC OMIX 等来源交叉查过；
只查一源的零是没查到。source_label 写明查过来源与未查通道，
「查过为零 / 没查到」分开计数；基因组文数据可用性一并核查，
文献有数据但登录号未定位的记未决。

## #9 脂质组/杂种 study 待裁决单独计
脂质组（lipidomics）study 是否按代谢组计、杂交种 study 是否归入亲本种，
都是口径裁决：裁决前单独计数不落盘（或按裁决落盘并在例外清单明示），
不与普通代谢组行混报；一案裁决不推广到其他物种/组学子类。
