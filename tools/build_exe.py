"""친구에게 보낼 exe 만들기 (PyInstaller, 폴더형). tools\\build_exe.cmd가 부른다.

    -> dist/부산까지/부산까지.exe  +  dist/부산까지_v1.zip
    --stage <폴더>  : PyInstaller 없이, 배포판에 넣을 파일(src·assets)만 그 폴더에 복사 (빠진 파일 점검용)
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "부산까지"
DIST = ROOT / "dist" / NAME
ZIP = ROOT / "dist" / f"{NAME}_v1.zip"

# assets 중 게임이 읽는 것만. characters는 폴더가 크고(원화·시험판) 일부만 쓴다.
ASSET_DIRS = ("area", "areas", "effects", "fonts", "furniture", "kenney", "maps", "sounds", "ui", "weapons")
CHARACTER_DIRS = ("base", "costumes", "hero", "hero_3d", "hero_concept", "hero_dot", "hero_px", "hero_px40",
                  "infected", "infected_dot", "nurse", "worker")
PREVIEW_DIRS = ("hero_pistol_flow_v3", "hero_pistol_gait_v4", "hero_redjacket_motion_v1", "hero_rifle_lr_v1",
                "spitter_trial_v1")
SKIP = shutil.ignore_patterns("*.gif", "*.pxo", "*.blend", "*.psd", "_frames", "_passes", "__pycache__")

README_TXT = """부산까지

1. 이 압축 파일을 풉니다. (압축 안에서 바로 실행하면 안 됩니다)
2. 부산까지.exe 를 더블클릭합니다. 설치할 것은 없습니다.
3. "Windows의 PC 보호" 창이 뜨면: 추가 정보 → 실행.
   (개인이 만든 프로그램이라 서명이 없어서 뜨는 안내입니다)

부산행 헬기가 올 때까지 10분을 버티는 게임입니다.
WASD 이동 · 총은 알아서 쏨 · 마우스를 누르고 겨누면 더 셈
Space 구르기 · R 장전 · F11 전체 화면 · Esc 멈춤

설정과 최고 기록은 %APPDATA%\\부산까지 에 저장됩니다.

대학 과제로 만든 게임입니다. 출처는 출처.txt 를 보세요.
"""


def copy_assets(to):
    """게임이 쓰는 assets를 to/assets에 복사."""
    src, dst = ROOT / "assets", to / "assets"
    folders = [Path(d) for d in ASSET_DIRS]
    folders += [Path("characters") / d for d in CHARACTER_DIRS]
    folders += [Path("characters") / "previews" / d for d in PREVIEW_DIRS]
    for rel in folders:
        if (src / rel).is_dir():
            shutil.copytree(src / rel, dst / rel, ignore=SKIP, dirs_exist_ok=True)
    for f in src.glob("*.*"):  # assets 바로 아래 낱개 그림·소리 (shelter.png 등)
        if f.suffix in (".png", ".wav"):
            shutil.copy2(f, dst / f.name)
    for f in (src / "characters").glob("*.*"):
        if f.suffix in (".json", ".png"):
            shutil.copy2(f, dst / "characters" / f.name)


def credits():
    parts = ["부산까지 - 쓴 자료의 출처\n"]
    parts.append("지도 데이터 © OpenStreetMap contributors (ODbL)\n")
    parts.append("효과음·음악: 직접 합성\n")
    parts.append("글꼴: Galmuri (SIL Open Font License) - assets/fonts/galmuri/LICENSE.txt\n")
    parts.append("타격 효과 그림: Viktor Hahn, CC-BY 4.0, https://opengameart.org/content/more-pixelated-attackhit-animations\n")
    parts.append("베기 효과 그림: tbbk, CC0\n")
    parts.append("3D 바탕·동작: Quaternius (CC0), Mixamo (Adobe)\n")
    parts.append("맵 바닥·소품 그림: Kenney (CC0), https://kenney.nl\n")
    parts.append("\n" + (ROOT / "docs/references/ASSETS.md").read_text(encoding="utf-8"))
    return "".join(parts)


def stage(to):
    shutil.copytree(ROOT / "src", to / "src", ignore=shutil.ignore_patterns("legacy", "__pycache__"),
                    dirs_exist_ok=True)
    copy_assets(to)


def build():
    work = ROOT / "build"
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
         "--name", NAME, "--paths", str(ROOT / "src"),
         "--distpath", str(ROOT / "dist"), "--workpath", str(work), "--specpath", str(work),
         "--collect-all", "sdl2dll", "--collect-submodules", "sdl2", "--hidden-import", "selftest",
         "--exclude-module", "numpy", "--exclude-module", "tkinter",
         str(ROOT / "src" / "main.py")],
        check=True, cwd=ROOT)
    copy_assets(DIST)           # exe 옆의 assets: 코드는 _internal의 한 칸 위를 프로젝트 폴더로 본다
    (DIST / "읽어주세요.txt").write_text(README_TXT, encoding="utf-8-sig")
    (DIST / "출처.txt").write_text(credits(), encoding="utf-8-sig")
    ZIP.unlink(missing_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(DIST.rglob("*")):
            if f.is_file():
                z.write(f, Path(NAME) / f.relative_to(DIST))
    size = sum(f.stat().st_size for f in DIST.rglob("*") if f.is_file())
    print(f"폴더 {size / 1e6:.0f} MB  ->  {DIST}")
    print(f"zip  {ZIP.stat().st_size / 1e6:.0f} MB  ->  {ZIP}")


if __name__ == "__main__":
    if "--stage" in sys.argv:
        stage(Path(sys.argv[sys.argv.index("--stage") + 1]))
    else:
        build()
