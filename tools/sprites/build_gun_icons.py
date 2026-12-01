"""총 부품/탄 아이콘: 독립 픽셀 설계, 외부 패키지 없이 PNG 생성/재검증."""
from pathlib import Path
import binascii
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/ui/icons'
HEX = {
    'K': '0E0C0D', 'D': '3A434D', 'M': '525C66', 'L': '6E7780',
    'H': '8C949B', 'S': 'B4B8B8', 'R': '5A4A3C', 'T': '7A6048',
    'O': 'D9822B', 'Y': 'F2B544', 'X': 'B8392C', 'E': 'E6E0D2',
}
PAL = {k: tuple(bytes.fromhex(v)) + (255,) for k, v in HEX.items()}
CLEAR = (14, 12, 13, 0)

# 11px 전용: 9×9 내부 설계 + 외곽선 여백. 24px 그림의 축소본이 아님.
SMALL = {
    'muzzle_suppressor': [
        '.........', '.........', '.LHHHHHL.', 'HMMTMMMH.',
        'MDDTDDDM.', '.DDDDDDD.', '.........', '.........', '.........'],
    'muzzle_long_barrel': [
        '.......H.', '.......M.', '.LHHHHHHL', '.MDDDDDDD',
        '..DD.....', '..D......', '.........', '.........', '.........'],
    'mag_extended': [
        '..HHHH...', '..MLLM...', '..MLDM...', '..MLDM...',
        '..MLDM...', '..MLDM...', '...MDM...', '...MDM...', '...HHHH..'],
    'mag_tactical': [
        '......YY.', '.....Y..Y', '.....Y.YY', '.HHH.....',
        '.MLM.....', '.MLM.....', '.MDM.....', '.MDM.....', '.HHHH....'],
    'mag_taped': [
        '.HHH.....', '.MLM.HHH.', '.MLM.MDM.', '.TTTTTTM.',
        '.RRRRRRM.', '.MDM.MLM.', '.HHH.MLM.', '.....MLM.', '.....HHH.'],
    'sight_laser': [
        '.........', '.........', '..HHHH...', '.HLLLHM..',
        '.MDDDDM.X', '.MDDDDM..', '..DDDD...', '..MD.....', '.........'],
    'sight_reflex': [
        '..HHHHH..', '.HL...LH.', '.M.....M.', '.M..X..M.',
        '.M.....M.', '..MD.DM..', '..MLLLM..', '.HHHHHHH.', '.........'],
    'trigger_auto': [
        '.HHHHH...', '.M...H...', '.M...H...', '.M..H....',
        '.M.H.....', '.M.H.....', '.ML......', '.........', '.Y..Y..Y.'],
    'trigger_burst': [
        '.HHHHH...', '.M...H...', '.M...H...', '.M..H....',
        '.M.H.....', '.ML......', '.Y..Y..Y.', '.O..O..O.', '.Y..Y..Y.'],
    'ammo_normal': [
        '....Y....', '...YYY...', '...YOY...', '...TOT...',
        '...YOT...', '...YOT...', '...YOT...', '...YOT...', '..YYYYY..'],
    'ammo_hollow': [
        '...O.O...', '...OTO...', '...OTO...', '...TOT...',
        '..YYOTT..', '..YOOTT..', '..YOOTT..', '..YOOTT..', '..YYYYY..'],
    'ammo_ap': [
        '....S....', '....H....', '...SHH...', '...LHD...',
        '...LHD...', '..YYOTT..', '..YOOTT..', '..YOOTT..', '..YYYYY..'],
}


