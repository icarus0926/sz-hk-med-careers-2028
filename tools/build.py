"""Compile the dated source workbooks and editorial mappings into a portable guide."""

import json
import re
import sqlite3
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE tracks(id TEXT PRIMARY KEY,area TEXT,name TEXT,market TEXT,fit TEXT,risk TEXT,path TEXT,when_to_apply TEXT,analysis TEXT);
CREATE TABLE orgs(id TEXT PRIMARY KEY,name TEXT UNIQUE,aliases TEXT);
CREATE TABLE jobs(id TEXT PRIMARY KEY,org TEXT REFERENCES orgs,track TEXT REFERENCES tracks,
 title TEXT,city TEXT,priority TEXT,stage TEXT,exclusive INTEGER,summary TEXT,checklist TEXT,
 resume TEXT,interview TEXT,growth TEXT,ask TEXT,prep TEXT NOT NULL,scope TEXT NOT NULL);
CREATE TABLE research_sources(job TEXT REFERENCES jobs,topic TEXT,seq INTEGER,label TEXT,url TEXT,period TEXT,detail TEXT,PRIMARY KEY(job,topic,seq));
CREATE TABLE community(job TEXT NOT NULL REFERENCES jobs,type TEXT,source TEXT,title TEXT,url TEXT,
 date TEXT,cohort TEXT,degree TEXT,city TEXT,role TEXT,basis TEXT,detail TEXT,"limit" TEXT,access TEXT,fit TEXT NOT NULL,fresh_phd INTEGER NOT NULL CHECK(fresh_phd IN (0,1)),
 PRIMARY KEY(job,type,url));
