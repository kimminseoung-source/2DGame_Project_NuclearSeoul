"""Inventory and portable LOCAL art handoff. Does not stage, commit or upload."""
from pathlib import Path
import hashlib,json,html,zipfile,re
from urllib.parse import quote,unquote
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs/collab'
PRE=ROOT/'assets/characters/previews'
COLLECTIONS=[
 ('hero_original_rifle_redraw_v1','원래 칼 외형 재작화 / 검수 실패·미채택','제작·검수 분리 결과: 목/총/그립 수정 필요. REVIEW_NATIVE.md 참조.','diagnostic_comparison_v1_v2_4x.png',''),
 ('hero_rifle_rig_walk_v1','이전 새외형 동작 참고 / 현재 외형 기준 아님','실제CC0관절가이드 참고해4번째왼발전진수정, 다른7장보존. 게임미연결.','sequence_review.png','walk.gif'),
 ('hero_rifle_rigguide_v1','실제3D관절 기준 / 최종외형 아님','Blender+Quaternius CC0 Walk_Loop32관절샘플. L파랑/R주황.','guide_sheet.png','guide_walk.gif'),
 ('hero_rifle_new_v1','이전 새외형 후보 / 4번째발오류','새 외형 낮춰듦·견착·보행11장. 원본오류 보존, 수정분은rig_walk_v1.','states_3x.png','ready_walk.gif'),
 ('hero_rifle_shoulder_v1','새 외형 시험 기준','기존엔 다른얼굴로 보류, 11-30 사용자 새외형 시험 선택.','raw_shoulder_reference.png',''),
 ('hero_rifle_shoulder_v2','거절 / 채택 금지','사용자 실제플레이 엄청 이상함. 56장 숫자검사는 품질승인 아님.','states_4x.png','shoulder_cycle.gif'),
 ('hero_rifle_walk_v2','보류 / 분리감 지적','몸통 shear·팔 지연 방식 실패.','states_3x.png','upper_comparison.gif'),
 ('hero_rifle_walk_v1','다리 개선 긍정 / 상체 미완료','일반·조준·이동사격 옛후보.','states_3x.png','moving_on_ground.gif'),
 ('hero_rifle_cycle_v1','이전캐릭터 정지시연','들기·발사·복귀 묶음. 최종 자연스러움 승인 아님.','states_3x.png','ready_fire_recover.gif'),
 ('hero_rifle_aim_v1','과거 미채택 초안','얼굴/몸 달라 공통캐릭터 미충족.','',''),
 ('hero_unified_no_bandage_v1','이전 공통 외형 기준','원래칼얼굴·체형 공통, 붕대만 제거. 새캐릭터와 구분.','weapon_comparison_4x.png',''),
 ('hero_unified_v1','이전 통일 정지후보','원래머리·하체공유/무기상체비교, 붕대제거 전.','weapon_comparison_4x.png',''),
 ('hero_sword_up_v3','사용자 선호 / 칼 보류','위로 든 칼 v3 선호. 새모션/게임 연결 완료 아님.','idle_sword_up.png',''),
 ('hero_sword_up_v4','미채택','수정했지만 사용자 v3 선호.','comparison_4x.png',''),
 ('hero_sword_up_v2','그립 오류 / 미채택','칼만 회전한 손잡이 연결 비교용.','',''),
 ('hero_sword_up_v1','외형변화 / 미채택','전신이 바뀌어 거절된 첫시안.','',''),
 ('hero_sword_walk_v2','대표1장만 / 보류','허리 연결 보정 후보1장, 전체6키 아님.','waist_comparison_4x.png',''),
 ('hero_sword_walk_v1','거절 / 허리 문제','수평 합성으로 패임/턱 발생.','',''),
 ('hero_redjacket_motion_v1','이전 게임 근접 원본','원래붉은재킷 얼굴/칼·6키 보행 등 기존세트.','idle.png','game_motion.gif'),
 ('hero_melee_identity_v1','과거 얼굴공유 시험','원래머리 공유11장. 위로 든 칼 동작 완성본 아님.','',''),
 ('hero_sword_baseline_v1','과거 참고','현재 최신 채택판으로 사용하지 않음.','',''),
 ('hero_sword_model_v1','과거 3D→도트 참고','현재 새AI전신 외형의 최종모델 아님.','',''),
 ('hero_pistol_gait_v4','기존 D 권총 참고','사용자가 좋아했던 다리/부분반응 참고. 신규 라이플 승인 아님.','identity/build_FACE-R1.png','identity/game_transitions.gif'),
 ('hero_pistol_flow_v3','기존 권총 흐름 참고','실제 게임의 이전상태/사망그림 source.','',''),
 ('pixeloe_trial_v1','시험 후 미채택','CPU변환 실행했지만 개선 근거 부족.','',''),
]
IMAGE_EXT={'.png','.gif','.jpg','.jpeg','.webp'}

def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):return path.relative_to(ROOT).as_posix()
def link(path):return '../../'+rel(path)
def files_under(path):return sorted(f for f in path.rglob('*') if f.is_file() and '__pycache__' not in f.parts)

