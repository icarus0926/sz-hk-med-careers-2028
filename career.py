"""Local career guide. Use 'python career.py' to begin or 'python career.py mcp' for stdio."""

import json
import math
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "careers.sqlite3"
PRIVATE = (
    (ROOT.parent.parent if ROOT.parent.match("2028届深港医学求职规划/workspace") else ROOT)
    / "runtime"
    / "career-progress.sqlite3"
)
NOTICE = "逐岗调研含往届、已关闭及动态索引。以招聘原页和当届书面条件为准。薪资按 scope 引用，不能以异岗、行业值、补贴或上限代替应届报价。发展和准备是建议。社区记录按 fit 核对具体职责，另查原帖的岗位、届别、工作地和学历。实习机会与全职录用分开，未披露金额不能补算。直博、八年制或医学博士称谓均不足以确认学博身份。"


def query(sql, *args):
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql, args)]


def meta():
    return {r["key"]: json.loads(r["value"]) for r in query("SELECT * FROM meta")}


BASE = """SELECT j.*,o.name AS employer,o.aliases,t.name AS direction,t.area
          FROM jobs j JOIN orgs o ON o.id=j.org JOIN tracks t ON t.id=j.track """


def brief(job):
    return {
        k: job[k]
        for k in (
            "id",
            "employer",
            "city",
            "title",
            "track",
            "direction",
            "stage",
            "priority",
            "exclusive",
        )
    }


def get_job(code):
    rows = query(BASE + "WHERE j.id=(SELECT job FROM evidence WHERE id=?)", code.strip().upper())
    if not rows:
        raise ValueError("岗位编号未收录，请先用 search 获取明确编号")
    return rows[0]


def citations(job, topic):
    return query(
        "SELECT label,url,period,detail FROM research_sources WHERE job=? AND topic=? ORDER BY seq",
        job["id"],
        topic,
    )


def community(job, kind):
    return query("SELECT * FROM community WHERE job=? AND type=? ORDER BY rowid", job["id"], kind)


def pay(job):
    rows = query(
        """SELECT p.* FROM payments p JOIN job_pay jp ON p.id=jp.pay WHERE jp.job=?""", job["id"]
    )
    samples = citations(job, "salary")
    legacy = next((r for r in rows if r["kind"] == "单位"), None)
    for sample in samples:
        sample.update(amount=sample["detail"], tier=job["scope"])
    if legacy and samples:
        samples[0].update(id=legacy["id"], tier=legacy["tier"])
    return {
        "currency": "未披露"
        if job["city"] == "待核实" or any("未注明币种" in s["detail"] for s in samples)
        else ("港元" if job["city"] == "香港" else "人民币"),
        "scope": job["scope"],
        "samples": samples,
        "community_offers": community(job, "offer"),
        "benchmarks": [r for r in rows if r["kind"] == "参照"],
        "original": [{"pay": r["detail"], "url": r["url"]} for r in samples],
    }


def routes(track: str = "") -> dict[str, object]:
    """无参数列出职业路线。按赛道编号读取工作内容、门槛、风险与关联单位、研究依据。"""
    if not track:
        return {
            "uncovered": meta()["uncovered"],
            "routes": query("""SELECT t.id,t.area,t.name,count(*) AS roles FROM tracks t
                                  JOIN jobs j ON j.track=t.id GROUP BY t.id ORDER BY t.rowid"""),
        }
    result = query("SELECT * FROM tracks WHERE id=? OR name=?", track.upper(), track)
    if not result:
        raise ValueError("未找到赛道，请用 routes 查看编号")
    info = result[0]
    info["basis"] = query(
        """SELECT a.job,o.name,j.title,j.summary,e.url FROM anchors a JOIN jobs j ON j.id=a.job
                           JOIN orgs o ON o.id=j.org JOIN research_sources e ON e.job=j.id AND e.topic='job' AND e.seq=0 WHERE a.track=?""",
        info["id"],
    )
    info["roles"] = [brief(j) for j in query(BASE + "WHERE j.track=?", info["id"])]
    return {"notice": NOTICE, "research": info}


