"""将求职数据库导出为职业全景、赛道研究和单位档案。"""

import json
import re
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

_PRIORITY = (
    "主投",
    "先问",
    "先核资质",
    "按技能投",
    "按成果投",
    "条件投",
    "转向时投",
    "备选",
    "关注",
    "积累后",
    "后续目标",
    "外地样本",
    "专业受限",
    "暂缓",
)
_RANK = {name: i for i, name in enumerate(_PRIORITY)}
_HOME = "[职业全景](../README.md)"
# 这些原日历条目可直接用于对应岗位。签证、资助等跨岗位参考留在原表。
_EVENTS = {
    "MT06",
    "MT07",
    "MT08",
    "MT09",
    "MT11",
    "MT12",
    "AT06",
    "AT07",
    "AT08",
    "AT09",
    "AT10",
    "AT13",
}


def _text(value):
    """将外部资料转成单行文本，避免破坏表格、链接和标题。"""
    s = escape(" ".join(str(value or "").split()), quote=False)
    return re.sub(r"([\\\[\]|*_\x60~])", r"\\\1", s)


def _source(label, url):
    url = (url or "").strip()
    if not url or urlsplit(url).scheme not in {"https", "http"}:
        return _text(label)
    href = quote(url, safe=":/?#@!$&'*+,;=%~_-")
    return f"[{_text(label or '查看原文')}]({href})"


def _index(rows):
    return {row["id"]: row for row in rows}


def _group(rows, field):
    result = defaultdict(list)
    for row in rows:
        result[row[field]].append(row)
    return result


def _job_link(job, orgs, short=False, root=False):
    name = orgs[job["org"]]["name"]
    if not short:
        name = f"{name}　{job['title']}"
    prefix = "" if root else "../"
    return f"[{_text(name)}]({prefix}company/{job['org']}.md#{job['id']})"


def _track_link(track):
    return f"[{_text(track['name'])}](../track/{track['id']}.md)"


def _write(path, lines):
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")


