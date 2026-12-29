# 2028届深港医学求职

[职业路线全景](guide/README.md)　·　[关联数据库](data/careers.sqlite3)　·　[Agent 入口](skills/sz-hk-careers/SKILL.md)

从全景进入赛道，再点单位看具体岗位。共 15 条赛道、87 家单位、118 个岗位方向及研究线索。原表的 93 条记录去重后保留 83 个方向，逐岗调研另增 35 个方向。资料截至 2026 年 12 月 29 日，既往公告不能代表 2028 届正在招聘。

## 新电脑接入

把这段话复制给能联网、能读写本地文件的 Agent。无需 GitHub 账号，也无需全局安装技能。

```text
请接入 https://github.com/icarus0926/sz-hk-med-careers-2028 ，按 README「新电脑接入」下载并自检，读取仓库内的 SKILL.md，全程用中文指导我求职。不要套用示例背景。先一次问完缺少的关键信息，再按我的目标比较两个深港岗位，给出门槛、薪酬依据、年份、原始链接和本周行动。未经我同意，不保存个人信息、不代投。
```

1. **取得项目**　已有本仓库的副本时直接复用，保留本地改动。否则在可写目录执行 `git clone --depth 1 https://github.com/icarus0926/sz-hk-med-careers-2028.git`。没有 Git 时下载并解压 [main.zip](https://github.com/icarus0926/sz-hk-med-careers-2028/archive/refs/heads/main.zip)。遇到同名目录冲突请换一个新目录。
2. **只读自检**　进入含 `career.py` 的目录，先读 [skills/sz-hk-careers/SKILL.md](skills/sz-hk-careers/SKILL.md)。用 Python 3.11 或更新版本运行 `python -X utf8 career.py start`，Windows 可用 `py -3`，macOS 和 Linux 可用 `python3`。确认返回资料日期、赛道和候选岗位。若没有可用的 Python 或终端，直接读[职业全景](guide/README.md)及关联档案，说明使用了阅读版。
3. **开始指导**　心内学博是示例。结合对话，只问尚缺的毕业时间、专业与技能、执业及规培情况、城市和求职优先级。根据回答用 `search`、`company` 和 `compare` 重新筛选。区分个人录用自述、招聘标价和估算，缺少的数字留空。不要把历史岗位说成正在招聘。

## 按方向浏览

| 从岗位决策开始 | 相关档案 |
|---|---|
| [心血管穿戴与健康产品](guide/track/T1.md) | [安克医学产品](guide/company/E06.md#E07) · [OPPO](guide/company/E20.md#E20) · [华为](guide/company/E23.md) · [vivo](guide/company/E28.md#E74) |
| [深港生理信号与穿戴](guide/track/T1.md) | [深圳韶音](guide/company/E83.md) · [香港韶音环球](guide/company/E85.md) · [晨北医学研究实习](guide/company/E88.md#E88) · [香港 COCHE](guide/company/A17.md#M25) |
| [医学影像与信号薪酬](guide/track/T2.md) | [迈瑞个人报价](guide/company/E11.md#E77) · [开立博士校招](guide/company/E79.md#E80) · [科曼评论核对](guide/company/E91.md) · [香港影禾医脉](guide/company/E92.md) |
| [心血管器械与临床评价](guide/track/D1.md) | [麦科田医疗](guide/company/E10.md) · [迈微医疗](guide/company/E13.md) |
| [健康保险](guide/track/I1.md) | [前海再保险](guide/company/E09.md) · [信诺香港](guide/company/E42.md) |
| [乐龄科技与康养硬件](guide/track/T3.md) | [Silver Innovation](guide/company/E44.md) · [拓邦股份](guide/company/E38.md) |
| [社区与机构养老](guide/track/C2.md) | [招商积余医养](guide/company/E29.md) · [泰康之家鹏园](guide/company/E30.md) · [平安好医生](guide/company/E34.md) |
| [医疗人工智能与数字健康](guide/track/T2.md) | [华大深圳](guide/company/M17.md#M24) · [腾讯](guide/company/E22.md) · [香港 Healware](guide/company/E66.md) · [蚂蚁](guide/company/E27.md) · [讯飞](guide/company/E70.md) · [京东](guide/company/E24.md#E71) · [小荷](guide/company/E26.md#E72) |

## 接入后直接指导

已安装技能的用户可在新会话调用 **`$sz-hk-careers`**。也可以告诉能访问项目文件的 Agent **“读这个仓库的 README，开始深港求职指导。”**

Agent 接手时直接运行 `python -X utf8 career.py`，或调用同名技能的 `start`。根据已有画像和实际进度提出两个有区分度的选择、依据与一项本周行动。按需查单位档案，不重复问背景。详细规则见 [SKILL.md](skills/sz-hk-careers/SKILL.md)。

- 可选的 Windows 脚本 [Connect-Agent.cmd](Connect-Agent.cmd) 只在本机已有的 Codex、Antigravity 技能目录建立指向本项目技能的目录联接。重复执行会核对目标，遇到同名冲突停止。首次接入无需运行。
- Python 3.11 标准库即可启动和查询。查看全部参数用 `python -X utf8 career.py help`。不依赖网页、后台进程或外部密钥。
- 支持 MCP 的本地客户端也可使用 `python -X utf8 <仓库绝对路径>/career.py mcp`，stdio 模式已用 mcp 1.27.2 验证。脚本路径作为一个参数传入。
- 只有明确要求保存时才调用 `record`。进度和复盘单独保存在工作区的 `runtime/career-progress.sqlite3`，不进资料库和 Git。

## 数据维护

- [求职者原帖](data/community.json) 共 23 篇，小红书 14 篇、牛客 9 篇。关联 12 家单位，含 17 条面试经历及 9 条录用、选聘或实习机会自述。其中 3 篇同时记录面试和结果。全部数字为资料库累计，不能当作有金额的深港录用数。
- 深圳[京东健康](guide/company/E24.md#E71)的作者确认临床背景硕士、2027 届和工作地，未报薪。[迈瑞](guide/company/E11.md#E77)与[开立](guide/company/E79.md#E79)有个人报数，均缺学历，后者还缺职名。香港有招聘标价。两地均未核到同一人同时披露医学相关硕博、具体对口岗位和录用金额的原帖。
- [讯飞医学研究员](guide/company/E70.md)和[蚂蚁医学专家](guide/company/E27.md)有医学博士背景的面试记录。直博、八年制与学术型博士是不同维度。深圳的[安克医学产品经理](guide/company/E06.md#E07)有当地招聘证明，面试作者未披露工作地。香港尚缺同背景的可核对原帖。
- SQLite 的 `community` 按岗位关联。`fit` 说明匹配的工作内容，`role` 和 `city` 只记录本人实际岗位、地点，`date` 与 `cohort` 区分帖子时间和招聘届别。本人未写金额就不估算。现有 `fresh_phd=1` 的录用记录为 0。小红书笔记按原题、日期和无参数链接保存，直链受限时登录后搜索原题。
- [逐岗调研](data/research.json) 含 161 条岗位与资格引文、73 条薪酬与补贴引文、38 条发展条件引文。共 272 次引用、206 个不同网址。同一网页可支持多项事实，同一招聘编号的多个来源只算一个岗位。
- 59 个方向在逐岗调研中有标价、补贴或平台估计，另 59 个方向没有这类数字。候选人个人报数单独记录在 `community` 中。核对 `research_sources` 和 `jobs.scope` 确定适用的岗位、资历、时间和地点。原表为历史底表，行业标准、实习日薪和社招报价不能填补应届博士薪酬空缺。

- 三份原表分别为[综合秋招](data/2028届心内科学博深港秋招清单.xlsx)、[老年医学](data/2028届深港老年医学与银发经济求职清单.xlsx)、[企业及薪酬](data/2028届深港银发经济企业求职与薪酬.xlsx)。当前没有实时订阅。
- [关联索引](data/index.json) 维护来源、合并规则及薪资关联，[赛道研究](data/tracks.json) 与[岗位辅导](data/coaching.json) 保存编辑内容。更新资料时保留原始出处、年份和薪酬条件，新增行同步更新索引。
- 运行 `python -X utf8 tools/build.py` 重建 SQLite 和指南，依赖 openpyxl 3.1.5。原表调序会触发索引检查。生成后的 Markdown 和 SQLite 不直接编辑。
- `python -X utf8 tools/verify.py` 检查链接、数据关系和关键行为，加 `--mcp` 另测真实客户端调用。测试使用隔离的进度库。