CREATE TABLE evidence(id TEXT PRIMARY KEY,job TEXT REFERENCES jobs,source TEXT,label TEXT,url TEXT,detail TEXT,pay TEXT,tip TEXT);
CREATE TABLE payments(id TEXT PRIMARY KEY,kind TEXT,tier TEXT,label TEXT,amount TEXT,scope TEXT,tip TEXT,url TEXT);
CREATE TABLE calendar(id TEXT PRIMARY KEY,period TEXT,action TEXT,body TEXT,tip TEXT,url TEXT);
CREATE TABLE anchors(track TEXT REFERENCES tracks,job TEXT REFERENCES jobs,PRIMARY KEY(track,job));
CREATE TABLE job_pay(job TEXT REFERENCES jobs,pay TEXT REFERENCES payments,PRIMARY KEY(job,pay));
CREATE TABLE job_calendar(job TEXT REFERENCES jobs,event TEXT REFERENCES calendar,PRIMARY KEY(job,event));
"""


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def worksheets(index):
    rows = {}
    for key, pattern in (
        ("E", "*企业求职与薪酬.xlsx"),
        ("A", "*老年医学与银发经济求职清单.xlsx"),
        ("M", "*心内科学博深港秋招清单.xlsx"),
    ):
        (file,) = (p for p in DATA.glob(pattern) if not p.name.startswith("~$"))
        book = load_workbook(file, keep_links=False)
        for tab, prefix in (
            ("岗位跟踪", key),
            ("薪酬参照" if key == "E" else "准备日历", "P" if key == "E" else key + "T"),
        ):
            for i, cells in enumerate(book[tab].iter_rows(min_row=6, min_col=2), 6):
                code = f"{prefix}{i:02}"
                if cells[0].value != index["lookups"].get(code) or not cells[-1].hyperlink:
                    raise ValueError(f"{file.name} {tab} {i} 与索引不符，核对编号及来源后再构建")
                url = cells[-1].hyperlink.target
                if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
                    raise ValueError(f"无效来源 {code}")
                fields = [str(c.value or "").replace("\n", " ").strip() for c in cells[:-2]]
                rows[code] = (fields, f"{file.name} {tab} 第{i}行", cells[-1].value, url)
        book.close()
    if rows.keys() != index["lookups"].keys():
        raise ValueError("原表有缺行，不能覆盖旧版")
    return rows


def category(code, priority):
    if code == "M21":
        return "2028入组线索"
    if code in {"A12", "M14", "A18", "E23", "E24", "E25", "E40", "E46", "E47", "A13", "E14"}:
        return "研究或业务线索"
    if priority in {"先问", "先核资质", "专业受限", "暂缓"}:
        return "先核资格"
    if priority == "积累后" or code == "E45":
        return "经验或技术门槛"
    if priority == "外地样本":
        return "异地样本"
    if code in {"E21", "E22"}:
        return "实习先例"
    if code in {
        "E06",
        "E07",
        "E08",
        "E10",
        "E11",
        "E12",
        "E13",
        "E15",
        "E16",
        "E19",
        "E20",
        "E29",
        "E31",
        "E33",
        "E42",
        "E43",
        "E48",
        "E50",
        "E51",
        "E52",
        "E53",
        "E54",
        "M17",
    }:
        return "毕业生先例"
    return "历史岗位待核"


def build(db):
    index, tracks, coaching = (read(f"{x}.json") for x in ("index", "tracks", "coaching"))
    research = read("research.json")
    rows = worksheets(index)
    for code, new in index["supplement"].items():
        if code in rows:
            raise ValueError(f"补充岗位覆盖原表 {code}")
        label, url, period, detail = research[code]["job"][0]
        rows[code] = (
            ["", new["city"], new["priority"], detail, "", new["checklist"]],
            f"逐岗调研 {period}",
            label,
            url,
        )
    db.executescript(SCHEMA)
    for key in ("asof", "profile", "primary", "uncovered"):
        db.execute("INSERT INTO meta VALUES (?,?)", (key, json.dumps(index[key], ensure_ascii=False)))
    primary = {}
    for k, t in tracks.items():
        db.execute(
            "INSERT INTO tracks VALUES (?,?,?,?,?,?,?,?,?)",
            (
                k,
                t["area"],
                t["name"],
                t["market"],
                t["fit"],
                t["risk"],
                t["path"],
                t["when"],
                t["analysis"],
            ),
        )
        for item in t["items"]:
            if item in primary:
                raise ValueError(f"重复归类 {item}")
            primary[item] = k
    dup = index["duplicates"]
    if set(dup) & set(primary) or (set(primary) | set(dup)) != coaching.keys():
        raise ValueError("岗位和辅导资料不一致")
    if primary.keys() != research.keys():
        raise ValueError("逐岗调研未匹配全部去重岗位")
    orgs = {}
    for k, track in sorted(primary.items()):
        _, city, priority, summary, _, checklist = rows[k][0]
        item = research[k]
        if set(item) != {"job", "salary", "next", "scope"} or not item["job"] or not item["scope"]:
            raise ValueError(f"调研缺项 {k}")
        if bool(item["salary"]) == item["scope"].startswith("未查"):
            raise ValueError(f"薪资证据与口径不符 {k}")
        changes = index["supplement"].get(k) or index["corrections"].get(k, {})
        unit, role = (
            index["lookups"][k].split("\n", 1)
            if k in index["lookups"]
            else (changes["name"], changes["title"])
        )
        unit, role = changes.get("name", unit), changes.get("title", role)
        city, priority = changes.get("city", city), changes.get("priority", priority)
        checklist = changes.get("checklist", checklist)
        summary = item["job"][0][3]
        name = index["parents"].get(unit, unit)
        if name != unit:
            role = unit.removeprefix(name) + " · " + role
        if name not in orgs:
            orgs[name] = k
            db.execute("INSERT INTO orgs VALUES (?,?,?)", (k, name, index["labels"].get(name, "")))
        advice = coaching[k]
        db.execute(
            "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                k,
                orgs[name],
                track,
                role,
                city,
                priority,
                changes.get("stage", category(k, priority)),
                int(k in index["exclusive"]),
                summary,
                checklist,
                advice["resume"],
                advice["interview"],
                advice["growth"],
                advice["ask"],
                advice["prep"],
                item["scope"],
            ),
        )
        for topic in ("job", "salary", "next"):
            for seq, ref in enumerate(item[topic]):
                if (
                    not isinstance(ref, list)
                    or len(ref) != 4
                    or not all(isinstance(x, str) and x.strip() for x in ref)
                ):
                    raise ValueError(f"来源字段不完整 {k} {topic} {seq}")
                url = urlsplit(ref[1])
                if (
                    url.scheme != "https"
                    or not url.hostname
                    or url.username
                    or any(c.isspace() for c in ref[1])
                ):
                    raise ValueError(f"调研链接无效 {k} {topic} {seq}")
                db.execute("INSERT INTO research_sources VALUES (?,?,?,?,?,?,?)", (k, topic, seq, *ref))
    sites = {
        "牛客": {"www.nowcoder.com", "ac.nowcoder.com"},
        "脉脉": {"maimai.cn"},
        "一亩三分地": {"www.1point3acres.com"},
        "小红书": {"www.xiaohongshu.com"},
    }
    columns = [
        "job",
        "type",
        "source",
        "title",
        "url",
        "date",
        "cohort",
        "degree",
        "city",
        "role",
        "basis",
        "detail",
        "limit",
        "access",
        "fit",
    ]
    for post in read("community.json"):
        fresh = post.pop("fresh_phd")
        if type(fresh) is not bool or (
            fresh
            and (
                post["type"] != "offer"
                or post["basis"] != "本人自述"
                or "博士" not in post["degree"]
                or not re.search(r"\d{2}\s*届|应届", post["cohort"])
                or "冲突" in post["cohort"]
            )
        ):
            raise ValueError(f"应届博士样本与来源矛盾 {post['job']}")
        if set(post) != set(columns) or not all(isinstance(v, str) and v.strip() for v in post.values()):
            raise ValueError("社区记录必须完整，未知字段写未披露")
        if post["source"] == "小红书" and not re.fullmatch(
            r"https://www\.xiaohongshu\.com/explore/[0-9a-f]{24}", post["url"]
        ):
            raise ValueError("小红书只保存无参数的原帖链接")
        # 只检查原帖实际岗位和经历，不能用公司名、编者备注或候选人学历代替业务依据。
        if primary[post["job"]] in {"T1", "T2"} and not re.search(
            r"医疗\s*(?:AI|模型|大模型|机器人|产品)|AI\s*(?:医疗|医学)|医学(?:产品|专家|模型|评测|证据|数据|信号处理)|超声业务"
            r"|病历|慢病|问诊|亚专科|运动健康|健康(?:算法|应用|监测)|心率|血压|心电|穿戴|生理信号",
            post["role"] + " " + post["detail"],
            re.IGNORECASE,
        ):
            raise ValueError(f"缺少医疗或运动健康职责依据 {post['job']}")
        link = urlsplit(post["url"])
        if (
            link.scheme != "https"
            or link.netloc not in sites.get(post["source"], set())
            or not link.path.strip("/")
            or any(c.isspace() for c in post["url"])
            or any(key in link.query.lower() for key in ("token", "cookie", "secret"))
            or post["type"] not in {"offer", "interview"}
            or post["basis"] not in {"本人自述", "匿名卡片", "评论自述", "转述", "汇总"}
        ):
            raise ValueError(f"社区记录来源或类型有误 {post['job']}")
        db.execute(
            "INSERT INTO community VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [post[c] for c in columns] + [fresh],
        )
    for k, (fields, source, label, url) in rows.items():
        if k.startswith("P"):
            p = index["pay"][k]
            db.execute(
                "INSERT INTO payments VALUES (?,?,?,?,?,?,?,?)", (k, p["kind"], p["tier"], *fields, url)
            )
            db.executemany("INSERT INTO job_pay VALUES (?,?)", [(j, k) for j in p["targets"]])
        elif k[1] == "T":
            db.execute("INSERT INTO calendar VALUES (?,?,?,?,?,?)", (k, *fields, url))
            db.executemany(
                "INSERT INTO job_calendar VALUES (?,?)", [(j, k) for j in index["calendar"][k]]
            )
        else:
            _, city, _, detail, amount, tip = fields
            if k[0] == "E":
                amount = tip if k == "E57" else ""
            if city != rows[dup.get(k, k)][0][1]:
                raise ValueError(f"跨城合并 {k}")
            db.execute(
                "INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?)",
                (k, dup.get(k, k), source, label, url, detail, amount, tip),
            )
    for k, t in tracks.items():
        for j in t["evidence"]:
            if primary[j] != k:
                raise ValueError(f"赛道证据错配 {k} {j}")
            db.execute("INSERT INTO anchors VALUES (?,?)", (k, j))
    if set(index["primary"] + index["exclusive"]) - set(primary):
        raise ValueError("有未关联岗位")
    if (
        db.execute("PRAGMA foreign_key_check").fetchall()
        or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
    ):
        raise ValueError("数据关系检查失败")
    db.commit()


if __name__ == "__main__":
    from render import render

    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        path = Path(tmp) / "careers.sqlite3"
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        try:
            build(db)
            print(
                {
                    t: db.execute("SELECT count(*) FROM " + t).fetchone()[0]
                    for t in (
                        "tracks",
                        "orgs",
                        "jobs",
                        "evidence",
                        "payments",
                        "calendar",
                        "research_sources",
                        "community",
                    )
                }
            )
            render(db, ROOT / "guide")
        finally:
            db.close()
        path.replace(DATA / "careers.sqlite3")
