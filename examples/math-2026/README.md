# 数学样例 · 2026 年 9 月 1 日至 12 月 14 日

采用 arXiv Atom API 在 2026 年 12 月 14 日 UTC 的公开索引快照。按 math.* 原始标签匹配，含交叉分类，不额外纳入只带 cs.IT 或 math-ph 的论文。最新命中为 12 月 11 日 18:57:42 UTC。下旬补录、审核和分类变动可能影响重新查询的结果。此样例只用于重现当时的计算。

在仓库根目录运行：

```bash
python -m arxiv_rank rank examples/math-2026 --review examples/math-2026/reviewed.csv --out runs/math
```

- papers.jsonl.gz 是筛选后的精简书目。每行依次为 ID、版本、首次提交时间、标题、作者数组、主分类、分类数组。按 ID 共 33,374 篇。标题、作者及分类来自 [arXiv](https://arxiv.org/)，可按 ID 回查原记录。
- snapshot.json 保存查询、分页时间、总数、原始缓存键及精简数据 SHA-256。缓存键为出处记录，原始 XML 和 PDF 不在仓库内。
- reviewed.csv 是经过程序辅助和人工核验的作者与机构对应表。包括 30 个姓名、560 篇不同论文、718 个姓名与论文组合。每行均已核查，空机构表示无法确认。两篇 Hui Zhang 记录采用旧版本。核验链接指向对应的 arXiv 版本。只需精简书目和核验表即可离线计算。
- 共 705 个组合有机构证据，13 个未知。已确认榜的第 20 位为 18 篇，其余未纳入核验的姓名最多 17 篇。Lei Zhang 与佛罗里达大学已有 17 篇，另有 1 篇未定。Shing-Tung Yau 与清华大学已有 15 篇，另有 4 篇未定。补齐后可能改变榜单。
- [预期排行榜](expected.csv)及 473 条明细的文件摘要由 tests/test_workflow.py 核对。这个测试能检查统计是否发生变化，不能验证机构判断本身。欢迎用论文版本链接和明确署名位置提出勘误。

MIT 适用于项目代码。样例提供书目事实与核查记录，未对原论文或第三方内容重新授权。使用数据请遵守 [arXiv 使用条款](https://info.arxiv.org/help/api/tou.html)。
