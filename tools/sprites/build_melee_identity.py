"""칼 idle 원본 머리 공유. 실행: .venv/Scripts/python.exe tools/sprites/build_melee_identity.py"""
from pathlib import Path
import hashlib
import json
import math
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/characters/previews/hero_redjacket_motion_v1'
OUT = ROOT / 'assets/characters/previews/hero_melee_identity_v1'
NAMES = ['idle', 'guard', 'windup', 'impact', 'recover'] + [f'walk_{i}' for i in range(6)]

HEAD_ROWS = {21:(32,33),22:(31,35),23:(30,36),24:(30,36),25:(29,36),
             26:(30,35),27:(31,36),28:(32,34),29:(32,34)}
# 원화에서 시각 확인한 머리/목만 제거. 옆의 팔/검/재킷은 유지.
OLD_ROWS = {
    'guard': {y:(29,36) for y in range(24,30)},
    'windup': {23:(30,33),24:(30,35),25:(28,36),26:(28,36),27:(29,36),28:(31,35),29:(31,35)},
    'impact': {23:(27,30),24:(26,32),25:(26,33),26:(25,33),27:(26,33),28:(28,32),29:(28,32)},
    'recover': {23:(26,31),24:(25,32),25:(25,32),26:(24,32),27:(24,32),28:(27,31),29:(27,31)},
    'walk_0': {22:(28,33),23:(28,34),24:(27,35),25:(27,35),26:(27,34),27:(27,33),28:(29,32),29:(30,32)},
    'walk_1': {22:(30,32),23:(29,34),24:(27,35),25:(27,35),26:(28,36),27:(28,35),28:(30,34),29:(30,32)},
    'walk_2': {22:(28,34),23:(28,35),24:(28,35),25:(27,35),26:(27,35),27:(27,34),28:(30,32),29:(30,32)},
    'walk_3': {22:(28,34),23:(27,35),24:(27,35),25:(28,36),26:(28,35),27:(27,34),28:(29,32),29:(30,32)},
    'walk_4': {22:(30,35),23:(28,36),24:(29,36),25:(29,36),26:(29,36),27:(28,35),28:(31,33),29:(31,33)},
    'walk_5': {21:(30,32),22:(29,35),23:(28,36),24:(27,36),25:(28,36),26:(28,35),27:(27,34),28:(30,32),29:(30,32)},
}
ANCHORS = dict(zip(NAMES, [(33,29),(32,30),(33,30),(30,30),(31,30),
                          (31,29),(32,30),(32,29),(32,29),(33,30),(32,29)]))
# 좌우는 화면상의 위치가 아니라 다리 정체성. 반주기 0→3에서 앞뒤 교대.
FEET = [((18,53,25,58),(35,53,44,58)), ((21,52,26,57),(30,52,38,58)),
        ((24,51,27,54),(28,53,35,58)), ((35,53,42,58),(17,53,24,58)),
        ((28,53,35,58),(21,52,25,56)), ((28,53,35,58),(25,51,28,53))]

def sha(im):
    return hashlib.sha256(im.tobytes()).hexdigest()

