"""Offline checks. Progress is only written inside a temporary test directory."""

import asyncio
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import career as g


def check():
    routes = g.routes()["routes"]
    roles = [j["id"] for t in routes for j in g.routes(t["id"])["research"]["roles"]]
    assert len(set(roles)) == len(roles) == 118
    assert len(routes) == 15 and g.search()["total"] == len(roles)
    guide = ROOT / "guide"
    pages = list(guide.rglob("*.md"))
    assert len(pages) == 103
    links = 0
    visited = set()
    for page in pages:
        body = page.read_text(encoding="utf-8")
        for url in re.findall(r"\]\(([^)]+)\)", body):
            if url.startswith("https://"):
                continue
            local, _, anchor = url.partition("#")
            dest = (page.parent / local).resolve() if local else page.resolve()
            assert dest.is_file() and dest.is_relative_to(guide), url
            if anchor:
                assert f'id="{anchor}"' in dest.read_text(encoding="utf-8"), url
            visited.add(dest)
            links += 1
    assert set(pages) == visited
    from tools.render import _source

    count = 0
    for code in roles:
        j = g.company(code)["jobs"][0]
        assert all(j["preparation"][k] for k in ("interview", "offer_question", "resume", "when"))
        assert j["development"]["three_to_five"] and j["evidence"]
        assert j["preparation"]["first_step"] and j["pay"]["scope"]
        refs = j["evidence"] + j["pay"]["samples"] + j["development"]["basis"]
        org = g.get_job(code)["org"]
        block = (
            (guide / "company" / f"{org}.md")
            .read_text(encoding="utf-8")
            .split(f'id="{code}"')[1]
            .split("<a id=")[0]
        )
        for r in refs:
            assert r["period"] and r["detail"] and _source(r["label"], r["url"]) in block, (code, r)
        for r in j["pay"]["community_offers"] + j["preparation"]["interview_reports"]:
            assert r["job"] == code and _source(r["source"] + " · " + r["title"], r["url"]) in block
            assert r["city"] and r["cohort"] and r["degree"] and r["date"] and r["limit"]
            assert r["fit"] and r["fit"] in block and r["basis"] == "本人自述"
            if r["source"] == "小红书":
                assert re.fullmatch(r"https://www\.xiaohongshu\.com/explore/[0-9a-f]{24}", r["url"])
        count += len(refs)
    counts = g.query(
        "SELECT count(*) AS n,count(distinct url) AS sources,sum(fresh_phd) AS phd FROM community"
    )[0]
    assert counts == {"n": 26, "sources": 23, "phd": 0}
    assert g.query("SELECT count(DISTINCT url) AS n FROM community WHERE source='小红书'")[0]["n"] == 14
    assert g.query("SELECT count(*) AS n FROM community WHERE type='offer'")[0]["n"] == 9
    huawei = g.company("华为")["jobs"][0]
    assert not huawei["pay"]["samples"] and not huawei["pay"]["community_offers"]
    assert not g.practice("E23")["interview_reports"]
    assert all("运动健康" in r["label"] or "智能穿戴" in r["label"] for r in huawei["evidence"])
    assert not any(word in str(g.company("华为")) for word in ("通信方向", "材料物理", "座舱", "海思"))
    tx, label, jd = g.compare("E22,E73,E71")["options"]
    assert tx["city"] == "深圳" and not tx["pay"]["community_offers"]
    assert "300" in tx["pay"]["samples"][0]["detail"]
    assert label["city"] == "待核实" and not label["pay"]["samples"]
    assert "标注" in label["pay"]["community_offers"][0]["role"]
    jd_offer = jd["pay"]["community_offers"][0]
    assert jd_offer["city"] == "深圳" and "临床" in jd_offer["degree"] and "2027" in jd_offer["cohort"]
    assert not jd["pay"]["samples"] and not jd_offer["fresh_phd"]
    signal, ultrasound, imaging = g.compare("E77,E79,E80")["options"]
    price, account = signal["pay"]["community_offers"]
    assert "30w" in price["detail"] and price["degree"] == "未披露"
    assert (
        price["url"] != account["url"] and "研三" in account["degree"] and "30w" not in account["detail"]
    )
    assert not g.company("E11")["jobs"][0]["pay"]["community_offers"]
    postdoc = g.company("E78")["jobs"][0]["pay"]
    assert all("hrss.sz.gov.cn" in r["url"] for r in postdoc["samples"]) and "底薪" in postdoc["scope"]
    assert "未标单位" in postdoc["community_offers"][0]["detail"]
    assert "岗位未披露" in ultrasound["pay"]["community_offers"][0]["role"]
    assert "12 薪" in imaging["pay"]["samples"][0]["detail"] and not imaging["pay"]["community_offers"]
    assert g.company("E85")["jobs"][0]["pay"]["currency"] == "港元"
    for code in ("E86", "E96", "E87"):
        pay = g.company(code)["jobs"][0]["pay"]
        assert pay["currency"] == "未披露" and "22,000" in pay["samples"][0]["detail"]
    assert "临床医学" in g.get_job("E88")["summary"]
    assert "博士" in g.get_job("E80")["summary"]
    assert "未披露" in g.company("E95")["jobs"][0]["pay"]["community_offers"][0]["city"]
    assert jd["pay"]["community_offers"][0]["url"] in {r["url"] for r in jd["interview_reports"]}
    assert "医学博士" in g.practice("E70")["interview_reports"][0]["degree"]
    ant = g.practice("E27")["interview_reports"]
    assert any("直博" in r["degree"] and "规培" in r["limit"] for r in ant)
    assert "公卫" in g.practice("E07")["interview_reports"][0]["degree"]
    assert "M24" in {r["id"] for r in g.search("医疗AI", city="深圳")["results"]}
    assert g.company("M24")["jobs"][0]["pay"]["currency"] == "未披露"
    assert not g.company("E20")["jobs"][0]["pay"]["samples"]
    assert not g.company("E26")["jobs"][0]["pay"]["samples"]
    assert "E07" in {r["id"] for r in g.search("智能穿戴", city="深圳")["results"]}
    assert not g.company("E28")["jobs"][0]["pay"]["samples"]
    assert "260" in g.company("E74")["jobs"][0]["pay"]["samples"][0]["detail"]
    assert count == g.query("SELECT count(*) AS n FROM research_sources")[0]["n"] == 272
    assert g.query("SELECT count(*) AS n FROM evidence")[0]["n"] == 128
    assert g.query("SELECT count(DISTINCT url) AS n FROM research_sources")[0]["n"] == 206
    assert "平安好医生" == g.company("E34")["employer"]
    assert ["E68"] == [j["id"] for j in g.company("平安健康险")["jobs"]]
    assert len(g.company("E10")["jobs"][0]["evidence"]) == 4
    assert "博士校招" in g.company("E10")["jobs"][0]["pay"]["scope"]
    assert "周期待核" in g.company("E33")["jobs"][0]["pay"]["scope"]
    assert "补贴" in g.company("E12")["jobs"][0]["pay"]["scope"]
    assert g.search("惠泰", city="深圳")["total"] == 1
    assert "E68" in {j["id"] for j in g.search("医健实习生")["results"]}
    assert not g.company("E44")["jobs"][0]["development"]["basis"]
    assert not g.company("E09")["jobs"][0]["development"]["basis"]
    assert g.company("E07")["jobs"][0]["development"]["basis"][0]["url"].startswith("https://")
    intro = g.start()
    assert "示例" in intro["first_reply"]
    assert intro["shortlist"] and all(j["source"] and j["recruitment"] for j in intro["shortlist"])
    for table, columns, expected in (("payments", "job_pay", 16), ("calendar", "job_calendar", 19)):
        key = "pay" if table == "payments" else "event"
        assert (
            len(g.query(f"SELECT DISTINCT t.id FROM {table} t JOIN {columns} a ON a.{key}=t.id"))
            == expected
        )
    assert [j["id"] for j in g.company("安克")["jobs"]] == ["E06", "E07"]
    assert len(g.company("前海")["choices"]) >= 2
    assert g.company("M16")["jobs"][0]["id"] == "E10"
    assert g.search("MSL", city="香港")["total"] > 0
    assert {
        j["id"]
        for j in g.search(city="香港", silver=True, avoid_sales=True, avoid_cantonese=True)["results"]
    } == {"E44", "A17"}
    assert g.search("银易", city="香港", avoid_cantonese=True)["total"] == 0
    assert g.search("银易", city="香港")["total"] > 0
    assert all(
        j["city"] in ("香港", "深圳") and j["stage"] != "经验或技术门槛"
        for j in g.search(scope="focus")["results"]
    )
    ank, ins = g.compare("E06,E09")["options"]
    assert not ank["pay"]["samples"] and ank["pay"]["benchmarks"][0]["id"] == "P14"
    assert "2022" in ins["pay"]["samples"][0]["tier"]
    assert g.offer("E10", 25000, 12, 60000, 0, 5000)["years"][-1]["cumulative"] == 1205000
    with tempfile.TemporaryDirectory() as td:
        old = g.PRIVATE
        g.PRIVATE = Path(td) / "test.db"
        try:
            for fn in (
                lambda: g.record("E06", "复盘"),
                lambda: g.compare("E10,M16"),
                lambda: g.offer("E10", -1),
            ):
                try:
                    fn()
                except ValueError:
                    continue
                raise AssertionError("invalid input accepted")
            assert not g.PRIVATE.exists()
            g.record("E06", "暂缓", "隔离测试", True)
            assert g.progress("E06")["history"][0]["status"] == "暂缓"
            assert "E06" not in [j["id"] for j in g.start()["shortlist"]]
        finally:
            g.PRIVATE = old
    print(f"{len(pages)} pages / {links} local links / {count} records. Tool checks passed.")


