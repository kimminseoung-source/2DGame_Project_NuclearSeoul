"""3차 발표용 Git 통계: git-audit-report.html(audit.py)의 값을 docs/presentation/git_stats.json에 옮긴다.
일별 막대그래프는 build_deck.js가 PPT 기본 차트(큰 축 글자, 주 단위 날짜)로 그린다.
    python audit.py --no-open && python tools/presentation/git_stats_chart.py && node tools/presentation/build_deck.js"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
html = open(os.path.join(ROOT, "git-audit-report.html"), encoding="utf8").read()
num = lambda k: json.loads(re.search(r'"%s": *("[^"]*"|[\d.]+)' % k, html).group(1))
daily = json.loads(re.search(r'"daily": *(\[.*?\])', html).group(1))
stats = {"first": daily[0]["date"], "today": num("today"), "days": len(daily), "commits": sum(d["count"] for d in daily),
         "active_days": num("active_days"), "peak_date": num("peak_date"), "peak_count": num("peak_count"),
         "daily_average": num("daily_average"), "active_average": num("active_average"),
         "labels": [str(int(d["date"][5:7])) + "/" + str(int(d["date"][8:])) if i % 7 == 0 else " " for i, d in enumerate(daily)],
         "values": [d["count"] for d in daily]}
json.dump(stats, open(os.path.join(ROOT, "docs", "presentation", "git_stats.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
print({k: v for k, v in stats.items() if k not in ("labels", "values")})