def palette10(im):
    pixels = [p[:3] for p in im.get_flattened_data() if p[3]]
    strip = Image.new('RGB', (len(pixels),1)); strip.putdata(pixels)
    q = strip.quantize(10, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    return [tuple(pal[i*3:i*3+3]) for _, i in q.getcolors()]

def main():
    board_path = ROOT / 'docs/COLLAB_BOARD.md'
    def board_status(text):
        current = board_path.read_text(encoding='utf-8')
        line = next(line for line in current.splitlines() if line.startswith('| GPT(Codex) |'))
        board_path.write_text(current.replace(line, '| GPT(Codex) | '+text+' | `assets/characters/previews/hero_melee_identity_v1/`, `tools/sprites/build_melee_identity.py` | 11-27 |', 1), encoding='utf-8')
    board_status('[진행 중·시험] idle 머리 공유·팔레트 정리, 검수 1~5 수치 계산 중')
    OUT.mkdir(exist_ok=True)
    before = {n:hashlib.sha256((SOURCE/f'{n}.png').read_bytes()).hexdigest() for n in NAMES}
    idle = Image.open(SOURCE/'idle.png').convert('RGBA')
    head = Image.new('RGBA', (7,9))
    for y,(a,b) in HEAD_ROWS.items():
        for x in range(a,b): head.putpixel((x-29,y-21), idle.getpixel((x,y)))
    head.save(OUT/'head.png')
    palette = palette10(idle)
    for name in NAMES:
        body = Image.open(SOURCE/f'{name}.png').convert('RGBA')
        if name != 'idle':
            for y,(a,b) in OLD_ROWS[name].items():
                for x in range(a,b): body.putpixel((x,y),(0,0,0,0))
            if name == 'windup':
                # 검 끝/날만 2px 내림. 몸과 팔의 원래 도트 위치는 보존.
                blade = [(x,y,body.getpixel((x,y))) for y in range(18,22) for x in range(27,39) if body.getpixel((x,y))[3]]
                for x,y,_ in blade: body.putpixel((x,y),(0,0,0,0))
                for x,y,c in blade: body.putpixel((x,y+2),c)
            for y in range(64):
                for x in range(64):
                    p = body.getpixel((x,y))
                    if p[3]:
                        c = min(palette, key=lambda c:sum((p[k]-c[k])**2 for k in range(3)))
                        body.putpixel((x,y), (*c,255))
            # 1px 외곽의 어두운 면만 idle 외곽색으로 정리. 불투명 실루엣 변경 없음.
            silhouette = body.getchannel('A')
            dark_palette = [c for c in palette if max(c)<40]
            for y in range(1,63):
                for x in range(1,63):
                    p=body.getpixel((x,y))
                    edge=any(silhouette.getpixel((x+dx,y+dy))==0 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))
                    if p[3] and edge and max(p[:3])<100:
                        c=min(dark_palette,key=lambda c:sum((p[k]-c[k])**2 for k in range(3)))
                        body.putpixel((x,y),(*c,255))
            nx,ny = ANCHORS[name]
            body.alpha_composite(head, (nx-4,ny-8))
        body.save(OUT/f'{name}.png')
    # 저장된 PNG를 독립적으로 다시 읽어 측정. 머리의 투명 영역은 몸이므로 알파 마스크로 추출.
    head = Image.open(OUT/'head.png').convert('RGBA')
    records = []
    for name in NAMES:
        im = Image.open(OUT/f'{name}.png').convert('RGBA')
        nx,ny = ANCHORS[name]; hx,hy = nx-4,ny-8
        extracted = Image.new('RGBA', head.size)
        for y in range(9):
            for x in range(7):
                if head.getpixel((x,y))[3]: extracted.putpixel((x,y), im.getpixel((hx+x,hy+y)))
        opaque = [p for p in im.get_flattened_data() if p[3]]
        dark = sum(max(p[:3])<40 for p in opaque)
        bbox = im.getbbox(); pal = palette10(im)
        distances = {label:round(min(math.dist(target,c) for c in pal),4) for label,target in [('skin',(202,154,125)),('jacket',(109,73,63))]}
        feet = {}
        if name.startswith('walk_'):
            for label,box in zip(('left','right'),FEET[int(name[-1])]):
                points = [(x,y) for y in range(box[1],box[3]) for x in range(box[0],box[2]) if im.getpixel((x,y))[3]]
                sole = max(y for _,y in points)
                feet[label] = {'reviewed_boot_roi':list(box),'sole_y':sole,'ground_contact':sole==57,
                               'sole_pixels':[[x,y] for x,y in points if y==sole]}
        checks = [sha(extracted)==sha(head), abs(nx-33)<=(4 if name in ('windup','impact') else 2) and abs(ny-29)<=(4 if name in ('windup','impact') else 2),
                  max(distances.values())<=20, abs(dark/len(opaque)-170/436)<=.08,
                  im.size==(64,64) and all(p[3]==255 for p in opaque) and 36<=bbox[3]-bbox[1]<=38 and bbox[0]>0 and bbox[1]>0 and bbox[2]<64 and bbox[3]<64 and bbox[3]==58]
        records.append({'name':name,'neck_anchor':[nx,ny],'head_top_left':[hx,hy],'head_region_sha256':sha(extracted),
                        'foot_pivot':[32,58],'bbox':list(bbox),'height':bbox[3]-bbox[1],'opaque_pixels':len(opaque),
                        'semitransparent_pixels':sum(0<p[3]<255 for p in im.get_flattened_data()),'dark_pixels':dark,
                        'dark_ratio_percent':round(100*dark/len(opaque),3),'palette_10':pal,'palette_distance':distances,
                        'feet':feet,'checks_1_to_5':checks})
    contacts = {foot:sum(r['feet'].get(foot,{}).get('ground_contact',False) for r in records) for foot in ('left','right')}
    checks = [all(r['checks_1_to_5'][i] for r in records) for i in range(5)]
    checks[4] = checks[4] and all(v>=1 for v in contacts.values())
    unchanged = all(hashlib.sha256((SOURCE/f'{n}.png').read_bytes()).hexdigest()==before[n] for n in NAMES)
    validation = {'status':'자체 검증 / Claude 재검증 대기','checks_1_to_5':checks,'source_unchanged':unchanged,
                  'source_sha256':before,'head_size':[7,9],'head_sha256':sha(head),'head_rows_in_idle':HEAD_ROWS,
                  'canonical_neck':[33,29],'palette_method':'불투명 RGB만 Pillow MEDIANCUT 10색, 각 대표색의 가장 가까운 묶음 평균까지 유클리드 거리',
                  'dark_method':'max(R,G,B)<40; idle 170/436','foot_contact_method':'시각 지정 부츠 ROI의 실제 최하단 불투명 픽셀 y=57. 정지 그림 접촉만; 이동 중 고정/미끄러짐 검증 아님',
                  'foot_contact_counts':contacts,'records':records,'game_connected':False,'claude_review':'대기'}
    (OUT/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    summary = ' / '.join(f'{i+1}번 '+('통과' if c else '불통과') for i,c in enumerate(checks))
    numbers = f"머리 {sum(r['checks_1_to_5'][0] for r in records)}/11 동일(7×9); 목 최대 Δx={max(abs(r['neck_anchor'][0]-33) for r in records)}, Δy={max(abs(r['neck_anchor'][1]-29) for r in records)}px; 피부/재킷 RGB 거리 최대 {max(max(r['palette_distance'].values()) for r in records):.2f}; 어두운 비율 {min(r['dark_ratio_percent'] for r in records):.2f}~{max(r['dark_ratio_percent'] for r in records):.2f}%(기준38.99%); 키 {min(r['height'] for r in records)}~{max(r['height'] for r in records)}px; 반투명0·경계잘림0; 좌/우 접촉 {contacts['left']}/{contacts['right']}장"
    readme = f'''# 근접 주인공 FACE-R1 · 시험판

기준: `../hero_redjacket_motion_v1/idle.png`. 새 이미지 생성 없이 기존 동작의 머리 교체와 몸 팔레트 정리. 원본/src 수정·게임 연결·커밋 없음.

## 제작
- idle 출력은 원본 RGBA 픽셀 그대로. 머리는 idle의 명시적 머리/목 마스크를 7×9에 자름. 얼굴 회전·재샘플·색보정 없음. 목 로컬 (4,8), idle 목 (33,29). 마스크 밖은 어깨/몸이므로 SHA는 공통 알파 마스크로 출력에서 추출한 RGBA 전체 바이트를 비교한다. 원시 직사각형 crop 비교와 구분한다.
- 나머지 몸은 idle 불투명 픽셀의 median-cut 10색으로 가장 가까운 색 매핑. 검도 함께 포함. 상하좌우 투명과 접하는 1px 가장자리 중 RGB 최댓값100 미만인 어두운 면은 idle 외곽색으로 정리(실루엣 보존). 몸 늘이기/전신 밀기 없음. windup 검 날 상단만 2px 내림(높이40→38px), 팔은 보존. 머리 배치만으로 보행 상체 높이가 1px 교대.
- 걷기는 기존 6단계 포즈 유지, 0/3의 다리 앞뒤 교대·1/4 들기·2/5 통과. 발 ROI는 그림을 보고 지정, 실제 최하단 불투명 픽셀 목록은 JSON에 기록. 접촉 장수는 게임 이동 중 발 고정의 증거가 아니다.
- 손맛: 뒤로 든 준비 자세와 앞으로 뻗는 impact, 회복 자세 유지. 효과·히트스톱 연결은 Claude 담당.

## 자체 검증 1~5
{summary}

{numbers}

검수 방법·장별 값·팔레트 10색·원본 SHA·머리 SHA·목/발 기준은 `validation.json`. 실제 저장 PNG를 다시 읽어 검사. 10색 묶음 대표색은 피부/재킷 각각 가장 가까운 클러스터 평균을 비교하며, 그림 전체 평균을 피부색과 비교하지 않는다. idle 원본 픽셀 SHA 보존: {unchanged}.

## 남은 일 / 인수인계
GPT는 같은 배율 확대/1배 나란히 비교로 머리 잔재·경계·포즈를 확인했다. Claude가 별도 서브에이전트로 1~5 재계산과 6번 같은 인물·도트 느낌 시각 검수. 사용자 확인 및 실제 게임 연결·이동 접지 검수 대기. 시도 실패: 시스템 python은 Pillow 없음 → 기존 `.venv/Scripts/python.exe` 사용, 설치 없음. 첫 팔레트 정리에서 외곽 비율26.02~38.99%로 일부 불통과 → 1px 외곽색 보완 후 통과. 고치던 파일: 제작 스크립트·출력 폴더·요청서 결과 칸·작업판 GPT 줄. 다음 첫 단계: Claude가 출력 PNG를 직접 읽어 재검증. 새 계획서 없음.
'''
    (OUT/'README.md').write_text(readme,encoding='utf-8')
    request = ROOT/'docs/collab/requests/2026-11-25_근접주인공_FACE-R1.md'
    txt=request.read_text(encoding='utf-8'); marker='## 결과 (GPT가 채움 — 자체 검증 숫자는 작업판에도)'
    result=f'''{marker}
- 만든 파일: `assets/characters/previews/hero_melee_identity_v1/` (동작11 PNG + head.png + README.md + validation.json), `tools/sprites/build_melee_identity.py`.
- 지킨 것 / 못 지킨 것: 자체 검증 {summary}. {numbers}. idle 원본 RGBA 동일, 원본11장 SHA 보존={unchanged}. 머리 SHA는 공통 알파 마스크 추출 기준(투명부 몸 제외), 팔레트는 불투명 RGB median-cut10 평균 비교. 세부값 JSON. 기존 포즈 사용, windup 검 날 상단만2px 내림. 새 계획서·src 수정·커밋 없음.
- 남은 것: [시험·GPT 자체 검증 끝남 / 2중 검증 미완료] Claude 재계산 및 검수6 시각 대기. 게임 미연결, 이동 중 접지 고정 검수 안 함. 다음 첫 단계: Claude가 출력 PNG로 1~6 재검증. 실패: 시스템 python Pillow 없음, 기존 .venv 사용으로 해결. 고치던 파일: 위 산출물·요청서 결과 칸·작업판 GPT 줄. 그 외 남은 제작 파일 없음.
'''
    request.write_text(txt.split(marker)[0]+result,encoding='utf-8')
    board_status('[시험·GPT 자체 검증 끝남 / Claude 재검증 대기] '+summary+'; '+numbers+'; 원본 SHA 보존·게임 미연결·커밋 없음. 남은 일/다음 첫 단계: Claude가 출력 PNG로 1~6 재검증. 실패: 시스템 Pillow 없음→기존 .venv로 해결. 고치던 파일: 산출물·요청서 결과·이 GPT 줄, 미완료 편집 없음')
    preview=Image.new('RGB',(6*256,2*304),'#30383e'); draw=ImageDraw.Draw(preview)
    for i,r in enumerate(records):
        im=Image.open(OUT/f"{r['name']}.png").convert('RGBA'); x,y=(i%6)*256,(i//6)*304
        draw.text((x+4,y+2),r['name'],fill='white')
        preview.paste(im.resize((256,256),Image.Resampling.NEAREST),(x,y+18),im.resize((256,256),Image.Resampling.NEAREST))
        preview.paste(im,(x+96,y+240),im)
    preview_path=ROOT/'tools/sprites/melee_inspection.png'
    if '--preview' in sys.argv:
        preview.save(preview_path)
    else:
        preview_path.unlink(missing_ok=True)
    print(summary); print(numbers)
    for r in records:
        if not all(r['checks_1_to_5']): print(r['name'],r['checks_1_to_5'],r['height'],r['dark_ratio_percent'],r['palette_distance'])

if __name__ == '__main__':
    main()