def search(
    keyword: str = "",
    city: str = "",
    track: str = "",
    scope: str = "all",
    silver: bool = False,
    avoid_sales: bool = False,
    avoid_cantonese: bool = False,
    limit: int = 15,
    offset: int = 0,
) -> dict[str, object]:
    """按关键字、城市、赛道编号筛选。scope 为 all、graduate（毕业生先例）或 focus（深港主投）。silver 只查直接服务长者。avoid_sales、avoid_cantonese 排除已知销售主责或粤语硬门槛，未说明的仍须核实。"""
    if scope not in ("all", "graduate", "focus") or not all(
        type(v) is bool for v in (silver, avoid_sales, avoid_cantonese)
    ):
        raise ValueError("scope 取 all、graduate、focus，silver 取 true 或 false")
    if type(limit) != int or not 1 <= limit <= 100 or type(offset) != int or offset < 0:
        raise ValueError("limit 取 1 到 100，offset 至少为 0")
    pick = meta()["primary"]
    synonyms = {
        "msl": "医学联络",
        "医学科学联络官": "医学联络",
        "医疗ai": "医疗人工智能",
        "医学ai": "医疗人工智能",
        "智能穿戴": "穿戴",
        "可穿戴": "穿戴",
        "住院医师规范化培训": "住培",
        "规培": "住培",
        "ai": "人工智能",
    }
    words = [synonyms.get(w, w) for w in keyword.casefold().split()]
    rows = []
    facts = {
        r["job"]: r
        for r in query("""SELECT job,group_concat(detail,' ') AS details,
            max(CASE WHEN seq=0 THEN url END) AS source FROM research_sources
            WHERE topic='job' GROUP BY job""")
    }
    for j in query(BASE):
        j.update(facts[j["id"]])
        if (
            (city and city != j["city"])
            or (track and track.upper() != j["track"])
            or (silver and not j["exclusive"])
        ):
            continue
        if scope == "graduate" and j["stage"] != "毕业生先例":
            continue
        if scope == "focus" and (
            j["priority"] != "主投"
            or j["city"] not in ("深圳", "香港")
            or j["stage"] not in ("毕业生先例", "历史岗位待核")
        ):
            continue
        if avoid_sales and (j["track"] == "D5" or j["id"] in {"E41", "E36"}):
            continue
        if avoid_cantonese and j["id"] in {"A23", "E43", "E49", "E52", "E58", "E60"}:
            continue
        hay = " ".join(
            str(j[k])
            for k in ("id", "employer", "aliases", "title", "direction", "area", "details", "checklist")
        ).casefold()
        hay = hay.replace("规培", "住培").replace("医疗 ai", "医疗人工智能")
        if "AI" in j["title"] or "AI" in j["details"]:
            hay += " 人工智能"
        if not all(w in hay for w in words):
            continue
        rows.append(
            brief(j)
            | {
                "basis": j["summary"],
                "verify": j["checklist"],
                "source": j["source"],
                "pay_scope": j["scope"],
            }
        )
    rows.sort(
        key=lambda r: (
            r["city"] not in ("深圳", "香港"),
            r["priority"] != "主投",
            pick.index(r["id"]) if r["id"] in pick else len(pick),
            r["id"],
        )
    )
    return {
        "notice": NOTICE
        + (" 过滤仅排除已知硬条件，要求不明的需核实。" if avoid_sales or avoid_cantonese else ""),
        "total": len(rows),
        "results": rows[offset : offset + limit],
    }


def company(name: str) -> dict[str, object]:
    """按单位名称、别名或岗位编号打开档案，按岗位展示收入证据、发展判断和求职准备。同名歧义时返回候选。"""
    key = name.strip().casefold()
    if not key:
        raise ValueError("请输入单位名或岗位编号")
    by_id = query("SELECT job FROM evidence WHERE id=?", key.upper())
    if by_id:
        jobs = [get_job(key)]
    else:
        orgs = query("SELECT * FROM orgs")
        exact = [o for o in orgs if key == o["name"].casefold()]
        choices = exact or [o for o in orgs if key in (o["name"] + " " + o["aliases"]).casefold()]
        if len(choices) != 1:
            return {
                "choices": choices,
                "next": "用单位全名或 search 返回的岗位编号再查，不能混用不同主体的待遇。",
            }
        jobs = query(BASE + "WHERE j.org=? ORDER BY j.id", choices[0]["id"])
    result = []
    for j in jobs:
        role = j["id"]
        t = query("SELECT * FROM tracks WHERE id=?", j["track"])[0]
        result.append(
            brief(j)
            | {
                "evidence": citations(j, "job"),
                "pay": pay(j),
                "development": {
                    "three_to_five": j["growth"],
                    "basis": citations(j, "next"),
                    "longer_term": t["path"],
                    "risk": t["risk"],
                },
                "preparation": {
                    "fit": t["fit"],
                    "first_step": j["prep"],
                    "verify": j["checklist"],
                    "resume": j["resume"],
                    "interview": j["interview"],
                    "interview_reports": community(j, "interview"),
                    "offer_question": j["ask"],
                    "when": t["when_to_apply"],
                    "calendar": query(
                        """SELECT c.period,c.action,c.url FROM calendar c
                              JOIN job_calendar l ON l.event=c.id WHERE l.job=? ORDER BY c.period""",
                        role,
                    ),
                },
            }
        )
    return {"asof": meta()["asof"], "notice": NOTICE, "employer": jobs[0]["employer"], "jobs": result}


