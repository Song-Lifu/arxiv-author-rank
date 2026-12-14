# arxiv-author-rank

[![Tests](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml/badge.svg)](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml) · [MIT](LICENSE) · Python 3.11+

[8 月起数学榜](examples/math-2026-08/summary.md) · [9 月起复现样例](examples/math-2026/README.md) · [反馈问题](https://github.com/Song-Lifu/arxiv-author-rank/issues)

Compare arXiv publication counts by normalized name or by name and reviewed institution. Python 3.11+, standard library only. Run the example offline with the first command below.

按学科、日期和关键词统计 arXiv 发文量。可先看署名榜，再按论文中的作者单位拆分同名署名。每个排名都能追溯到论文 ID 和计数明细。

## 机构标注来源与准确性

**运行代码无需大模型或 API Key。** 数学样例中的机构对应表由 OpenAI 的大语言模型助手结合脚本和 PDF 文本判读生成，尚未经过独立人工复核。复现命令直接读取这张表，程序不会重新识别机构。8 月样例的 825/838（98.45%）及 9 月样例的 705/718（98.19%）均为填有机构的署名与论文组合占比，机构归属准确率尚未测量。

新领域的署名统计可以自动完成。机构榜需要有人核对原文，或使用外部工具辅助标注后再复核。尤其要检查同名、多单位、上下标错位及第 N 名附近的记录。程序只校验数据一致性、覆盖范围和计数，无法发现所有错误归属。

## 一条命令复现数学榜

下载并解压仓库，或用 Git 克隆。进入仓库根目录后执行以下命令，无需安装依赖、申请 API 密钥或下载 PDF。

```bash
python -m arxiv_rank rank examples/math-2026 --review examples/math-2026/reviewed.csv --out runs/math
```

输出在 `runs/math/`。预期得到 20 行排名、473 条论文关联，第一行是 Juncheng Wei 与香港中文大学的 50 篇。查看[样例口径和数据来源](examples/math-2026/README.md)及[预期排名](examples/math-2026/expected.csv)。不带 `--review` 时按规范化署名统计。

将起点前移至 8 月，另一个已归档的样例可复现 40,388 篇论文的机构榜。第 20 个位置有并列，共 23 行。

```bash
python -m arxiv_rank rank examples/math-2026-08 --review examples/math-2026-08/reviewed.csv --top 20 --out runs/aug
```

## 换一个领域

例如查询 2026 年 9 月 1 日计算语言学的前 10 个署名。

```bash
python -m arxiv_rank fetch --cat cs.CL --start 2026-09-01 --end 2026-09-01 --top 10 --out runs/nlp
```

多个分类取并集。多次指定关键词，要求每个关键词都出现在标题或摘要中，不区分大小写，按子串匹配。

```bash
python -m arxiv_rank fetch --cat cs.LG math.OC --keyword gradient --keyword stochastic --start 2026-10-01 --end 2026-10-31 --top 10 --out runs/optimization
python -m arxiv_rank rank runs/optimization --top 5 --out runs/optimization-top5
```

使用 [arXiv 分类代码](https://arxiv.org/category_taxonomy)。学科通配符要加引号，例如 `--cat 'math.*'`。加 `--aliases` 可为数学查询扩展 cs.IT 与 math-ph。查询日按 UTC 首次提交时间，包含首尾日期。分类、标题和作者来自查询时可见的版本。交叉分类计入，多个版本和分类按 ID 去重。

只需署名榜时，到这里即可。重复运行可用 `python -m pip install .` 安装命令行工具，之后用 `arxiv-rank` 替换 `python -m arxiv_rank`。样例文件仍使用仓库内路径。

## 按姓名和机构统计新领域

1. 可以直接指定目标名次，让程序结合现有标注计算下一批候选范围。

```bash
python -m arxiv_rank prepare runs/nlp --top 3 --out runs/nlp-review
```

也可以手动指定最低发文量，与上面的自动方式任选其一。例如查询中有多个署名发文 3 篇，先准备至少 3 篇的候选表。

```bash
python -m arxiv_rank prepare runs/nlp --min-count 3 --out runs/nlp-review
```

如需辅助提取，安装 curl 和 Poppler 的 pdftotext，在上条命令运行前加上 `--pdf-cache cache/pdf`。工具只下载候选论文，从首页和末页附近提取带机构关键词的文本提示。PDF 下载遵循 [arXiv 批量指南](https://info.arxiv.org/help/bulk_data.html#play-nice)，每批最多四篇，批次之间暂停。PDF 不会自动上传到任何服务。

2. 用 UTF-8 编辑 `runs/nlp-review/review.csv`，将 ID 列保留为文本。按作者顺序、上标、地址和邮箱逐篇确认。把统一后的学校或独立机构名填进 Institution，Status 从 pending 改为 checked。核查后仍无法确定时，机构留空并标 checked。未核查的保留 pending。Review method 列可填 manual（人工判读）、ai-assisted（大模型参与判读）或其他来源，复用记录时会保留。checked 仅表示该行已处理，不代表独立复核。Hints 仅供查找，不能证明归属。旧版可用，记录对应的 Evidence version 与 PDF 链接。同一作者有多个明确署名单位时复制一行，每行填一个。不要将致谢和当前通讯地址直接当作署名机构。

3. 计算机构榜。这里以 Top 3 为例。

```bash
python -m arxiv_rank rank runs/nlp --review runs/nlp-review/review.csv --top 3 --out runs/nlp-institutions
```

每组的篇数都不会超过同名署名的总篇数。如果当前第 N 名为 K 篇，所有原始篇数至少 K 的署名都要核查，包括并列。缺少核验时程序会停止并给出阈值。可用同一个 `--top` 配合 `--review` 及新的输出目录继续核查，直到覆盖所有可能入榜的署名。下面的命令把阈值降到 2，复用已核查的姓名、论文 ID 和版本完全匹配的决定。换时间窗口时也可复用。

```bash
python -m arxiv_rank prepare runs/nlp --min-count 2 --review runs/nlp-review/review.csv --out runs/nlp-review2
```

填完新增记录后以新表运行 rank。核验表不会被 prepare 覆盖。已核查但机构未知的论文不计入机构榜，可能改变最终名次。代码缺省把不含 Status 列的旧版核验表视为已核查。

## 结果与复核

| 文件 | 用途 |
| --- | --- |
| summary.md | 排行榜、月度和分类分布、数据检查 |
| author_ranking.csv | 含并列的 Top N、独著、平均合作者、分数及月份 |
| top_authors_papers.csv | 作者、分类、首次提交时间、原文及分数明细 |
| all_pairs.csv、unknown.csv | 机构榜的候选组合、同名待定上界和未确定记录 |
| identity_audit.csv | 署名榜的变体与合作网络提示 |
| snapshot.json、papers.jsonl.gz | 查询参数、页数、时间、校验值及筛选后的精简书目 |

按 NFC、大小写折叠和空白统一姓名，保留重音与首字母。排名使用普通发文量，同分并列。每篇 n 个署名位置各获 1/n。署名榜将同名位置的分数相加，篇数只计一次。机构榜每个姓名与机构组合每篇计一次和 1/n，多单位时不可跨组合加总。平均合作者为各篇作者数减一的平均。姓名和机构都相同仍可能有多人，同一人换单位也会分组。

## 缓存和限制

- [Atom API](https://info.arxiv.org/help/api/user-manual.html) 按周抓取，每页最多 1,500 条，达到 30,000 条时按日切分，单日仍超限则中止。补查分片交界的最后一分钟。校验分页、重复、分类、日期和全期总量。请求串行，间隔至少 3.2 秒，失败退避重试。避免同时启动多个抓取进程。
- 网络中断后重跑 fetch，复用默认 cache 目录。已生成的快照可用 rank 离线复算。刷新公开索引时同时指定新目录，例如 `--cache cache/refresh --out runs/refresh`。建议每次统计使用单独输出目录。
- 新投稿有公告延迟，日期覆盖只能代表已索引数据。核验主要针对现代分类，历史分类和超长时间跨度可按年分段检查。运行内存随论文数量增长。
- 不要提交本地 PDF、原始响应、个人邮箱或未经检查的提取提示。代码使用 [MIT](LICENSE)，论文版权归原权利人。请遵守 [arXiv 使用条款](https://info.arxiv.org/help/api/tou.html)。

## 开发与测试

```bash
python -m unittest discover -v
python -m arxiv_rank --help
```

测试离线运行，包括时间边界、去重、分数、并列、未完成核验保护、跨窗口复用、快照损坏检测和数学榜复现。贡献新样例时请附查询参数、来源、核验口径和可重复运行的命令。
