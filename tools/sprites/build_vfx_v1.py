"""42장 VFX 생성·저장 PNG 재검수. 실행: .venv/Scripts/python tools/sprites/build_vfx_v1.py

Pillow만 사용. 정수 좌표·NEAREST 확대, 외부 이미지/다운로드 없음.
--check-only는 기존 산출물만 검증한다. 게임 코드/문서 요청서는 수정하지 않는다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/effects/vfx_v1"
PALETTE = {
    "h": "FFF6DC", "n": "F2B544", "o": "D9822B", "d": "A8521E",
    "a": "8C949B", "b": "525C66", "c": "B4A488", "j": "7A6048",
    "k": "5A4A3C", "g": "4E7A2A", "q": "344422", "r": "8E2A22",
    "t": "5A1612", "u": "9BD13A", "v": "D8F659",
}
RGB = {k: tuple(bytes.fromhex(v)) for k, v in PALETTE.items()}
# 이름: (폭, 높이, 프레임 수, 총구 접점/중심). 번호는 모두 1부터 시작.
SPECS = {
    "flash_e": (16, 9, 3, (0, 4)),
    "flash_e_alt": (16, 9, 3, (0, 4)),
    "flash_ne": (13, 13, 3, (0, 12)),
    "flash_s_e": (8, 5, 2, (0, 2)),
    "flash_s_ne": (7, 7, 2, (0, 6)),
    "smoke": (7, 7, 4, (3, 3)),
    "spark_hit": (7, 7, 3, (3, 3)),
    "blood_hit_g": (9, 9, 3, (4, 4)),
    "blood_hit_r": (9, 9, 3, (4, 4)),
    "pool_g": (10, 6, 3, (5, 3)),
    "pool_r": (10, 6, 3, (5, 3)),
    "dust": (7, 5, 3, (3, 2)),
    "casing": (3, 2, 4, (1, 1)),
    "crystal_glint": (5, 5, 3, (2, 2)),
}
ROW_H, LEFT, CELL_W = 82, 156, 150
SHEET_SIZE = (LEFT + CELL_W * 4 + 8, 30 + ROW_H * len(SPECS))


def pixels(name, rows, offset=(0, 0), alpha=255):
    """ASCII 한 문자=1px. 투명 픽셀의 RGB도 0으로 통일한다."""
    w, h, _, _ = SPECS[name]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char == ".":
                continue
            px, py = x + offset[0], y + offset[1]
            assert 0 <= px < w and 0 <= py < h, (name, px, py)
            im.putpixel((px, py), (*RGB[char], alpha))
    return im


def dots(name, points, alpha=255):
    im = pixels(name, [])
    for x, y, char in points:
        im.putpixel((x, y), (*RGB[char], alpha))
    return im


def make_frames():
    frames = {}
    frames["flash_e"] = [pixels("flash_e", rows) for rows in (
        ["......n", ".....non", "....onno", ".hhhnnnnno",
         "nhhhnnnnnnnnno", ".hhhnnnnno", "....onno", ".....non", "......n"],
        ["", "", "", ".nnoo", "nnnnnnnoo", ".nnoo"],
        ["", "", "", "", "oo.d"],
    )]
    # 몸통/심지는 동일하고 가지의 위치와 길이만 바꾼 교체용.
    frames["flash_e_alt"] = [pixels("flash_e_alt", [
        "....n", "...non", "...onno", ".hhhnnnnno", "nhhhnnnnnnnnno",
        ".hhhnnnnno", "......onno", ".......non", "........n",
    ]), frames["flash_e"][1].copy(), frames["flash_e"][2].copy()]
    # 회전 함수 대신 45도 중심선과 3x3 심지를 직접 그린다.
    frames["flash_ne"] = [pixels("flash_ne", rows) for rows in (
        ["", "", "..........o", "........no", ".......nnn", "..n...nnn",
         "...non.nnn", "...onnnn", "..nnnnn.on",
         ".hhhn....non", "ohhhn......n", "nhhh", "n"],
        ["", "", "", "", "", "", "......o", ".....no", "....nno",
         "...nno", "..nno", ".no", "n"],
        ["", "", "", "", "", "", "", "", "", "", "..d", ".o", "o"],
    )]
    frames["flash_s_e"] = [
        pixels("flash_s_e", ["", "..n", "hhnn"]),
        pixels("flash_s_e", ["", "", "o.o"]),
    ]
    frames["flash_s_ne"] = [
        dots("flash_s_ne", [(0, 6, "h"), (1, 5, "h"), (1, 4, "n"),
                            (2, 4, "n"), (2, 3, "n")]),
        dots("flash_s_ne", [(0, 6, "o"), (1, 5, "o")]),
    ]
    frames["smoke"] = [
        pixels("smoke", [".a", "aba", ".b"], (2, 4)),
        pixels("smoke", ["..aa", ".abaa", "aabba", ".ab"], (1, 2)),
        pixels("smoke", ["..aa", ".aa.aa", "aa..a", "..a"], (0, 1), 160),
        dots("smoke", [(1, 0, "a"), (4, 0, "a"), (3, 1, "b")], 96),
    ]
    frames["spark_hit"] = [
        dots("spark_hit", [(3, 3, "h"), (3, 1, "n"), (5, 2, "n"),
                           (5, 4, "n"), (2, 5, "n"), (1, 2, "n")]),
        dots("spark_hit", [(3, 0, "n"), (6, 4, "o"), (0, 5, "n")]),
        dots("spark_hit", [(6, 3, "o"), (0, 6, "o")]),
    ]
    blood = [
        pixels("blood_hit_g", ["", "", ".......g", "...ggqg",
                               "...ggg", "...qgg"]),
        dots("blood_hit_g", [(2, 1, "g"), (4, 7, "q"), (6, 2, "g"),
                             (6, 3, "q"), (7, 5, "g"), (8, 0, "g")]),
        dots("blood_hit_g", [(8, 1, "g"), (7, 7, "q")]),
    ]
    pools = [pixels("pool_g", rows) for rows in (
        ["", "...gggg", ".gggggggg", "gggggggggg", ".gqqqqqgg", "...qqq"],
        ["", "..ggg", "gggggggg", ".ggggggggg", "..gqqqqgg", "....qq"],
        ["", ".....gg", "..ggggggg", "ggggggggg", ".ggqqqgggg", "..qqqq"],
    )]
    frames["blood_hit_g"], frames["pool_g"] = blood, pools
    for stem in ("blood_hit", "pool"):
        frames[stem + "_r"] = []
        for original in frames[stem + "_g"]:
            im = original.copy()
            im.putdata([(*RGB["r" if p[:3] == RGB["g"] else "t"], p[3])
                        if p[3] else p for p in original.get_flattened_data()])
            frames[stem + "_r"].append(im)
    frames["dust"] = [
        dots("dust", [(2, 3, "j"), (3, 2, "c"), (3, 3, "c")]),
        dots("dust", [(3, 1, "c"), (2, 2, "c"), (3, 2, "c"),
                      (4, 2, "c"), (3, 3, "j")]),
        dots("dust", [(0, 2, "j"), (3, 0, "c"), (6, 2, "c")]),
    ]
    frames["casing"] = [pixels("casing", rows) for rows in (
        ["nnd", "ddk"], ["nd.", ".dk"], [".n.", ".d."], [".dn", "kd."],
    )]
    frames["crystal_glint"] = [
        dots("crystal_glint", [(2, 2, "v")]),
        dots("crystal_glint", [(2, 2, "v"), (2, 1, "u"), (1, 2, "u"),
                               (3, 2, "u"), (2, 3, "u")]),
        dots("crystal_glint", [(2, 2, "u")]),
    ]
    return frames


def cell_positions(row, col):
    left, top = LEFT + col * CELL_W, 30 + row * ROW_H
    return (left + 5, top + 28), (left + 36, top + 16)


def write_sheet(frames):
    sheet = Image.new("RGBA", SHEET_SIZE, (0, 0, 0, 0))
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(size=11)
    # fontmode=1로 글자에도 중간색/중간 알파가 생기지 않게 한다.
    draw.fontmode = "1"
    ink = (*RGB["a"], 255)
    draw.text((8, 8), "VFX V1 | EVERY FRAME: 1x + 4x (NEAREST) | TRANSPARENT RGBA", font=font, fill=ink)
    for row, (name, (w, h, count, _)) in enumerate(SPECS.items()):
        top = 30 + row * ROW_H
        draw.text((8, top + 8), name, font=font, fill=ink)
        draw.text((8, top + 26), f"{w}x{h} / {count} frames", font=font, fill=ink)
        for col, im in enumerate(frames[name]):
            pos1, pos4 = cell_positions(row, col)
            draw.text((LEFT + col * CELL_W + 5, top), f"{col + 1}: 1x     4x", font=font, fill=ink)
            # mask를 전달하지 않아 연기 알파 96/160을 그대로 보존한다.
            sheet.paste(im, pos1)
            sheet.paste(im.resize((w * 4, h * 4), Image.Resampling.NEAREST), pos4)
    sheet.save(OUT / "sheet.png")


def validate():
    """메모리 원화가 아닌 디스크의 PNG·JSON·sheet를 다시 열어 검사한다."""
    expected = {f"{name}_{i}.png": (name, w, h, pivot)
                for name, (w, h, count, pivot) in SPECS.items()
                for i in range(1, count + 1)}
    pngs = {p.name for p in OUT.glob("*.png")}
    assert pngs == set(expected) | {"sheet.png"}, "PNG 수/파일명 불일치"
    pivots = json.loads((OUT / "pivots.json").read_text(encoding="utf-8"))
    assert set(pivots) == set(expected), "pivot 파일 목록 불일치"
    allowed = set(RGB.values())
    counts, bounds, images = {}, {}, {}
    errors = {"wrong_size_or_mode": 0, "outside_palette": 0,
              "white_or_black_visible": 0, "non_smoke_partial_alpha": 0,
              "smoke_invalid_alpha": 0, "pivot_not_opaque": 0}
    smoke_alphas, flame_contacts = set(), 0
    for filename, (name, w, h, pivot) in expected.items():
        with Image.open(OUT / filename) as source:
            errors["wrong_size_or_mode"] += int(source.size != (w, h) or source.mode != "RGBA")
            im = source.convert("RGBA")
        images[filename] = im
        counts[filename] = sum(p[3] == 255 for p in im.get_flattened_data())
        bounds[filename] = list(im.getbbox())
        assert pivots[filename] == {"pivot": list(pivot)}
        for r, g, b, a in im.get_flattened_data():
            if a:
                errors["outside_palette"] += int((r, g, b) not in allowed)
                errors["white_or_black_visible"] += int((r, g, b) in {(0, 0, 0), (255, 255, 255)})
            if name == "smoke":
                smoke_alphas.add(a)
                errors["smoke_invalid_alpha"] += int(a not in {0, 96, 160, 255})
            else:
                errors["non_smoke_partial_alpha"] += int(a not in {0, 255})
        if name.startswith("flash_"):
            flame_contacts += 1
            errors["pivot_not_opaque"] += int(im.getpixel(pivot)[3] != 255)
    flame_counts = {name: [counts[f"{name}_{i}.png"] for i in range(1, count + 1)]
                    for name, (_, _, count, _) in SPECS.items() if name.startswith("flash_")}
    for values in flame_counts.values():
        assert all(a > b for a, b in zip(values, values[1:])), values
    ratios = {"east": flame_counts["flash_s_e"][0] / flame_counts["flash_e"][0],
              "northeast": flame_counts["flash_s_ne"][0] / flame_counts["flash_ne"][0]}
    assert all(r <= .4 for r in ratios.values()), ratios
    # 빨강/초록은 색만 바뀌고 알파와 실루엣은 같은지 비교한다.
    for stem in ("blood_hit", "pool"):
        for i in range(1, 4):
            assert images[f"{stem}_g_{i}.png"].getchannel("A").tobytes() == images[f"{stem}_r_{i}.png"].getchannel("A").tobytes()
    with Image.open(OUT / "sheet.png") as sheet:
        assert sheet.mode == "RGBA" and sheet.size == SHEET_SIZE
        sheet_palette_errors = sum(p[3] > 0 and p[:3] not in allowed for p in sheet.get_flattened_data())
        assert sheet_palette_errors == 0
        matches = {"native": 0, "nearest_4x": 0}
        for row, (name, (w, h, count, _)) in enumerate(SPECS.items()):
            for col in range(count):
                im = images[f"{name}_{col + 1}.png"]
                for key, pos, scale in zip(matches, cell_positions(row, col), (1, 4)):
                    x, y = pos
                    crop = sheet.crop((x, y, x + w * scale, y + h * scale))
                    target = im.resize(crop.size, Image.Resampling.NEAREST)
                    assert crop.tobytes() == target.tobytes(), (name, col, key)
                    matches[key] += 1
    assert all(value == 0 for value in errors.values()), errors
    return {"sprite_count": len(expected), "png_count_including_sheet": len(pngs),
            "family_count": len(SPECS), "errors": errors, "smoke_alphas": sorted(smoke_alphas),
            "opaque_pixels": counts, "bounding_boxes_exclusive": bounds,
            "flame_opaque_pixels": flame_counts, "suppressed_ratios": ratios,
            "flame_pivots_checked": flame_contacts, "sheet_size": list(SHEET_SIZE),
            "sheet_exact_matches": matches, "sheet_outside_palette": sheet_palette_errors,
            "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(OUT.glob("*.png"))}, "checks_1_to_6": "PASS"}


def report_text(result):
    lines = [
        "# VFX v1 — GPT 자체 제작·검수 결과 (2026-12-01)", "",
        "요청서: `docs/collab/requests/2026-12-01_효과_스프라이트.md`.",
        "상태: 제작 및 GPT 자체 검수 끝남. 게임 미연결, Claude 독립 재검수·사용자 시각 판단 대기.", "",
        "## 산출물 / 재생성", "",
        "- 효과 42장 + `sheet.png` = PNG 43개. 아래 14개 파일 접두어(pool 2종 포함).",
        "- `pivots.json`: PNG 42개 각각의 정수 좌표. `verification.json`: 저장 파일 측정값·SHA-256.",
        "- 재생성: 프로젝트 루트에서 `.venv\\Scripts\\python.exe tools/sprites/build_vfx_v1.py`.",
        "- 기존 파일만 재검수: 같은 명령 뒤에 `--check-only`. Pillow 사용, 설치/다운로드 없음.",
        "- 생성기는 본 폴더와 README/검수 JSON만 갱신한다. 요청서/작업판/src는 건드리지 않는다.", "",
        "| 접두어 | 크기 | 장수 | 불투명 픽셀 수(프레임 순) | pivot |",
        "|---|---|---:|---|---|",
    ]
    for name, (w, h, count, pivot) in SPECS.items():
        nums = [result["opaque_pixels"][f"{name}_{i}.png"] for i in range(1, count + 1)]
        lines.append(f"| `{name}` | {w}×{h} | {count} | {', '.join(map(str, nums))} | {list(pivot)} |")
    lines += ["", "연기 표의 0은 빈 프레임이 아니라 알파 160/96인 프레임의 **불투명(255) 픽셀 수**다.",
              "", "## 검수 1~6 (저장한 PNG를 다시 열어 측정)", "",
              "1. 효과 42장/14접두어, pool 6장, sheet 포함 PNG 43개. 규격·RGBA 불일치 0개.",
              "2. 보이는 픽셀의 팔레트 밖 RGB 0개, 순백/순흑 0개. sheet도 팔레트 밖 0개. 알파 0의 RGB=(0,0,0)은 투명 저장값으로 집계 제외.",
              "3. 연기 외 반투명 픽셀 0개. 연기의 실제 알파 집합 `[0, 96, 160, 255]`, 잘못된 알파 0개.",
              "4. 위 화염 5세트 모두 프레임별 불투명 픽셀 수 엄격 감소. 소음기/일반 첫 프레임 비율: "
              f"동쪽 {result['suppressed_ratios']['east']:.2%}, 대각 {result['suppressed_ratios']['northeast']:.2%} (각 40% 이하).",
              f"5. 화염 {result['flame_pivots_checked']}장 모두 pivot 자체가 알파 255. 접점 불일치 0개.",
              f"6. sheet {SHEET_SIZE[0]}×{SHEET_SIZE[1]} RGBA. 실제 크기 42/42, NEAREST ×4 42/42가 각 원본과 픽셀 단위 동일. 각 프레임의 1×와 4×를 나란히 배치.",
              "", "## 적용할 때 / 표현 제약", "",
              "- 번호는 1부터 시작한다. pool은 애니메이션이 아닌 정지 얼룩 3종, casing_1은 바닥 정지용.",
              "- 일반 화염은 1→2→3, 프레임당 0.016초로 0.048초. 소음기는 1→2로 0.032초. 시간 제어는 게임 연결 담당자가 적용한다.",
              "- 일반 동쪽은 첫 프레임 가로 14px, 다음 9px, 마지막 4px 범위. 소음기 첫 프레임 가로 4px. 심지 3×3/소음기 심지 2픽셀.",
              "- 45°는 직접 도트 배치했고 회전/보간은 사용하지 않았다. 총구 접점은 NE의 아래왼쪽 `(0,12)`/소음기 `(0,6)`. 요청서의 ‘왼쪽 가운데’와 다른 위치로, 동쪽 pivot을 그대로 쓰지 말고 파일별 JSON을 사용해야 한다.",
              "- 3×2 탄피 안의 세로 자세는 1×2px이다. 가로 3px 길이를 세로로 유지하는 것은 높이 2px 규격에서 불가능하다.",
              "- 안티에일리어싱/흐림/외곽선 없음. 알파 0과 255만 쓰며 연기 3프레임=160, 4프레임=96.",
              "- 초록/빨강 피와 웅덩이는 각각 동일 실루엣의 두 색 변형. 결정 3프레임의 보이는 픽셀은 1→5→1.",
              "- 첫 화염의 큰 실루엣/밝은 심지 후 축소, 방향성 피, 작은 먼지로 손맛을 보완. 실제 발사 타이밍/가림/게임 손맛 검증은 미실시.",
              "", "## 인수인계", "",
              "한 일: 42장·sheet·pivot·재생성기와 자체 검수 1~6. 남은 일: Claude 독립 재검수, 게임 연결, 사용자 확인.",
              "다음 첫 단계: `--check-only` 재실행 후 파일별 pivot을 읽어 효과 로더 연결. 시도했다 실패한 것: 시스템 Python에 Pillow 없음 → 기존 .venv Pillow로 해결.",
              "고치던 파일: `tools/sprites/build_vfx_v1.py`, 본 폴더 산출물. src 수정/커밋 없음.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    if not args.check_only:
        OUT.mkdir(parents=True, exist_ok=True)
        frames = make_frames()
        pivots = {}
        for name, (w, h, count, pivot) in SPECS.items():
            assert len(frames[name]) == count
            for i, im in enumerate(frames[name], 1):
                filename = f"{name}_{i}.png"
                im.save(OUT / filename)
                pivots[filename] = {"pivot": list(pivot)}
        (OUT / "pivots.json").write_text(json.dumps(pivots, indent=2) + "\n", encoding="utf-8")
        write_sheet(frames)
    result = validate()
    if not args.check_only:
        (OUT / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (OUT / "README.md").write_text(report_text(result), encoding="utf-8")
    print(json.dumps({k: result[k] for k in (
        "sprite_count", "png_count_including_sheet", "errors", "smoke_alphas",
        "flame_opaque_pixels", "suppressed_ratios", "flame_pivots_checked",
        "sheet_exact_matches", "checks_1_to_6")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