def compare(ids: str) -> dict[str, object]:
    """用逗号分隔 2 至 6 个岗位编号，比较匹配门槛、收入依据、成长条件和谈判重点。"""
    jobs = [get_job(i) for i in ids.replace("，", ",").split(",")]
    if not 2 <= len(jobs) <= 6 or len({j["id"] for j in jobs}) != len(jobs):
        raise ValueError("需要 2 至 6 个不同岗位方向，重复来源不重复计数")
    return {
        "notice": NOTICE,
        "basis": "同币种和计薪周期才可直接比较，不以未知金额代零。",
        "options": [
            brief(j)
            | {
                "gate": j["summary"],
                "verify": j["checklist"],
                "pay": pay(j),
                "growth": j["growth"],
                "ask": j["ask"],
                "source": citations(j, "job")[0]["url"],
                "requirements": citations(j, "job"),
                "growth_basis": citations(j, "next"),
                "interview_reports": community(j, "interview"),
                "first_step": j["prep"],
            }
            for j in jobs
        ],
    }


def practice(job_id: str) -> dict[str, object]:
    """开始一个岗位的模拟面试。向求职者一次只展示一题，收到回答后再结合 rubric 反馈。"""
    j = get_job(job_id)
    return brief(j) | {
        "question": j["interview"],
        "interview_reports": community(j, "interview"),
        "rubric": [
            "有无说明本人贡献及可验证的证据",
            "是否回应岗位的实际限制",
            "能否解释取舍和下一步验证",
        ],
        "position": j["summary"],
        "work_sample": j["resume"],
        "first_step": j["prep"],
        "sources": citations(j, "job"),
        "candidate_question": j["ask"],
    }


def offer(
    job_id: str,
    monthly: float,
    months: float = 12,
    annual_cost: float = 0,
    annual_raise_pct: float = 0,
    one_time: float = 0,
) -> dict[str, object]:
    """按用户提供的本币元测算五年现金差额。months 为保证发薪月数，annual_cost 为含税费的年支出，one_time 仅首年保证到账。"""
    j = get_job(job_id)
    values = (monthly, months, annual_cost, annual_raise_pct, one_time)
    if not all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 1e12 for v in values):
        raise ValueError("请提供合理的有限金额，单位为元")
    if (
        monthly <= 0
        or not 0 < months <= 24
        or annual_cost < 0
        or one_time < 0
        or not -100 < annual_raise_pct <= 100
    ):
        raise ValueError("请核对工资、保证月数、年开支、首年补助和涨幅")
    years = []
    total = 0
    for yr in range(5):
        gross = round(
            monthly * months * (1 + annual_raise_pct / 100) ** yr + (one_time if yr == 0 else 0), 2
        )
        net = round(gross - annual_cost, 2)
        total = round(total + net, 2)
        years.append({"year": yr + 1, "gross": gross, "after_entered_cost": net, "cumulative": total})
    return {
        "id": j["id"],
        "currency": "港元" if j["city"] == "香港" else "人民币",
        "assumptions": {
            "monthly": monthly,
            "months": months,
            "annual_cost": annual_cost,
            "annual_raise_pct": annual_raise_pct,
            "one_time": one_time,
        },
        "warning": "情景测算。按输入假设延续五年，不自动估税、汇率、续约或升职，不纳入不保证的奖金。",
        "years": years,
        "ask": j["ask"],
    }