class Canvas:
    def __init__(self, w, h, bg=CLEAR):
        self.w, self.h = w, h
        self.p = [bg] * (w * h)

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y * self.w + x] = PAL[c] if isinstance(c, str) else c

    def rect(self, box, c):
        x0, y0, x1, y1 = box
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def line(self, points, c, width=1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = abs(x1-x0), -abs(y1-y0)
            sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
            err = dx + dy
            while True:
                self.rect((x0, y0, x0+width-1, y0+width-1), c)
                if (x0, y0) == (x1, y1):
                    break
                e2 = 2 * err
                if e2 >= dy:
                    err += dy
                    x0 += sx
                if e2 <= dx:
                    err += dx
                    y0 += sy

    def poly(self, points, c):
        # 정수 픽셀 중심의 scanline 채움. 테두리는 최종 마스크에서 1px 생성.
        for y in range(min(p[1] for p in points), max(p[1] for p in points)+1):
            xs = []
            for (x0,y0),(x1,y1) in zip(points, points[1:]+points[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y-y0)*(x1-x0)/(y1-y0))
            xs.sort()
            for a,b in zip(xs[::2], xs[1::2]):
                for x in range(int(a+0.999999), int(b)+1):
                    self.put(x, y, c)
        self.line(points+points[:1], c)

    def outline(self):
        original = self.p[:]
        for y in range(self.h):
            for x in range(self.w):
                if original[y*self.w+x][3]:
                    for dy in (-1,0,1):
                        for dx in (-1,0,1):
                            nx,ny = x+dx,y+dy
                            if 0 <= nx < self.w and 0 <= ny < self.h and not original[ny*self.w+nx][3]:
                                self.put(nx,ny,'K')

    def paste(self, source, x0, y0, scale=1):
        for y in range(source.h):
            for x in range(source.w):
                c = source.p[y*source.w+x]
                if c[3]:
                    self.rect((x0+x*scale,y0+y*scale,x0+(x+1)*scale-1,y0+(y+1)*scale-1),c)


def small(name):
    c = Canvas(11,11)
    assert len(SMALL[name]) == 9
    for y,row in enumerate(SMALL[name]):
        assert len(row) == 9, (name,row)
        for x,ch in enumerate(row):
            if ch != '.':
                c.put(x+1,y+1,ch)
    c.outline()
    return c


def large(name):
    c = Canvas(24,24)
    if name == 'muzzle_suppressor':
        c.poly([(3,9),(5,7),(19,7),(21,9),(21,14),(19,16),(5,16),(3,14)],'M')
        c.rect((5,8,19,9),'H'); c.rect((4,13,20,14),'D')
        c.rect((8,7,10,16),'T'); c.line([(8,8),(10,9)],'E')
        c.rect((16,7,17,16),'L'); c.put(16,8,'S'); c.put(17,15,'R')
        c.rect((20,10,21,13),'K'); c.line([(5,11),(6,11)],'L'); c.put(13,14,'R')
    elif name == 'muzzle_long_barrel':
        c.rect((3,10,21,12),'M'); c.line([(4,10),(21,10)],'H')
        c.rect((3,13,6,15),'D'); c.rect((3,9,5,13),'L')
        c.rect((17,6,18,9),'M'); c.rect((16,6,19,6),'H')
        c.rect((20,9,21,13),'D'); c.put(20,10,'S'); c.put(7,12,'R')
        c.line([(8,13),(10,13)],'D')
    elif name == 'mag_extended':
        c.poly([(7,3),(15,3),(15,13),(14,19),(12,21),(6,20),(7,13)],'M')
        c.rect((7,3,15,4),'H'); c.line([(8,6),(8,13),(7,18)],'H')
        c.line([(13,6),(13,13),(12,18)],'D')
        c.line([(10,6),(10,13),(9,17)],'L'); c.rect((6,20,13,21),'D')
        c.line([(7,20),(12,20)],'H'); c.put(14,14,'R'); c.put(7,18,'T')
    elif name == 'mag_tactical':
        c.rect((4,10,10,20),'M'); c.rect((4,10,10,11),'H')
        c.rect((5,13,5,18),'L'); c.rect((8,13,9,18),'D')
        c.rect((3,20,11,21),'H'); c.put(9,19,'R')
        c.line([(13,12),(12,9),(13,6),(16,4),(19,5),(21,8)],'Y')
        c.line([(21,5),(21,9),(17,9)],'Y'); c.put(14,6,'O')
    elif name == 'mag_taped':
        c.rect((4,3,10,18),'M'); c.rect((13,6,19,21),'M')
        c.rect((4,3,10,4),'H'); c.rect((13,20,19,21),'H')
        c.line([(5,6),(5,16)],'L'); c.line([(17,8),(17,18)],'L')
        c.rect((9,6,10,17),'D'); c.rect((13,7,14,18),'D')
        c.poly([(4,10),(19,12),(19,15),(4,13)],'T')
        c.line([(4,10),(19,12)],'E'); c.line([(5,13),(18,15)],'R')
        c.rect((4,18,10,19),'D'); c.rect((13,5,19,6),'D')
    elif name == 'sight_laser':
        c.poly([(4,8),(7,6),(16,6),(18,9),(18,15),(4,15)],'M')
        c.rect((6,7,15,8),'H'); c.rect((6,10,13,13),'D')
        c.rect((5,16,13,18),'D'); c.line([(6,16),(12,16)],'L')
        c.rect((17,10,18,13),'K'); c.rect((20,10,21,11),'X')
        c.put(5,9,'S'); c.put(14,13,'R'); c.put(15,10,'L')
    elif name == 'sight_reflex':
        c.line([(5,14),(4,6),(7,3),(16,3),(19,6),(18,14)],'M',2)
        c.line([(6,5),(8,4),(16,4),(17,6)],'H')
        c.line([(6,13),(8,16),(15,16),(17,13)],'D',2)
        c.rect((7,18,17,20),'M'); c.line([(7,18),(17,18)],'H')
        c.put(11,10,'X'); c.put(12,10,'X'); c.put(12,9,'X')
        c.put(7,6,'S'); c.put(17,14,'R')
    elif name in ('trigger_auto','trigger_burst'):
        c.line([(5,14),(4,6),(6,3),(15,3),(18,6),(17,12),(14,15),(7,15)],'M',2)
        c.line([(6,4),(15,4),(17,6)],'H')
        c.line([(13,5),(13,8),(11,11),(10,11)],'H',2)
        c.put(5,12,'R'); c.put(7,15,'D')
        if name == 'trigger_auto':
            for x in (5,11,17):
                c.rect((x,19,x+1,20),'Y')
        else:
            for x in (5,11,17):
                c.put(x+1,18,'Y'); c.rect((x,19,x+2,21),'O'); c.put(x,20,'Y')
    elif name == 'ammo_normal':
        c.poly([(10,3),(12,3),(14,6),(14,9),(8,9),(8,6)],'O')
        c.line([(10,4),(9,6),(9,8)],'Y')
        c.rect((8,10,14,19),'O'); c.rect((8,10,9,18),'Y'); c.rect((13,11,14,19),'T')
        c.rect((7,20,15,21),'Y'); c.line([(8,19),(14,19)],'R'); c.put(11,13,'T')
    elif name == 'ammo_hollow':
        c.poly([(8,4),(10,4),(10,6),(12,6),(12,4),(14,4),(14,10),(8,10)],'O')
        c.rect((10,4,12,5),'K'); c.put(11,4,CLEAR); c.put(8,5,'Y')
        c.rect((7,11,15,19),'O'); c.rect((8,11,9,18),'Y'); c.rect((14,11,15,19),'T')
        c.line([(8,10),(14,10)],'R'); c.rect((6,20,16,21),'Y')
        c.line([(7,19),(15,19)],'R'); c.put(12,14,'T')
    elif name == 'ammo_ap':
        c.poly([(11,2),(14,9),(14,12),(8,12),(8,9)],'H')
        c.line([(11,3),(10,7),(9,10)],'S'); c.line([(12,6),(13,10),(13,12)],'L')
        c.rect((7,13,15,19),'O'); c.rect((8,13,9,18),'Y'); c.rect((14,13,15,19),'T')
        c.line([(8,12),(14,12)],'D'); c.rect((6,20,16,21),'Y')
        c.line([(7,19),(15,19)],'R')
    else:
        raise ValueError(name)
    c.outline()
    return c


def png_write(path, c):
    def chunk(kind, data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',binascii.crc32(kind+data)&0xffffffff)
    rows = b''.join(b'\x00'+bytes(v for p in c.p[y*c.w:(y+1)*c.w] for v in p) for y in range(c.h))
    data = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',c.w,c.h,8,6,0,0,0))
    data += chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b'')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)