def _overview(meta, tracks, orgs, groups, anchors):
    profile = meta.get("profile", {})
    primary = {key: i for i, key in enumerate(meta.get("primary", []))}
    jobs = [j for group in groups.values() for j in group]
    lines = ["# 2028届深港医学职业全景", ""]
    if meta.get("asof"):
        lines.extend([f"资料整理至 {_text(meta['asof'])}。投递前请查当届公告。", ""])
    if profile:
        lines.extend(
            [
                "**示例求职背景**　以下建议以这组条件为起点，可按你的经历重新筛选。",
                "",
                "。".join(
                    _text(profile[k]).rstrip("。")
                    for k in ("毕业届别", "背景", "偏好")
                    if profile.get(k)
                )
                + "。",
                "",
            ]
        )
        if profile.get("临床"):
            lines.extend([_text(profile["临床"]), ""])
    lines.extend(
        [
            "## 先看哪条路",
            "",
            "- **想把心内科研转成产品经验**　先比较心血管器械、穿戴和检验诊断，优先找能独立设计验证方案的岗位。",
            "- **想延续基础研究**　从心血管机制、血管衰老切入，按自己能独立完成的实验和分析选择团队。",
            "- **想进入银发经济**　先看直接服务长者的社区、照护和乐龄科技，再比较慢病监测、健康险与医学事务。",
            "- **想保留临床选择**　先确认专业、住培路径和定科条件，再与纯科研或企业机会比较。",
            "",
            "## 银发经济和大厂从哪几家开始",
            "",
            "- **把医学研究做成产品**　[安克医学产品](company/E06.md#E07)、[华大智造研发](company/E08.md)、[迈瑞临床评价](company/E11.md)、[惠泰心血管器械](company/E63.md)和[联影科研合作](company/E69.md)。拿[麦科田的博士校招价](company/E10.md)作同岗比较起点。",
            "- **直接服务长者**　[招商积余社区医养](company/E29.md)、[泰康之家鹏园](company/E30.md)、[平安好医生居家照护](company/E34.md)和[香港 Silver Innovation](company/E44.md)。逐项核实执业、经验及当期空缺。",
            "- **把研究转到保险或数字健康**　[前海再保险](company/E09.md)、[香港信诺](company/E42.md)、[平安健康险实习](company/E68.md)和[香港 Healware](company/E66.md)。",
            "- **看医疗 AI 岗位与原帖**　深圳先看[华大医学 AI 与多组学](company/M17.md#M24)和[腾讯天衍](company/E22.md#E22)。面试可对照[讯飞医学博士经历](company/E70.md)、[京东健康产品](company/E24.md#E71)、[小荷模型评测](company/E26.md#E72)、[蚂蚁健康](company/E27.md)和[阿里健康](company/E25.md)。",
            "- **看运动健康和智能穿戴**　[安克医学产品](company/E06.md#E07)、[OPPO](company/E20.md#E20)和[vivo](company/E28.md#E74)有候选人面经。[华为](company/E23.md)、[小米](company/E21.md)和[荣耀](company/E19.md)可核对招聘要求。",
            "- **比较深港医学硕博薪资**　个人披露见[迈瑞医学信号](company/E11.md#E77)、[开立超声业务](company/E79.md#E79)和[京东健康产品](company/E24.md#E71)。前两份缺学历，后一份缺金额。先核对工作内容，再看招聘方标价。",
            "- **查对口招聘标价**　深圳看[晨北医学研究实习](company/E88.md#E88)、[开立博士校招](company/E79.md#E80)和[韶音研究员](company/E83.md#E83)。香港分开看[韶音博士研究员](company/E85.md#E85)、[韶音本研校招](company/E85.md#E86)和[心血管工程博士后](company/A17.md#M25)。",
            "",
            "## 赛道与单位",
            "",
            (
                f"共 {len(tracks)} 条赛道、{len(orgs)} 家单位、{len(jobs)} 条去重后的岗位与研究线索。"
                "表中数字按岗位统计，长者专属岗位已计入所在地。"
            ),
            "",
            (
                "点击赛道比较岗位，点击单位直接查看对应岗位的薪酬、发展和投递准备。"
                "最后一列优先列出建议先查的单位，其他赛道选取代表案例。"
            ),
            "",
            "| 领域 | 赛道 | 深圳 | 香港 | 异地或待核 | 长者专属 | 先看这些单位 |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for key, track in tracks.items():
        group = groups[key]
        sz = sum(j["city"] == "深圳" for j in group)
        hk = sum(j["city"] == "香港" for j in group)
        older = sum(bool(j["exclusive"]) for j in group)
        picks = sorted((j for j in group if j["id"] in primary), key=lambda j: primary[j["id"]])
        examples = [j for j in group if j["id"] in anchors[key]]
        chosen = picks or (examples or group)[:1]
        links = "、".join(_job_link(j, orgs, short=True, root=True) for j in chosen)
        lines.append(
            f"| {_text(track['area'])} | [{key} {_text(track['name'])}](track/{key}.md) | "
            f"{sz} | {hk} | {len(group) - sz - hk} | {older} | {links} |"
        )
    if meta.get("uncovered"):
        lines.extend(
            [
                "",
                "**尚缺单位样本的方向**　"
                + "、".join(meta["uncovered"])
                + "。保留在全景中，不计入有证据的赛道。",
            ]
        )
    if profile.get("未知"):
        lines.extend(["", "**影响选择的待确认项**　" + _text(profile["未知"])])
    return lines


def _track_page(track, jobs, orgs, evidence):
    lines = [
        f"{_HOME}　／　{_text(track['area'])}",
        "",
        f"# {_text(track['name'])}",
        "",
        _text(track["market"]),
        "",
        "## 从招聘样本看岗位分工",
        "",
        _text(track["analysis"]),
        "",
        "## 如何判断是否适合",
        "",
        f"- **与心内学博的匹配**　{_text(track['fit'])}",
        f"- **需要核实**　{_text(track['risk'])}",
        f"- **发展方向**　{_text(track['path'])}",
        f"- **准备时间**　{_text(track['when_to_apply'])}",
        "",
        "## 岗位比较",
        "",
        "按投递建议排序。点击岗位看单位档案，每行附首条来源，其他批次与限制见档案。往届先例需按当届条件复核。",
        "",
        "| 单位与岗位 | 地点 | 建议 | 线索类型 | 岗位条件或业务线索 | 薪资证据 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for j in jobs:
        key = j["id"]
        tag = "，长者专属" if j["exclusive"] else ""
        summary = _text(j["summary"])
        if evidence[key]:
            item = evidence[key][0]
            summary += "　" + _source(item["label"], item["url"])
        lines.append(
            f"| {_job_link(j, orgs)} | {_text(j['city'])} | {_text(j['priority'])} | "
            f"{_text(j['stage'])}{tag} | {summary} | {_text(j['scope'])} |"
        )
    return lines


def _when(job, track):
    stage = job["stage"]
    if job["priority"] in {"专业受限", "暂缓"}:
        return "新一届公告发布后先复核硬性条件。若限制未变，暂不作为应届投递目标。"
    if stage == "2028入组线索":
        return "2027年先向团队核对申请截止日和经费，再按计划入组时间倒推答辩、发证和到岗安排。"
    if stage == "异地样本":
        return "只考虑深港时，先等本地同类岗位发布。接受异地再核对具体工作地和申请批次。"
    if stage == "实习先例":
        return "2027年上半年先问在读资格、到岗天数和工作地。秋招时另查全职名额与转正条件。"
    if job["priority"] in {"积累后", "后续目标"}:
        return "先积累对应实务经验，再按社招要求申请。毕业前可确认在读研究能否计入相关年限。"
    if stage == "研究或业务线索":
        return "2027年先核对团队是否有对应岗位、工作地和毕业年份要求，再按新公告安排申请。"
    return _text(track["when_to_apply"])


def _calendar(job, events):
    selected = {e["id"]: e for e in events if e["id"] in _EVENTS}
    if "AT09" in selected:
        selected.pop("MT09", None)
    if job["id"] == "M07":  # 同批日历所引的是另一家医院的招聘简章。
        selected.pop("MT11", None)
    return "、".join(
        _text(f"{e['period']} {e['action']}")
        for e in sorted(selected.values(), key=lambda row: (row["period"], row["id"]))
    )


def _citations(refs):
    return [
        f"- {_text(r['detail'])}　{_source(r['label'], r['url'])}（{_text(r['period'])}）" for r in refs
    ]


def _pay(job, refs, payments):
    lines = ["**" + _text(job["scope"]) + "**", "", *_citations(refs)]
    if not refs:
        lines.append("- 先问招聘方能否按博士定级，再核对固定工资、发薪月数和奖金。")
    for p in payments:
        if p["kind"] != "参照":
            continue
        kind = "行业参照"
        currency = (
            ""
            if re.search(r"人民币|港元", p["amount"])
            else (
                "港元"
                if p["label"].startswith("香港")
                else "人民币"
                if p["label"].startswith("深圳")
                else ""
            )
        )
        amount = (currency + " " + _text(p["amount"])).strip()
        scope = _text(p["scope"])
        if p["id"] == "P14":
            scope = scope.replace("同清单", "深圳市人社局2025年紧缺岗位清单")
        tip = _text(p["tip"]).removeprefix("按香港惯常月薪理解，")
        lines.append(
            f"- **{kind}（{_text(p['tier'])}）**　{_source(p['label'], p['url'])}，{amount}。"
            f"{scope}{tip}"
        )
    if any(p["kind"] == "参照" for p in payments):
        lines.append("- **比较口径**　行业数据只作同职级对照。不能据此推算本单位起薪或晋升后的收入。")
    return lines


def _community_lines(posts, kind):
    records = [r for r in posts if r["type"] == kind]
    if not records:
        return []
    if kind == "offer":
        title = "候选人披露的录用与实习机会"
        field = "进度与薪酬披露"
        note = "先看本人披露的工作地、专业与学历。实习、录用和签约分开看，提问和估价不算报价。"
    else:
        title = "求职者面经"
        field = "实际面试经历"
        note = "按原帖概括问题与流程。下文的模拟题根据求职方向另拟。"
    lines = [
        "",
        f"### {title}",
        "",
        note,
        "",
        f"| 工作地及实际岗位 | 届别及学历 | {field} | 证据限制 | 原帖及发帖时间 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in records:
        link = _source(r["source"] + " · " + r["title"], r["url"])
        access = "" if r["access"] == "原页或公开索引" else "<br>" + _text(r["access"])
        degree = "学历未披露" if r["degree"] == "未披露" else _text(r["degree"])
        cohort = "届别未披露" if r["cohort"] == "未披露" else _text(r["cohort"])
        if r["fresh_phd"]:
            degree = "**" + degree + " · 应届自述**"
        lines.append(
            f"| {_text(r['city'])}<br>{_text(r['role'])} | {cohort}<br>{degree} | "
            f"**{_text(r['fit'])}**<br>{_text(r['detail'])} | **{_text(r['basis'])}**　{_text(r['limit'])} | "
            f"{link}<br>{_text(r['date'])}{access} |"
        )
    return lines


def _job_page(job, track, evidence, payments, events, posts):
    tag = "　长者专属" if job["exclusive"] else ""
    lines = [
        f'<a id="{job["id"]}"></a>',
        "",
        f"## {_text(job['title'])}　`{job['id']}`",
        "",
        (
            f"{_track_link(track)}　{_text(job['city'])}　**{_text(job['priority'])}**　"
            f"{_text(job['stage'])}{tag}"
        ),
        "",
    ]
    refs = _group(evidence, "topic")
    lines.extend(["### 招聘与资格", "", *_citations(refs["job"])])
    lines.extend(
        [
            "",
            "### 医学相关硕博薪酬与对照样本",
            "",
            *_pay(job, refs["salary"], payments),
            *_community_lines(posts, "offer"),
            "",
            "### 三至五年发展",
            "",
            *(_citations(refs["next"]) or ["- 未找到足以说明本岗位晋升条件的公开资料。"]),
            "",
            f"- **路径建议**　{_text(job['growth'])}",
            f"- **长期选择**　{_text(track['path'])}",
            f"- **比较录用条件**　{_text(track['risk'])}",
            "",
            *_community_lines(posts, "interview"),
            "",
            "### 求职准备",
            "",
            f"- **先做这件事**　{_text(job['prep'])}",
            f"- **申请时间建议**　{_when(job, track)}",
        ]
    )
    calendar = _calendar(job, events)
    if calendar:
        lines.append("- **个人准备建议**　" + calendar)
    lines.extend(
        [
            "- **投递前核实**　" + _text(job["checklist"]),
            f"- **简历与作品**　{_text(job['resume'])}",
            f"- **模拟面试**　{_text(job['interview'])}",
            f"- **面试反问**　{_text(job['ask'])}",
            "",
        ]
    )
    return lines


def _company_page(org, jobs, tracks, evidence, payments, events, posts, asof):
    lines = [_HOME, "", f"# {_text(org['name'])}", ""]
    if org["aliases"] and org["aliases"] != org["name"]:
        lines.extend(["**检索别名**　" + _text(org["aliases"]), ""])
    lines.extend(
        [
            (
                f"调研截至 {_text(asof)}。2028 届请复查当届公告。若原链接需登录或列表已更替，可按单位、职位名与编号检索。"
                "三至五年建议依据所列岗位推演，不能据此保证晋升或收入。"
            ),
            "",
        ]
    )
    if any(posts[j["id"]] for j in jobs):
        lines.extend(
            [
                "> **原帖怎么用**　仅核对到求职者自述，未核验录用函。逐条看实际岗位、学历与工作地。小红书链接若失效，可登录后按表中原题检索。未显示年份的日期保留原样，发帖属地不作为工作地。",
                "",
            ]
        )
    if len(jobs) > 1:
        lines.extend([f"- [{_text(j['title'])}](#{j['id']})　{_text(j['city'])}" for j in jobs])
        lines.append("")
    for job in jobs:
        key = job["id"]
        lines.extend(
            _job_page(job, tracks[job["track"]], evidence[key], payments[key], events[key], posts[key])
        )
    return lines


def render(db, out: Path):
    """只读连接内的求职资料，在 out 下写入三级 Markdown 页面。"""
    out = Path(out)
    meta = {}
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone():
        meta = {r["key"]: json.loads(r["value"]) for r in db.execute("SELECT key, value FROM meta")}
    tracks = _index(db.execute("SELECT * FROM tracks ORDER BY rowid"))
    orgs = _index(db.execute("SELECT * FROM orgs ORDER BY id"))
    jobs = sorted(
        db.execute("SELECT * FROM jobs"), key=lambda j: (_RANK.get(j["priority"], len(_RANK)), j["id"])
    )
    posts = _group(db.execute("SELECT * FROM community ORDER BY rowid"), "job")
    by_track = _group(jobs, "track")
    by_org = _group(jobs, "org")
    evidence = _group(db.execute("SELECT * FROM research_sources ORDER BY job, topic, seq"), "job")
    payments = _group(
        db.execute(
            "SELECT jp.job, p.* FROM job_pay jp JOIN payments p ON p.id = jp.pay "
            "ORDER BY jp.job, (p.kind = '单位') DESC, p.id"
        ),
        "job",
    )
    events = _group(
        db.execute("SELECT jc.job, c.* FROM job_calendar jc JOIN calendar c ON c.id = jc.event"), "job"
    )
    anchors = defaultdict(set)
    for a in db.execute("SELECT track, job FROM anchors"):
        anchors[a["track"]].add(a["job"])

    for key in [*tracks, *orgs, *(j["id"] for j in jobs)]:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise ValueError(f"页面编号含无效字符 {key!r}")
    (out / "track").mkdir(parents=True, exist_ok=True)
    (out / "company").mkdir(parents=True, exist_ok=True)
    _write(out / "README.md", _overview(meta, tracks, orgs, by_track, anchors))
    for key, track in tracks.items():
        _write(out / "track" / f"{key}.md", _track_page(track, by_track[key], orgs, evidence))
    for key, org in orgs.items():
        _write(
            out / "company" / f"{key}.md",
            _company_page(org, by_org[key], tracks, evidence, payments, events, posts, meta["asof"]),
        )