async def check_mcp():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable, args=["-X", "utf8", str(ROOT / "career.py"), "mcp"]
    )
    async with stdio_client(params) as (r, w), ClientSession(r, w) as agent:
        await agent.initialize()
        tools = (await agent.list_tools()).tools
        assert {t.name for t in tools} == {t.__name__ for t in g.TOOLS}
        assert [t.name for t in tools if not t.annotations.readOnlyHint] == ["record"]
        calls = 0
        for fn, args, expected in (
            ("start", {"city": "香港"}, "E42"),
            ("routes", {"track": "T1"}, "E06"),
            ("company", {"name": "E09"}, "P09"),
            ("company", {"name": "E63"}, "MJ000269"),
            ("search", {"silver": True}, "E44"),
            ("compare", {"ids": "E10,E09"}, "P06"),
            ("practice", {"job_id": "E07"}, "E07"),
            ("practice", {"job_id": "E27"}, "公卫硕士"),
            ("company", {"name": "E22"}, "community_offers"),
            ("company", {"name": "E77"}, "30w"),
            ("company", {"name": "E86"}, "10766"),
            ("offer", {"job_id": "E10", "monthly": 25000}, "300000"),
        ):
            calls += 1
            res = await agent.call_tool(fn, args)
            assert not res.isError and expected in str(res.structuredContent), fn
        print(f"MCP stdio / {len(tools)} tools / {calls} live read-only calls passed.")


if __name__ == "__main__":
    check()
    if "--mcp" in sys.argv:
        asyncio.run(check_mcp())
