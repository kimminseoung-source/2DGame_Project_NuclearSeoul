"""3차 발표용 Git 통계 (임시: audit.py 보고서 나오면 그 숫자로 교체).
일별 커밋 수를 docs/presentation/git_stats.json에 쓴다. 막대그래프는 build_deck.js가 PPT 기본 차트로 그린다.
    python tools/presentation/git_stats_chart.py && node tools/presentation/build_deck.js"""
import collections, datetime, json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dates = subprocess.check_output(["git", "log", "--format=%ad", "--date=short"], cwd=ROOT, text=True).split()
cnt = collections.Counter(dates)
d0 = datetime.date.fromisoformat(min(dates)); d1 = datetime.date.fromisoformat(max(dates))
days = [d0 + datetime.timedelta(i) for i in range((d1 - d0).days + 1)]
stats = {"first": d0.isoformat(), "last": d1.isoformat(), "days": len(days), "commits": len(dates),
         "active_days": len(cnt), "labels": [d.strftime("%m-%d") for d in days],
         "values": [cnt.get(d.isoformat(), 0) for d in days]}
json.dump(stats, open(os.path.join(ROOT, "docs", "presentation", "git_stats.json"), "w"), indent=1)
print({k: v for k, v in stats.items() if k not in ("labels", "values")})
