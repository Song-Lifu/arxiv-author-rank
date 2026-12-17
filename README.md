# arXiv Author Rank

**简体中文** · [English](README.en.md) · [查看数学榜](examples/math-2026-08/summary.md) · [MIT](LICENSE) · Python 3.11+ · [![Tests](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml/badge.svg)](https://github.com/Song-Lifu/arxiv-author-rank/actions/workflows/test.yml)

**在你关心的领域和时间段里，哪些作者在 arXiv 上发的预印本最多？** 这个工具生成 Top N 作者排行榜。你可以看到每位上榜作者的发文量、独著数、主要研究分类和每月发文量，也可以逐篇点回 arXiv 核对。

## 为什么要看作者的署名机构？

在 [2026 年 9 月 1 日至 12 月 14 日的数学样例](examples/math-2026/README.md)中，同一批 33,374 篇论文，用两种方法统计，第一名就变了。

| 统计方式 | 排名结果 |
| --- | --- |
| 只看姓名 | Lei Zhang 以 51 篇排第一，Juncheng Wei 以 50 篇排第二。 |
| 核对每篇论文的署名机构 | Juncheng Wei（香港中文大学）以 50 篇排第一。Lei Zhang 拆成多个组，其中佛罗里达大学 17 篇、北京大学 11 篇。 |

工具先按姓名找出可能上榜的作者，再用**姓名 + 论文署名机构**区分同名作者。榜单仍按作者发文量排序，机构用于识别作者。这个办法有局限，同校同名仍可能混在一起，换过单位的作者也可能被分成多组。榜单反映预印本数量，无法衡量研究质量。

## 什么时候需要大模型？

**所有命令都可以不用大模型和 API Key。** 需要判断的是论文里哪个单位对应哪位作者。你可以自己读原文，也可以在这一步请外部大语言模型（LLM）协助。

| 你想做什么 | 程序做什么 | 还需要做什么 |
| --- | --- | --- |
| 复现已有数学榜 | 读取书目和已标注的机构表，重新排名 | 无需联网或下载 PDF |
| 查看新领域的署名榜 | 从 arXiv 获取元数据，按姓名排名 | 留意同名合并 |
| 区分同名作者 | 筛选候选论文，可下载 PDF 并提取机构线索 | 人工或借助 LLM 核对署名，填表后重新排名 |

仓库没有内置模型接口，也不会自动上传 PDF。**数学样例的机构表曾由 OpenAI 大模型结合脚本和 PDF 文本辅助生成，尚未经过独立人工复核。** 9 月起样例有 705/718（98.19%）个姓名与论文组合填有机构，8 月起为 825/838（98.45%）。这是标注覆盖率，归属准确率尚未测量。

## 先离线复现，再比较两份榜单

下载并解压仓库，或用 Git 克隆。进入仓库根目录，使用 Python 3.11 或更新版本。复现只用 Python 标准库。

```bash
python -m arxiv_rank rank examples/math-2026 --top 20 --out runs/names
python -m arxiv_rank rank examples/math-2026 --review examples/math-2026/reviewed.csv --top 20 --out runs/math
```

对比 `runs/names/summary.md` 和 `runs/math/summary.md`。第二条命令多读了一份[机构表](examples/math-2026/reviewed.csv)，应得到 [20 行排名](examples/math-2026/expected.csv)和 473 条作者与论文的关联。想把起点前移到 8 月 1 日，可以复现另一份快照，共 40,388 篇论文，第 20 位有并列，显示 23 行。

```bash
python -m arxiv_rank rank examples/math-2026-08 --review examples/math-2026-08/reviewed.csv --top 20 --out runs/aug
```

## 自己做一份排行榜

### 1. 选领域和时间，先看署名榜

下面查询计算语言学一天内的 Top 3。打开 `runs/nlp/summary.md` 就能看到结果。只想浏览署名榜，可以在这里结束。

```bash
python -m arxiv_rank fetch --cat cs.CL --start 2026-09-01 --end 2026-09-01 --top 3 --out runs/nlp
```

换用任意 [arXiv 分类代码](https://arxiv.org/category_taxonomy)，如 `--cat 'math.*'`。多个分类取并集，如 `--cat cs.LG math.OC`。数学查询加 `--aliases` 可纳入 cs.IT 和 math-ph。重复传入 `--keyword` 要求各关键词都出现在标题或摘要中，忽略大小写，按子串匹配。

### 2. 只下载可能影响排名的论文

arXiv 的结构化元数据通常能提供作者姓名和顺序，机构字段却经常缺失。要按机构区分同名作者，需要回到论文核对。安装 `curl` 和 Poppler 的 `pdftotext`（Ubuntu 可用 `sudo apt install curl poppler-utils`），然后运行下面的命令。

```bash
python -m arxiv_rank prepare runs/nlp --top 3 --pdf-cache cache/pdf --out runs/nlp-review
```

程序从署名榜的入围线开始，包含并列，按论文 ID 去重。PDF 和文本缓存在 `cache/pdf/`。程序用 `pdftotext -layout` 提取文字，在前两页和最后三页查找机构关键词，把线索写入 `runs/nlp-review/review.csv` 的 `Hints` 列。它不会自动给作者分配机构。

省略 `--pdf-cache cache/pdf` 即可只生成表格，按 `PDF` 链接自行查看。下载失败、扫描件或排版错乱时请查看原文。工具不含 OCR。旧版本的署名清楚且与目标作者相符时也可用，请在 `Evidence version` 和 `PDF` 中保留实际依据。

### 3. 核对作者与机构的对应关系

用 UTF-8 打开 `review.csv`，把 `arXiv ID` 列保留为文本。按作者顺序、上标和单位地址核对，避免将致谢或通讯地址直接当作署名单位。

**可选的 LLM 辅助就在这里。** 可以把保留上标的作者和单位片段交给外部模型，要求它逐人列出对应单位、原文依据和不确定项。去掉无关邮箱等个人信息。对照原文检查模型建议后再填表，尤其留意同名、多单位和入围线附近的记录。

| 列 | 填写方式 |
| --- | --- |
| `Institution` | 统一学校或独立机构名称。同一作者明确署名多个单位时复制该行，每行填一个。 |
| `Status` | 未核对保留 `pending`。已处理改为 `checked`。核对后仍无法判断的，留空机构并标 `checked`。 |
| `Review method` | 人工填写 `manual`，大模型协助填写 `ai-assisted`。`checked` 仅表示已处理。 |

### 4. 按姓名和机构重新排名

```bash
python -m arxiv_rank rank runs/nlp --review runs/nlp-review/review.csv --top 3 --out runs/nlp-ranked
```

拆分同名后，入围线可能降低。如果第 N 名有 K 篇，原始篇数至少 K 的姓名都有可能入榜。程序会在缺少必要标注时停止。此时用新目录生成下一批表格，补完后将上条命令的 `--review` 改为新表路径。按需重复。

```bash
python -m arxiv_rank prepare runs/nlp --top 3 --review runs/nlp-review/review.csv --pdf-cache cache/pdf --out runs/nlp-review2
```

换时间窗口时也可以复用已处理的记录，要求规范化姓名、论文 ID 和版本匹配。可用 `--min-count 2` 替代 `--top 3` 手动指定核对门槛。旧表缺少 `Status` 列时默认全部已处理。机构未知的记录不计入机构榜，可能影响名次。

## 怎样复核结果

| 输出文件 | 用途 |
| --- | --- |
| `summary.md` | 排行榜、月份与分类分布、数据检查 |
| `author_ranking.csv` | Top N 含并列、独著、平均合作者、分数和月度篇数 |
| `top_authors_papers.csv` | 每位上榜作者的论文、首次提交时间、分类、原文链接和分数 |
| `identity_audit.csv` | 署名榜中的姓名变体和合作网络线索 |
| `all_pairs.csv`、`unknown.csv` | 姓名与机构组合、计入同名待定记录后的上界、未知机构记录 |
| `snapshot.json`、`papers.jsonl.gz` | 查询参数、分页检查、校验值和精简书目 |

- 按首次提交时间（UTC）筛选，包含首尾日期。作者、标题和分类来自查询时可见的版本。交叉分类计入，多版本和多分类按论文 ID 去重。新投稿有公告延迟，快照只覆盖当时已索引的数据。
- 姓名统一 Unicode NFC、大小写和空白，保留重音和首字母，不自动合并缩写与全名。按普通篇数排名，末位并列全部保留。平均合作者数为各篇作者数减一的平均。
- 每篇有 n 个署名位置，各得 1/n。署名榜中同名位置的分数相加，篇数只计一次。按机构分组时每个姓名与机构组合每篇计一次，得 1/n。多单位论文不可跨组合直接加总。

## 缓存、限制与开发

[arXiv Atom API](https://info.arxiv.org/help/api/user-manual.html) 按周查询，每页最多 1,500 条。达到 30,000 条时按日拆分，单日仍超限则停止。补查分片边界，核对分页、重复、分类、日期和总量。请求串行，间隔至少 3.2 秒，失败退避重试。请避免并发抓取。PDF 按[批量下载指南](https://info.arxiv.org/help/bulk_data.html#play-nice)每批最多四篇，批次间暂停。

网络中断后重跑 `fetch` 可复用缓存。已有快照可用 `rank` 离线复算。刷新索引请同时更换缓存与输出目录，如 `--cache cache/refresh --out runs/refresh`。历史分类需额外核对，长时间段可按年分段检查以降低内存占用。

可选安装 `python -m pip install .`，之后用 `arxiv-rank` 替代 `python -m arxiv_rank`。查看帮助和运行离线测试请使用以下命令。

```bash
python -m arxiv_rank --help
python -m unittest discover -v
```

[反馈问题](https://github.com/Song-Lifu/arxiv-author-rank/issues)时请附复现命令和查询参数。请勿提交 PDF、原始响应、邮箱或未经检查的文本提示。[MIT](LICENSE) 适用于代码。论文版权归原权利人，请遵守 [arXiv 使用条款](https://info.arxiv.org/help/api/tou.html)。
