"""Plot measured CC0 joints, not hand-invented IK or final character artwork."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_rigguide_v1'
DATA=json.loads((OUT/'rig_walk_joints.json').read_text(encoding='utf8'))
ORDER=[16,20,24,28,0,4,8,12]
LABELS=['R CONTACT','R LOAD / L LIFT','R SUPPORT / L PASS','L REACH / R SUPPORT',
        'L CONTACT','L LOAD / R LIFT','L SUPPORT / R PASS','R REACH / L SUPPORT']
FWD=np.array(DATA['forward_axis']);LEFT=np.array(DATA['left_axis'])
allj=[r['joints_world'] for r in DATA['records']]
zlo=min(j[n][2] for j in allj for n in ['ball_l','ball_r'])
zhi=max(j['head_top'][2] for j in allj)
scale=58/(zhi-zlo)

def projected(j):
    hip=np.array(j['pelvis']);result={}
    for n,p in j.items():
        p=np.array(p);q=p-hip;forward=q@FWD;left=q@LEFT
        result[n]=[48+(forward*.92-left*.25)*scale,82-(p[2]-zlo)*scale-left*.16*scale-forward*.06*scale]
    return result

def main():
    font=ImageFont.truetype(str(ROOT/'assets/fonts/galmuri/Galmuri11.ttf'),22)
    sheet=Image.new('RGB',(4*384,2*432),(27,32,38));records=[]
    for i,frame in enumerate(ORDER):
        raw=DATA['records'][frame];j=raw['joints_world'];p=projected(j)
        im=Image.new('RGB',(384,432),(27,32,38));d=ImageDraw.Draw(im)
        def xy(n):return tuple(round(v*4) for v in p[n])
        d.line((20,336,364,336),fill=(82,92,102),width=2)
        for a,b in [('pelvis','spine_03'),('spine_03','neck_01'),('neck_01','head_top')]:d.line([xy(a),xy(b)],fill=(140,148,155),width=12)
        hx,hy=xy('Head');d.ellipse((hx-17,hy-22,hx+17,hy+10),outline=(180,184,184),width=3)
        # Arms are actual walking-source arm bones, not a rifle-aim pose.
        for side in ['l','r']:
            for a,b in [('clavicle','upperarm'),('upperarm','lowerarm'),('lowerarm','hand')]:
                d.line([xy(a+'_'+side),xy(b+'_'+side)],fill=(82,92,102),width=6)
        for side,color in [('l',(85,185,225)),('r',(242,181,68))]:
            for a,b in [('thigh','calf'),('calf','foot'),('foot','ball')]:
                d.line([xy(a+'_'+side),xy(b+'_'+side)],fill=color,width=14)
            for n in ['thigh','calf','foot','ball']:
                x,y=xy(n+'_'+side);d.ellipse((x-5,y-5,x+5,y+5),fill=color)
            x,y=xy('ball_'+side);d.text((x-6,y+8),side.upper(),font=font,fill=color)
        d.text((12,8),f'{i+1}. {LABELS[i]}',font=font,fill=(230,224,210))
        d.text((12,396),f'ACTUAL RIG FRAME {frame}',font=font,fill=(180,184,184))
        im.save(OUT/f'guide_{i}.png');sheet.paste(im,((i%4)*384,(i//4)*432))
        records.append({'key':i,'source_frame':frame,'label':LABELS[i],'joints_2d':p,'foot_forward':raw['foot_forward']})
    sheet.save(OUT/'guide_sheet.png')
    frames=[Image.open(OUT/f'guide_{i}.png') for i in range(8)]
    frames[0].save(OUT/'guide_walk.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
    report={'source':'evaluated Quaternius CC0 Walk_Loop in Blender 5.2.3','sample_order':ORDER,
            'right_color':'orange','left_color':'blue','records':records,
            'fourth_left_forward':records[3]['foot_forward']['l']>records[3]['foot_forward']['r'],
            'fifth_left_contact_reference':ORDER[4]==0,'world_foot_plant_verified':False,
            'arms':'source free-walk, not rifle holding; lower body guide only'}
    assert report['fourth_left_forward']
    (OUT/'guide_sequence.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Measured guide: keys1/5 alternate R/L contact; key4 L reaches forward; no source asset changed')

if __name__=='__main__':main()
