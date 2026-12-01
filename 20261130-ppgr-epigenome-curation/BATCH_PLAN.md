# 批量计划（BATCH_PLAN）

1. 试点（G1）：少数物种跑通计数 → 证据 → 策展 → 校验，报告口径与字段可得性。
2. 批量（G2，须授权）：其余物种按试点口径并行策展；总数亲手重算；机械校验只证明结构。
3. 落盘（G3，须授权）：JSON 落 `design/data/analysis/<slug>/epigenome/metadata/`，逐文件 sha256 复核，凭证留 review/。
4. 发布（G4，须授权）：未授权前不做。

枚举与核实分开计数：枚举命中数（experiment）、organism 核实后数、排除数（记原因）、run 行数四者分开报，不混报。