def progress(job_id: str = "") -> dict[str, object]:
    """查看用户在本地保存的进度与面试复盘，不写入文件。"""
    code = get_job(job_id)["id"] if job_id else ""
    if not PRIVATE.exists():
        return {"history": []}
    with closing(sqlite3.connect(PRIVATE.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT job,status,note,created FROM history WHERE ?='' OR job=? ORDER BY rowid DESC LIMIT 40",
            (code, code),
        )
        return {"history": [dict(r) for r in rows]}


def record(job_id: str, status: str, note: str = "", confirmed: bool = False) -> dict[str, object]:
    """仅用户明确要求保存时追加本地进度或复盘。confirmed 必须为 true，禁止写入证件或联系方式。"""
    code = get_job(job_id)["id"]
    if confirmed is not True:
        raise ValueError("尚未要求保存，无改动")
    if (
        status not in ["关注", "准备", "已投递", "面试", "复盘", "录用", "未通过", "暂缓", "放弃"]
        or len(note) > 1000
    ):
        raise ValueError(
            "状态应为关注、准备、已投递、面试、复盘、录用、未通过、暂缓或放弃，备注限1000字"
        )
    PRIVATE.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(PRIVATE)) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS history(job TEXT,status TEXT,note TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        db.execute("INSERT INTO history(job,status,note) VALUES (?,?,?)", (code, status, note))
        db.commit()
    return {"saved": code, "status": status}


def start(city: str = "") -> dict[str, object]:
    """一键接入。加载示例背景、路线、候选岗位、已记录状态和本周具体行动，可限定深圳或香港。"""
    if city not in ("深圳", "香港", ""):
        raise ValueError("可限定深圳或香港，留空覆盖两地")
    cfg = meta()
    latest = {}
    if PRIVATE.exists():
        with closing(sqlite3.connect(PRIVATE.as_uri() + "?mode=ro", uri=True)) as db:
            latest.update(
                db.execute(
                    "SELECT job,status FROM history WHERE rowid IN (SELECT MAX(rowid) FROM history GROUP BY job)"
                )
            )
    groups = {
        "深圳": ["E10", "E07", "M24", "E06", "E08", "E09", "E13", "E11", "E12"],
        "香港": ["E42", "E44", "E43", "M12", "M13"],
    }
    picks = []
    for place, codes in groups.items():
        if city and city != place:
            continue
        chosen = set()
        for code in codes:
            j = get_job(code)
            if (
                latest.get(code) in {"放弃", "暂缓", "未通过", "已投递", "面试", "录用"}
                or j["track"] in chosen
            ):
                continue
            chosen.add(j["track"])
            picks.append(
                brief(j)
                | {
                    "basis": j["summary"],
                    "verify": j["checklist"],
                    "this_week": j["prep"],
                    "pay_scope": j["scope"],
                    "salary_evidence": citations(j, "salary"),
                    "source": citations(j, "job")[0]["url"],
                    "recruitment": citations(j, "job"),
                }
            )
            if len(chosen) >= (3 if city else 2):
                break
    return {
        "asof": cfg["asof"],
        "notice": NOTICE,
        "candidate": cfg["profile"],
        "routes": routes()["routes"],
        "uncovered": cfg["uncovered"],
        "status": latest,
        "shortlist": picks,
        "first_reply": "candidate 和 shortlist 基于示例背景。先确认缺少的求职条件，再按用户实际情况给出排序理由、核实项和本周行动。不重复问已知背景。",
        "next_question": "已有的研究中，你独立完成过哪部分数据分析或验证？该信息用于区分医学证据、临床评价和算法岗位。",
    }


TOOLS = (start, routes, search, company, compare, practice, offer, progress, record)


def server():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    m = FastMCP(
        "sz-hk-careers",
        instructions="先调用 start 接入深港求职指南。按 ID 调用 company 深入岗位，明确区分过往信息与应届报价。仅在用户要求记录时调用 record。",
    )
    for func in TOOLS:
        m.add_tool(
            func,
            annotations=ToolAnnotations(
                readOnlyHint=func != record, destructiveHint=False, openWorldHint=False
            ),
        )
    return m


def cli(args):
    from inspect import signature

    if not args:
        return start()
    if args[0] in {"help", "--help", "-h"}:
        return {fn.__name__: str(signature(fn)) + " " + fn.__doc__ for fn in TOOLS}
    methods = {fn.__name__: fn for fn in TOOLS}
    if args[0] not in methods:
        raise ValueError("未知命令，使用 help 查看接口")
    fn = methods[args[0]]
    positional, options = [], {}
    for token in args[1:]:
        if "=" in token:
            name, value = token.split("=", 1)
            options[name] = value
        else:
            positional.append(token)
    sig = signature(fn)
    bound = sig.bind(*positional, **options)
    for name, value in bound.arguments.items():
        t = sig.parameters[name].annotation
        if t is bool:
            if value not in ("true", "false"):
                raise ValueError("布尔值应为 true 或 false")
            bound.arguments[name] = value == "true"
        elif t in (float, int):
            bound.arguments[name] = t(value)
    return fn(**bound.arguments)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["mcp"]:
        server().run(transport="stdio")
    else:
        try:
            print(json.dumps(cli(sys.argv[1:]), ensure_ascii=False, indent=2, allow_nan=False))
        except (TypeError, ValueError, sqlite3.Error) as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            sys.exit(2)