def main():
    DOC.mkdir(exist_ok=True)
    collections=[];assets=set()
    for name,status,desc,preferred,gif in COLLECTIONS:
        path=PRE/name
        if not path.is_dir():continue
        ff=files_under(path);assets.update(ff)
        png=[f for f in ff if f.suffix=='.png'];featured=path/preferred if preferred else None
        if featured is None or not featured.exists():featured=png[0] if png else None
        collections.append(dict(name=name,path=rel(path),status=status,description=desc,count=len(ff),
            bytes=sum(f.stat().st_size for f in ff),featured=rel(featured) if featured else None,
            animation=rel(path/gif) if gif and (path/gif).exists() else None))
    extra=[
      ('assets/characters/concepts/ui_style_compare_v1','UI 후보 / 풍 미선택','A/B/C 같은 장면. 독립검수 대기.','compare.png'),
      ('assets/characters/concepts/hero_codex_v1','과거 콘셉트 참고','현재 최신 후보와 별개.',''),
      ('assets/characters/concepts/hero_redesign_v1','과거 콘셉트 참고','이번 정리에서 새로 채택한 결과가 아님.',''),
      ('assets/characters/references/user_feedback_2026-11','사용자 피드백 원본7장','오류/선호의 실제 화면. 4번째발순서 지적 포함.','new_rifle_fourth_pose_wrong_foot.png'),
      ('assets/characters/references/generated_thread_2026-11','대화 생성원본 보관','기본도구폴더에서 원본복사, 실제개수는manifest. 채택상태는별도.',''),
    ]
    for folder,status,desc,preferred in extra:
        path=ROOT/folder
        if not path.is_dir():continue
        ff=files_under(path);assets.update(ff);png=[f for f in ff if f.suffix=='.png'];featured=path/preferred if preferred else None
        if featured is None or not featured.exists():featured=png[0] if png else None
        collections.append(dict(name=path.name,path=folder,status=status,description=desc,count=len(ff),bytes=sum(f.stat().st_size for f in ff),featured=rel(featured) if featured else None,animation=None))
    # Shared font and licensing needed for the UI reproduction script.
    fontdir=ROOT/'assets/fonts/galmuri'
    if fontdir.exists():assets.update(files_under(fontdir))
    index=['# 그래픽 공유 자산 색인','',
      '현재 상태는 GRAPHICS_HANDOFF.md 우선. 이 목록은 미채택/실패 원화까지 모두 공유하기 위한 것으로 전부 적용하는 지시가 아니다.',
      '', '| 폴더 | 상태 | 파일수 | 확인할 것 |', '|---|---|---:|---|']
    cards=[]
    for c in collections:
        target='../../'+c['path'];preview='../../'+c['featured'] if c['featured'] else target
        index.append(f"| [{c['name']}]({target}/) | {c['status']} | {c['count']} | {c['description']} |")
        image=f'<a href="{quote(preview,safe="/.")}"><img loading="lazy" src="{quote(preview,safe="/.")}" alt="{html.escape(c["name"])}"></a>' if c['featured'] else ''
        anim=f'<a href="../../{quote(c["animation"],safe="/.")}">GIF 시연</a>' if c['animation'] else ''
        cards.append(f'<section><h2>{html.escape(c["name"])}</h2><b>{html.escape(c["status"])}</b><p>{html.escape(c["description"])}</p>{image}<p><a href="{quote(target,safe="/.")}/">폴더</a> {anim}</p></section>')
    index+=['','각 파일 SHA256/이미지 크기/전체파일목록: GRAPHICS_FILES.json. 갤러리: GRAPHICS_GALLERY.html.',
      '공유 ZIP: 프로젝트 tmp/graphics_handoff_2026-11-30.zip. 로컬 묶음이며 온라인 업로드 아님.',
      '이미지폴더만으로 게임이 실행되는 것은 아님. 기존게임과 Python/Pixelorama 환경은 별도.']
    (DOC/'GRAPHICS_ASSET_INDEX.md').write_text('\n'.join(index)+'\n',encoding='utf8')
    page='''<!doctype html><meta charset="utf-8"><title>부산까지 그래픽 인수인계 갤러리</title>
<style>body{background:#1b2026;color:#e6e0d2;font:16px sans-serif;margin:24px}a{color:#f2b544}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:20px}section{background:#262d35;padding:16px;border:1px solid #525c66}h2{font-size:18px;overflow-wrap:anywhere}b{color:#f2b544}img{max-width:100%;height:220px;object-fit:contain;image-rendering:pixelated;background:#414a40}p{line-height:1.6}</style>
<h1>그래픽 공유 · 2026-11-30</h1><p>최신 후보/거절/보류를 구분하세요. 그림을 누르면 원본, GIF 시연은 별도 링크입니다. 원본 크기와 확대를 함께 확인하세요.</p><p><a href="GRAPHICS_HANDOFF.md">Claude 시작 인수인계</a> · <a href="GRAPHICS_ASSET_INDEX.md">전체 색인</a></p><main class="grid">'''+''.join(cards)+'</main>'
    (DOC/'GRAPHICS_GALLERY.html').write_text(page,encoding='utf8')
    docs=set()
    for folder in ['docs/research','docs/references','docs/planning','docs/plans','docs/collab']:
        for f in (ROOT/folder).rglob('*.md'):
            # Include graphics source docs, not another agent's whole history.
            if folder=='docs/collab':
                if f.name.startswith(('GRAPHICS','CLAUDE_GRAPHICS')) or 'UI풍3안' in f.name:docs.add(f)
            elif any(w in f.name for w in ['AI_GAME','AI_SPRITE','AI_COLLAB','USEFUL_TOOLS','ANIMATION','MOTION','ART_BIBLE','HERO_MOTION','RESEARCH_INDEX','칼','라이플','견착','보행','UI풍','공동작업','아트바이블','인수인계']):docs.add(f)
    for name in ['AGENTS.md','docs/COLLAB_BOARD.md','docs/RESEARCH_INDEX.md','assets/characters/ART_FEEDBACK.md','assets/characters/CHARACTER_WORKFLOW.md']:
        f=ROOT/name
        if f.exists():docs.add(f)
    docs.update([DOC/'GRAPHICS_GALLERY.html'])
    scripts=set((ROOT/'tools/sprites').glob('*.py'))
    scripts.update(ROOT/'tools/blender'/n for n in ['inspect_walk_library.py','export_cc0_walk_guide.py'])
    scripts.update(f for f in (ROOT/'tools').glob('*.py') if any(w in f.name for w in ['rifle','pistol','redjacket','ui_style_compare','package_graphics']))
    selected=sorted(assets|docs|scripts)
    entries=[]
    for f in selected:
        item=dict(path=rel(f),bytes=f.stat().st_size,sha256=h(f))
        if f.suffix.lower() in IMAGE_EXT:
            with Image.open(f) as im:item.update(width=im.width,height=im.height,format=im.format,frames=getattr(im,'n_frames',1))
        entries.append(item)
    manifest=dict(date='2026-11-30',scope='graphics/art/history/reproduction scripts, not full game',
        collections=collections,files=entries,total_files=len(entries),image_files=sum(Path(e['path']).suffix.lower() in IMAGE_EXT for e in entries),
        source_bytes=sum(e['bytes'] for e in entries),online_uploaded=False,git_committed_or_pushed=False,
        feedback_images_copied=len(list((ROOT/'assets/characters/references/user_feedback_2026-11').glob('*.png'))),
        generated_originals_copied=len(list((ROOT/'assets/characters/references/generated_thread_2026-11').glob('*.png'))))
    (DOC/'GRAPHICS_FILES.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    missing=[]
    for value in re.findall(r'(?:href|src)="([^"]+)"',page):
        if not (DOC/unquote(value)).resolve().exists():missing.append(value)
    assert not missing,missing
    archive=ROOT/'tmp/graphics_handoff_2026-11-30.zip';archive.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in selected:z.write(f,rel(f))
        z.write(DOC/'GRAPHICS_FILES.json','docs/collab/GRAPHICS_FILES.json')
        z.writestr('START_HERE.md','# 그래픽 인수인계\n\n먼저 docs/collab/GRAPHICS_HANDOFF.md, CLAUDE_GRAPHICS_START.md를 읽고 GRAPHICS_GALLERY.html을 열어 그림을 확인하세요. 실패 시안과 최신 후보를 구분하세요. 이 ZIP은 완전한 게임 배포본이 아닙니다.\n')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(e['path'])).hexdigest()==e['sha256'] for e in entries)
        stored=z.read('docs/collab/GRAPHICS_FILES.json');assert stored==(DOC/'GRAPHICS_FILES.json').read_bytes()
    # Embedded verification omits the final ZIP hash to avoid a self-hash cycle.
    embedded=dict(status='PASS',manifest_files=len(entries),image_files=manifest['image_files'],
        all_manifest_payload_sha256_match=True,zip_crc_ok=True,gallery_links_missing=[],
        note='Final ZIP SHA256 is recorded in the source workspace GRAPHICS_PACKAGE_CHECK.json, not inside the ZIP itself.')
    embedded_bytes=json.dumps(embedded,ensure_ascii=False,indent=2).encode('utf8')
    with zipfile.ZipFile(archive,'a',zipfile.ZIP_DEFLATED) as z:z.writestr('docs/collab/GRAPHICS_PACKAGE_CHECK.json',embedded_bytes)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.read('docs/collab/GRAPHICS_PACKAGE_CHECK.json')==embedded_bytes
    report=dict(zip_path=rel(archive),zip_bytes=archive.stat().st_size,zip_sha256=h(archive),manifest_files=len(entries),
        image_files=manifest['image_files'],zip_entries=len(entries)+3,all_zip_payload_sha256_match=True,
        zip_crc_ok=True,gallery_links_missing=missing,source_files_still_match=all(h(ROOT/e['path'])==e['sha256'] for e in entries))
    assert report['source_files_still_match']
    (DOC/'GRAPHICS_PACKAGE_CHECK.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
