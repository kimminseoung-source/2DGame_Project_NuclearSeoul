// 3차 발표자료 생성: node tools/presentation/build_deck.js  (먼저 git_stats_chart.py)
const path = require("path"), fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("C:/Users/doboh/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/fca1c069-549d-4629-8d82-ac1affb9a40c/7b904404-0da0-403b-8ea7-88d501914e45/skills/pptx/scripts/apply_theme.js");
const ROOT = path.resolve(__dirname, "../..");
const OUT = process.env.DECK_OUT || path.join(ROOT, "docs/presentation/3차발표_부산까지.pptx");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "docs/presentation/git_stats.json")));
const BG = "1B2026", CARD = "262D35", ACC = "F2B544", TXT = "E6E0D2", MUT = "A9B1BA", F = "Malgun Gothic";
const THEME = { name: "Busan", headFontFace: F, bodyFontFace: F, colors: { dk1: BG, lt1: TXT, dk2: CARD, lt2: MUT,
  accent1: ACC, accent2: "C8553D", accent3: "6FA3B8", accent4: "8DB86F", accent5: "B07FC4", accent6: "D9D2C2", hlink: ACC, folHlink: MUT } };
const pres = new pptxgen(); pres.layout = "LAYOUT_16x9"; pres.theme = { headFontFace: F, bodyFontFace: F };
pres.title = "부산까지 3차 발표";
const T = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, fontFace: F, color: TXT, margin: 0 }, o));
const title = (s, t) => T(s, t, { x: 0.5, y: 0.3, w: 9, h: 0.6, fontSize: 32, bold: true, color: ACC });
const card = (s, x, y, w, h) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: CARD }, rectRadius: 0.08, line: { color: CARD } });

// 1 표지
let s = pres.addSlide(); s.background = { color: BG };
T(s, "부산까지", { x: 0.5, y: 1.4, w: 9, h: 1.2, fontSize: 66, bold: true, color: ACC, align: "center" });
T(s, "2D 탑뷰 도트 좀비 생존 슈터", { x: 0.5, y: 2.6, w: 9, h: 0.6, fontSize: 24, align: "center" });
T(s, "2D 게임 프로그래밍 3차 발표", { x: 0.5, y: 3.5, w: 9, h: 0.4, fontSize: 18, color: MUT, align: "center" });
T(s, "2022180045  김민성", { x: 0.5, y: 4.2, w: 9, h: 0.5, fontSize: 20, align: "center" });


// 2 게임 소개
s = pres.addSlide(); s.background = { color: BG };
title(s, "게임 소개 — 부산까지");
s.addImage({ path: path.join(ROOT, "docs/planning/ammo_ui_normal.png"), x: 0.5, y: 1.05, w: 4.6, h: 2.5875 });
T(s, "실제 게임 화면", { x: 0.5, y: 3.68, w: 4.6, h: 0.3, fontSize: 12, color: MUT });
card(s, 0.5, 4.0, 4.6, 1.2);
T(s, [
  { text: "좀비를 피하거나 쏘며 버티기", options: { bullet: true, breakLine: true } },
  { text: "총소리가 좀비를 부른다", options: { bullet: true, breakLine: true } },
  { text: "처치 → 방사능 결정 → 레벨업 총 부품", options: { bullet: true, breakLine: true } },
  { text: "죽으면 결과 기록", options: { bullet: true } }],
  { x: 0.65, y: 4.05, w: 4.35, h: 1.1, fontSize: 14, paraSpaceAfter: 2, valign: "middle" });
const rows = [["WASD", "이동"], ["마우스 / 왼쪽 클릭", "조준 / 사격"], ["오른쪽 클릭", "정밀 조준"], ["R", "장전"],
  ["Q", "무기 바꾸기 (라이플·권총·칼)"], ["E", "탄 바꾸기"], ["F", "상호작용"], ["Space", "구르기"], ["Esc", "일시정지"]];
const cell = (t, k) => ({ text: t, options: { bold: k, color: k ? ACC : TXT, fill: { color: CARD } } });
s.addTable([[{ text: "키", options: { bold: true, color: BG, fill: { color: ACC } } }, { text: "조작", options: { bold: true, color: BG, fill: { color: ACC } } }],
  ...rows.map(r => [cell(r[0], true), cell(r[1], false)])],
  { x: 5.4, y: 1.05, w: 4.1, colW: [1.6, 2.5], rowH: 0.4, fontFace: F, fontSize: 14, border: { type: "solid", pt: 1, color: BG }, valign: "middle" });

// 3 Git 통계 (git-audit-report.html 값 → git_stats.json, 일별 막대는 PPT 기본 차트)
const f1 = v => (Math.round(v * 10) / 10).toString();
const A = { first: S.first.replace(/-/g, "."), days: S.days + "일", total: String(S.commits), active: S.active_days + "일",
  peak: S.peak_date.slice(5).replace("-", ".") + " · " + S.peak_count + "회", avg: f1(S.daily_average) + " / " + f1(S.active_average) + "회" };
s = pres.addSlide(); s.background = { color: BG };
title(s, "Git 개발 통계");
const st = [[A.first, "첫 커밋"], [A.days, "개발 기간"], [A.total, "총 커밋"], [A.active, "활동일"]];
st.forEach((v, i) => { const x = 0.5 + i * 2.3; card(s, x, 1.05, 2.1, 1.1);
  T(s, v[0], { x, y: 1.1, w: 2.1, h: 0.62, fontSize: 28, bold: true, color: ACC, align: "center" });
  T(s, v[1], { x, y: 1.72, w: 2.1, h: 0.34, fontSize: 15, align: "center" }); });
T(s, [{ text: "가장 활발한 날 ", options: { color: MUT } }, { text: A.peak, options: { bold: true, color: ACC } },
  { text: "     하루 평균(전체/활동일) ", options: { color: MUT } }, { text: A.avg, options: { bold: true, color: ACC } }],
  { x: 0.5, y: 2.28, w: 9, h: 0.4, fontSize: 16 });
card(s, 0.5, 2.8, 9, 2.6);
s.addChart(pres.charts.BAR, [{ name: "커밋", labels: S.labels, values: S.values }], { x: 0.55, y: 2.85, w: 8.9, h: 2.5,
  barDir: "col", barGapWidthPct: 40, chartColors: [ACC], showTitle: false,
  catAxisLabelColor: TXT, valAxisLabelColor: TXT, catAxisLabelFontSize: 18, valAxisLabelFontSize: 18, catAxisLabelRotate: 0, catAxisLabelFrequency: 1,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "3A434E", size: 0.5 }, catGridLine: { style: "none" },
  valAxisMajorUnit: 20, showLegend: false });
s.addNotes("일별 커밋 수 막대. 출처: git-audit-report.html (audit.py, 기준일 " + S.today + ")");

// 4 시연
s = pres.addSlide(); s.background = { color: BG };
title(s, "게임 시연");
s.addShape(pres.shapes.RECTANGLE, { x: 1.2, y: 1.1, w: 7.6, h: 4.275, fill: { color: CARD }, line: { color: ACC, width: 2, dashType: "dash" } });
T(s, "시연 영상 자리", { x: 1.2, y: 2.9, w: 7.6, h: 0.6, fontSize: 24, color: MUT, align: "center" });
s.addNotes("시연 녹화 후 삽입");

pres.writeFile({ fileName: OUT }).then(() => applyTheme(OUT, THEME)).then(() => console.log("ok", OUT));