def png_read(path):
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos, compressed = 8,b''
    while pos < len(data):
        n = struct.unpack('>I',data[pos:pos+4])[0]
        kind, body = data[pos+4:pos+8],data[pos+8:pos+8+n]
        assert binascii.crc32(kind+body)&0xffffffff == struct.unpack('>I',data[pos+8+n:pos+12+n])[0]
        if kind == b'IHDR':
            w,h,depth,mode,_,_,_ = struct.unpack('>IIBBBBB',body)
            assert (depth,mode) == (8,6)
        elif kind == b'IDAT':
            compressed += body
        pos += 12+n
    raw = zlib.decompress(compressed)
    assert len(raw) == h*(1+w*4)
    c = Canvas(w,h)
    for y in range(h):
        row = raw[y*(1+w*4):(y+1)*(1+w*4)]
        assert row[0] == 0
        c.p[y*w:(y+1)*w] = [tuple(row[i:i+4]) for i in range(1,len(row),4)]
    return c


# 5×7 비트맵 영문. 글자도 보간/안티앨리어싱 없이 출력.
FONT = {
'A':['01110','10001','10001','11111','10001','10001','10001'],
'B':['11110','10001','10001','11110','10001','10001','11110'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'D':['11110','10001','10001','10001','10001','10001','11110'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'G':['01111','10000','10000','10111','10001','10001','01111'],
'H':['10001','10001','10001','11111','10001','10001','10001'],
'I':['11111','00100','00100','00100','00100','00100','11111'],
'J':['00111','00010','00010','00010','10010','10010','01100'],
'K':['10001','10010','10100','11000','10100','10010','10001'],
'L':['10000','10000','10000','10000','10000','10000','11111'],
'M':['10001','11011','10101','10101','10001','10001','10001'],
'N':['10001','11001','10101','10011','10001','10001','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'P':['11110','10001','10001','11110','10000','10000','10000'],
'Q':['01110','10001','10001','10001','10101','10010','01101'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'U':['10001','10001','10001','10001','10001','10001','01110'],
'V':['10001','10001','10001','10001','10001','01010','00100'],
'W':['10001','10001','10001','10101','10101','10101','01010'],
'X':['10001','10001','01010','00100','01010','10001','10001'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
'Z':['11111','00001','00010','00100','01000','10000','11111'],
'0':['01110','10001','10011','10101','11001','10001','01110'],
'1':['00100','01100','00100','00100','00100','00100','01110'],
'2':['01110','10001','00001','00010','00100','01000','11111'],
'3':['11110','00001','00001','01110','00001','00001','11110'],
'4':['00010','00110','01010','10010','11111','00010','00010'],
'_':['00000','00000','00000','00000','00000','00000','11111'],
' ':['00000']*7,
}


def text(c,s,x,y,scale=1,color='E'):
    for ch in s.upper():
        for gy,row in enumerate(FONT[ch]):
            for gx,b in enumerate(row):
                if b == '1':
                    c.rect((x+gx*scale,y+gy*scale,x+(gx+1)*scale-1,y+(gy+1)*scale-1),color)
        x += 6*scale


def sheet(icons):
    s = Canvas(1120,700,PAL['D'])
    text(s,'BUSAN  GUN PARTS AND AMMO',20,14,2)
    text(s,'11X11 AND 24X24   4X NEAREST PIXELS   NATIVE SIZE BELOW',20,38)
    for i,name in enumerate(SMALL):
        x,y = 16+(i%4)*276,64+(i//4)*208
        s.rect((x,y,x+267,y+195),'K')
        text(s,name,x+8,y+9)
        # 미리보기 바탕만 체크무늬. 실제 아이콘 PNG 배경은 투명.
        for yy in range(96):
            for xx in range(244):
                s.put(x+8+xx,y+28+yy,'L' if (xx//8+yy//8)%2 else 'H')
        s.paste(icons[11,name],x+24,y+54,4)
        s.paste(icons[24,name],x+132,y+28,4)
        text(s,'11X11  4X',x+12,y+132)
        text(s,'24X24  4X',x+132,y+132)
        s.rect((x+8,y+146,x+251,y+184),'H')
        s.paste(icons[11,name],x+30,y+159)
        s.paste(icons[24,name],x+168,y+153)
        text(s,'1X',x+54,y+161,color='K')
        text(s,'1X',x+208,y+161,color='K')
    png_write(OUT/'sheet.png',s)


def validate():
    report = {'files':0,'correct_size':0,'partial_alpha_pixels':0,'outside_palette_colors':[],
              'opaque_pure_black_pixels':0,'opaque_pure_white_pixels':0,
              'all_pure_black_rgb_pixels':0,'all_pure_white_rgb_pixels':0,
              'silhouette_equal_pairs_11':[],'normalized_silhouette_equal_pairs_11':[],
              'items':[]}
    outside, masks, normalized = set(),{},{}
    for size in (11,24):
        for name in SMALL:
            c = png_read(OUT/str(size)/(name+'.png'))
            report['files'] += 1
            report['correct_size'] += (c.w,c.h) == (size,size)
            report['partial_alpha_pixels'] += sum(0 < p[3] < 255 for p in c.p)
            colors = {p for p in c.p if p[3]}
            outside.update(colors-set(PAL.values()))
            report['opaque_pure_black_pixels'] += c.p.count((0,0,0,255))
            report['opaque_pure_white_pixels'] += c.p.count((255,255,255,255))
            report['all_pure_black_rgb_pixels'] += sum(p[:3] == (0,0,0) for p in c.p)
            report['all_pure_white_rgb_pixels'] += sum(p[:3] == (255,255,255) for p in c.p)
            points = [(x,y) for y in range(size) for x in range(size) if c.p[y*size+x][3]]
            x0,y0 = min(x for x,y in points),min(y for x,y in points)
            if size == 11:
                masks[name] = tuple(p[3]>0 for p in c.p)
                normalized[name] = tuple(sorted((x-x0,y-y0) for x,y in points))
            report['items'].append({'file':f'{size}/{name}.png','size':[c.w,c.h],
                'opaque_pixels':len(points),'colors':len(colors),
                'bbox':[x0,y0,max(x for x,y in points)+1,max(y for x,y in points)+1]})
    report['outside_palette_colors'] = sorted(outside)
    names = list(SMALL)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            if masks[a] == masks[b]:
                report['silhouette_equal_pairs_11'].append([a,b])
            if normalized[a] == normalized[b]:
                report['normalized_silhouette_equal_pairs_11'].append([a,b])
    assert report['files'] == report['correct_size'] == 24
    assert report['partial_alpha_pixels'] == 0
    assert not outside
    assert report['opaque_pure_black_pixels'] == report['opaque_pure_white_pixels'] == 0
    assert report['all_pure_black_rgb_pixels'] == report['all_pure_white_rgb_pixels'] == 0
    assert not report['silhouette_equal_pairs_11']
    assert not report['normalized_silhouette_equal_pairs_11']
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return report


def main():
    icons = {}
    for name in SMALL:
        for size,draw in ((11,small),(24,large)):
            c = draw(name)
            icons[size,name] = c
            png_write(OUT/str(size)/(name+'.png'),c)
    sheet(icons)
    r = validate()
    print(json.dumps({k:v for k,v in r.items() if k != 'items'},ensure_ascii=False))


if __name__ == '__main__':
    main()
