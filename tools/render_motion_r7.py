#!/usr/bin/env python3
"""Reproducible revision-7 artwork. Python 3 + Pillow/numpy + ffmpeg; eight workers.
Raw frames use a pipe as ffmpeg input; all other ffmpeg processes use DEVNULL.
Original v3 entries/assets are never rewritten. Engine recipes live outside schema v3.
"""
import argparse, concurrent.futures as cf, functools, hashlib, json, math, os, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter
ROOT=Path(__file__).resolve().parents[1]
SCRATCH=ROOT.parent
CLIPS=Path(os.environ.get('PICLAB_CLIPS',str(SCRATCH/'mixkit_clips')))
FONTS=Path(os.environ.get('PICLAB_FONTS','/Users/khoabao/Documents/Codex/Projects/SetFrame/Catalog/creative'))
CACHE=Path(tempfile.gettempdir())/'piclab-r7-frames'
W,H=480,854
ENGINES=['whiteGalleryPop','blackCinemaTile','calendar12Months','holidayScriptGlow','cutoutKineticPop','imessageNotesStack','digitalCoreOS','scrapbookPaperclip','minimalVerticalSlits','asymmetricGrid','giantEditorialType','businessMoodboard','windowPaneTriptych','curvedSpiralText']
COMPS=['polaroidPopIn','fastBeatMontage','postageStampGrid','depthTextCutout','depthTextCutout','fastBeatMontage','split2x2Grid','polaroidPopIn','filmStrip35mm','split2x2Grid','depthTextCutout','collageFilm3Stack','collageFilm3Stack','depthTextCutout']
# Title, expressive copy, category, source footage, paper/ink/accent palette.
THEMES=[
('Slow Mornings','a little slower','Food & Cafe','cof_brew cof_cup cof_chemex food_cafe_tea',('#f6f0e6','#29251f','#a53f2b')),
('Saltwater Diary','where we drift','Travel','ocn_waves ocn_walk trv_coastal_boat ocn_sunset',('#f4f0e5','#153937','#b26238')),
('After Hours','meet me after dark','Cinematic','ngt_walk ngt_avenue_bokeh ngt_city_skyline ngt_neon_glasses',('#e9e4de','#19151e','#ed593b')),
('A Year in Bloom','year in frames','2026 Recap','cozy_wildflowers aes_orchid aes_picnic cozy_sunlight_tree',('#fff7e8','#353d26','#aa3239')),
('Studio Studies','atelier notes','Business','sty_studio_shoot sty_urban_window trv_gothic_facade sty_editorial_boots',('#e8e7e0','#262721','#a32e26')),
('Love Letters','always, with you','Love','sum_couple_sunset ngt_couple aes_rain trv_cafe_date',('#f8e7e4','#5c1e27','#ad1832')),
('Soft December','winter light','Winter','cozy_reading_book aes_rain ngt_avenue_bokeh food_cafe_tea',('#eef1ee','#253b44','#9d522b')),
('Everyday Rituals','little joys','Lifestyle','cof_grounds cozy_reading_book cozy_sunlight_tree food_brunch_berries',('#f6f3e8','#273d30','#a26227')),
('Off Duty','wear your mood','Fashion','fash_model sty_sunglasses sty_editorial_boots sum_tropical_dress',('#f1efeb','#29252c','#df3d28')),
('Golden Weekend','nothing but sunshine','Trends','sum_pool_sunlight ocn_palm aes_picnic food_margarita',('#fff0c9','#47311e','#d64d26')),
('Collected Moments',"that's a wrap",'2026 Recap','ngt_party_toast trv_coastal_boat cozy_wildflowers fash_dancer',('#f3f0ea','#252e31','#a43e27')),
('City Geometry','lines of the city','Grids','trv_gothic_facade sty_urban_window ngt_city_skyline cozy_highway_drive',('#f0efeb','#263036','#d34e2d')),
('Signal & Soul','digital mind, analog soul','Digital Core','ngt_neon_glasses ngt_aerial fash_booth ngt_walk',('#dfe9d4','#172c29','#b2f454')),
('Less, But Better','room to breathe','Minimal','ocn_waves cozy_sunlight_tree aes_orchid trv_mountain_road',('#efede5','#373b33','#9a663f')),
('Paper Hearts','keep this feeling','Cut Out','aes_spin sum_couple_sunset cozy_wildflowers aes_picnic',('#fbeee8','#551e32','#f34a65')),
('Dinner at Eight','here for the good things','Holidays','ngt_party_toast food_pastry_cake food_margarita food_brunch_berries',('#f5e9d6','#4b1c21','#ad923f')),
('Poetry in Motion','living for these moments','Aesthetic Fonts','fash_dancer aes_spin ocn_sunset cozy_reading_book',('#f1e8da','#292129','#b74b37')),
('The Long Way','take the scenic route','Travel','trv_mountain_road cozy_highway_drive trv_coastal_boat ocn_palm',('#e9eee9','#263c3d','#b27436')),
('Sunday Table','too busy drinking coffee','Food & Cafe','food_cafe_tea cof_chemex food_pastry_cake cof_cup',('#f4e5d4','#4f2a1b','#b43e27')),
('New Collection','virtual studio','Business','sty_studio_shoot fash_model sty_urban_window fash_camaro',('#e9e9e6','#232526','#c3422b')),
('Your Own Pace','your routine, your wellness','Lifestyle','cozy_sunlight_tree cozy_wildflowers aes_orchid cozy_reading_book',('#eaf0dc','#2d402b','#a47b35')),
('Midnight Wishes','one more beautiful year','Holidays','ngt_sky ngt_party_toast ngt_aerial ocn_sunset',('#f3ebda','#252134','#b69456')),
]
@functools.lru_cache(256)
def font(name,size): return ImageFont.truetype(str(FONTS/(name+'.ttf')),int(size))
def txt(im,s,xy,size=28,color='#222222',face='CormorantGaramond',anchor='mm',width=416):
    size=int(size)
    while size>10 and font(face,size).getlength(s)>width:size-=1
    ImageDraw.Draw(im).text(xy,s,font=font(face,size),fill=color,anchor=anchor)
def label(im,s,xy,color='#222222',size=11,anchor='mm'): txt(im,s,xy,size,color,'SpaceMono',anchor)
def star(im,x,y,r,color):
    pts=[]
    for j in range(8):
        a=j*math.pi/4; rr=r if j%2==0 else r*.22
        pts.append((x+math.cos(a)*rr,y+math.sin(a)*rr))
    ImageDraw.Draw(im).polygon(pts,fill=color)
def cover(im,w,h,shift=0):
    return ImageOps.fit(im,(max(1,int(w)),max(1,int(h))),method=Image.Resampling.BILINEAR,centering=(.5+.12*shift,.5))
def tile(im,src,box,border=0,ink='white',radius=0):
    x,y,w,h=map(int,box); pic=cover(src,w,h)
    if radius:
        mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius,fill=255);im.paste(pic,(x,y),mask)
    else:im.paste(pic,(x,y))
    if border:ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),outline=ink,width=border)
def rotated(im,src,box,angle=0,caption='',paper='#fffdf6'):
    x,y,w,h=map(int,box); card=Image.new('RGB',(w+18,h+52),paper);tile(card,src,(9,9,w,h));label(card,caption,((w+18)//2,h+31),size=10)
    rgba=card.convert('RGBA').rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    shadow=Image.new('RGBA',rgba.size,(0,0,0,0));shadow.putalpha(rgba.getchannel('A').point(lambda a:int(a*.22)));shadow=shadow.filter(ImageFilter.GaussianBlur(5))
    im.paste(shadow,(int(x-9),int(y+5)),shadow);im.paste(rgba,(int(x-14),int(y-8)),rgba)
def prepare_one(path):
    target=CACHE/(path.stem+'.npy')
    if target.exists():return
    cmd=['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(path),'-t','1.5','-vf','fps=24,scale=480:854:force_original_aspect_ratio=increase,crop=480:854','-threads','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    raw=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,check=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
    assert len(a)>=24,path
    np.save(target,a)
@functools.lru_cache(8)
def bank(name):return np.load(CACHE/(name+'.npy'),mmap_mode='r')
def _clip_pools():
    all_stems = sorted(p.stem for p in CLIPS.glob('*.mp4'))
    pools = {}
    for stem in all_stems:
        low = stem.lower()
        if any(k in low for k in ('fash', 'sty_', 'fashion')): pools.setdefault('fashion', []).append(stem)
        if any(k in low for k in ('trv_', 'travel', 'city', 'arch', 'highway')): pools.setdefault('travel', []).append(stem)
        if any(k in low for k in ('cof_', 'food_', 'coffee')): pools.setdefault('food', []).append(stem)
        if any(k in low for k in ('ocn_', 'sum_', 'beach', 'summer', 'sunset')): pools.setdefault('summer', []).append(stem)
        if any(k in low for k in ('ngt_', 'night')): pools.setdefault('night', []).append(stem)
        if any(k in low for k in ('cozy_', 'aes_', 'nature', 'winter', 'lifestyle', 'love')): pools.setdefault('lifestyle', []).append(stem)
    pools['all'] = all_stems
    return pools

def recipes():
    pools = _clip_pools()
    all_clips = pools['all']
    theme_pool_key = {
        'Food & Cafe': 'food', 'Travel': 'travel', 'Cinematic': 'night',
        '2026 Recap': 'all', 'Business': 'travel', 'Love': 'lifestyle',
        'Winter': 'lifestyle', 'Lifestyle': 'lifestyle', 'Fashion': 'fashion',
        'Trends': 'summer', 'Grids': 'travel', 'Digital Core': 'night',
        'Minimal': 'lifestyle', 'Cut Out': 'fashion', 'Holidays': 'food',
        'Aesthetic Fonts': 'summer',
    }
    out=[]
    for i in range(300):
        e=i%14;v=i//14; theme=THEMES[(v+e*3)%22]
        kind='reel' if i<130 else 'story' if i<220 else 'carousel' if i<280 else 'collage'
        slug=re.sub('[^a-z0-9]+','-',theme[0].lower()).strip('-')
        ident=f'{kind}-r7-{re.sub(r"(?<!^)(?=[A-Z])","-",ENGINES[e]).lower()}-{slug}'
        pkey = theme_pool_key.get(theme[2], 'all')
        pool = pools.get(pkey) or all_clips
        if len(pool) < 8: pool = pool + all_clips
        # Distinct 4-clip draw per template using all 118+ clips so adjacent templates never repeat
        base_idx = (i * 3 + v * 7 + e * 5) % len(pool)
        picked = []
        for step in range(4):
            cand = pool[(base_idx + step * 5) % len(pool)]
            if cand in picked:
                cand = all_clips[(i * 7 + step * 11) % len(all_clips)]
            picked.append(cand)
        out.append(dict(index=i,id=ident,engine=ENGINES[e],engineIndex=e,variant=v,themeIndex=(v+e*3)%22,kind=kind,clips=picked,title=f'{theme[0]} / '+['Gallery','Cinema','Twelve Chapters','Love in Script','Paper Pop','Messages','Contact OS','Keepsakes','Quiet Slits','Editorial','Type Study','Studio Board','Window Seat','Orbit'][e]))
    return out

def frame(r,f):
    e=r['engineIndex'];v=r['variant'];name,copy,cat,_,palette=THEMES[r['themeIndex']];paper,ink,accent=palette
    phase=2*math.pi*f/72; wave=math.sin(phase); ease=(1-math.cos(phase))/2
    # A symmetric playback phase closes every underlying footage loop exactly.
    fi=int((1-math.cos(phase))*.5*35)
    sources=[Image.fromarray(bank(c)[min(fi,len(bank(c))-1)]) for c in r['clips']]
    beat=(f//12)%6; src=sources[[0,1,2,3,1,0][beat]]
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    if e==0:
        im.paste('white',(0,0,W,H));label(im,'THE EVERYDAY ARCHIVE',(240,63),ink)
        txt(im,copy,(240,128),46,ink,'CormorantGaramond')
        sz=310+int(14*math.sin(phase*3));x=(W-sz)//2
        tile(im,src,(x,235,sz,sz+80),1,ink)
        tile(im,sources[(beat+1)%4],(310,590,110,125),7,'white')
        label(im,f'FRAME {beat+1:02d} / 06',(105,732),ink)
        star(im,400,189,17,'#b69654');star(im,64,659,11,'#b69654')
        txt(im,'a collection of small things',(240,785),23,ink)
    elif e==1:
        im.paste('#000000',(0,0,W,H));label(im,'PICTURE HOUSE  /  PRIVATE SCREENING',(240,90),'#c1b7a8')
        tile(im,src,(34,213,412,515))
        txt(im,name,(240,165),42,'#f4ecde')
        label(im,f'35MM    TAKE {beat+1:02d}    2026',(240,755),'#b7b0a5')
        ImageDraw.Draw(im).line((34,791,446,791),fill='#77736a',width=1)
        ImageDraw.Draw(im).line((34,791,34+412*ease,791),fill='#e9dcc5',width=2)
    elif e==2:
        txt(im,'2026',(240,93),86,ink,'BodoniModa');label(im,'TWELVE CHAPTERS. ONE BEAUTIFUL YEAR.',(240,155),ink,10)
        months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split();active=int(f/6)%12
        for k,m in enumerate(months):
            x=26+k%3*146;y=205+k//3*139
            pic=ImageEnhance.Brightness(sources[k%4]).enhance(1 if active==k else .7)
            tile(im,pic,(x,y,136,105));ImageDraw.Draw(im).rectangle((x,y+105,x+136,y+130),fill=accent if k==active else paper)
            label(im,m,(x+68,y+117),'white' if k==active else ink,11)
            if k==active:ImageDraw.Draw(im).rectangle((x-2,y-2,x+138,y+132),outline=accent,width=3)
        txt(im,copy,(240,804),30,ink)
    elif e==3:
        im=ImageEnhance.Brightness(sources[0]).enhance(.59)
        colors=['#fff4d6','#efb267','#ef9ca8']; col=colors[v%3]
        words=copy.split();cut=max(1,len(words)//2);lines=[' '.join(words[:cut]),' '.join(words[cut:])]
        for j,line in enumerate(lines):
            opacity=.55+.45*(1-math.cos(phase-j*.7))/2
            layer=im.copy();txt(layer,line,(240,360+j*90+wave*5),64,col,'Pacifico');im=Image.blend(im,layer,opacity)
        label(im,'LET THE LITTLE THINGS BECOME EVERYTHING',(240,740),'#fff3da',10)
        for j in range(13):
            a=j*2.399;star(im,240+math.cos(a)*190,420+math.sin(a)*290,3+3*(1+math.sin(phase+j))/2,col)
    elif e==4:
        im=sources[0].copy();d=ImageDraw.Draw(im)
        d.rectangle((0,82,365,205),fill=accent);txt(im,name.split()[0].upper(),(185+wave*6,142),69,ink if accent=='#b2f454' else paper,'ArchivoBlack',width=340)
        d.rectangle((125,612,480,737),fill=paper);txt(im,'FEEL IT ALL',(300-wave*8,675),45,ink,'ArchivoBlack',width=335)
        rotated(im,sources[1],(45+int(wave*12),300,160,210),-10+wave*4,'SAVE THIS FEELING')
        strip=Image.new('RGB',(280,44),accent);label(strip,'GOOD DAYS / ON REPEAT',(140,22),paper,13)
        strip=strip.rotate(90,expand=True);im.paste(strip,(408,275));star(im,328,513,40,paper)
    elif e==5:
        im=ImageEnhance.Brightness(src).enhance(.78);d=ImageDraw.Draw(im)
        for j,(text,x,w,c) in enumerate([("how's 2026 going?",30,301,'#f3f3f3'),('show me one memory',112,338,'#3478ed')]):
            y=130+j*85+int(math.sin(phase+j)*6);d.rounded_rectangle((x,y,x+w,y+65),radius=24,fill=c);txt(im,text,(x+w/2,y+32),24,'#202020' if j==0 else 'white','Syne',width=w-25)
        d.rounded_rectangle((34,360,282,490),radius=10,fill='#fff8d8');d.rectangle((34,360,282,382),fill='#e9bd43');label(im,'NOTES / TODAY',(158,371),ink,10);txt(im,'remember this.',(157,424),29,ink);txt(im,name.lower(),(157,460),22,ink,width=228)
        d.rectangle((24,710,456,778),fill='#191919');txt(im,copy,(240,743+wave*3),30,'#fff8e7',width=400)
    elif e==6:
        im=ImageEnhance.Brightness(sources[0]).enhance(.65);d=ImageDraw.Draw(im)
        for x,y,sx,sy in [(25,50,1,1),(455,50,-1,1),(25,805,1,-1),(455,805,-1,-1)]:
            d.line((x,y,x+sx*42,y),fill='white',width=2);d.line((x,y,x,y+sy*42),fill='white',width=2)
        d.ellipse((45,75,53,83),fill='#ff553e');label(im,'REC  /  MEMORY.OS',(162,80),'white',12)
        d.rounded_rectangle((48,218,432,626),radius=12,fill='#e4e7df');d.rectangle((48,247,432,249),fill='#222222')
        for j in range(3):d.ellipse((61+j*16,229,68+j*16,236),fill=['#ed655a','#edbf4f','#63bb6c'][j])
        label(im,'ARCHIVE / '+name.upper(),(262,232),ink,10)
        for j in range(4):
            x=62+j%2*183;y=265+j//2*175;tile(im,sources[j],(x,y,172,148));label(im,f'IMG_{j+1:04d}.MOV',(x+86,y+159),ink,10)
        d.line((230,427,250,427),fill='white');d.line((240,417,240,437),fill='white')
        label(im,f'24 FPS    00:00:{f//24:02d}:{f%24:02d}',(240,740),'white',14)
        txt(im,copy,(240,779),23,'white')
    elif e==7:
        d.line((27,0,27,H),fill='#d8c5ab',width=1)
        for y in range(110,820,28):d.line((0,y,480,y),fill='#ded6c5',width=1)
        txt(im,'dear diary,',(150,76),43,ink,'Pacifico')
        rotated(im,sources[0],(55,180,238,285),-9+wave*2,'CHAPTER ONE / '+name.upper())
        rotated(im,sources[1],(183,425,214,255),9-wave*3,'THE DAYS WE KEEP')
        d=ImageDraw.Draw(im);d.polygon([(165,154),(277,169),(273,194),(161,180)],fill='#d2bd8f')
        d.rounded_rectangle((347,398,361,449),radius=7,outline='#636a70',width=3);d.rounded_rectangle((351,402,365,442),radius=6,outline='#93999b',width=2)
        txt(im,"what's your favorite chapter?",(240,790),26,ink)
    elif e==8:
        txt(im,name,(240,106),43,ink);label(im,'A STUDY IN STILLNESS',(240,157),ink)
        count=4+v%2;gap=10;width=(424-(count-1)*gap)//count
        for j in range(count):
            y=241+int(25*math.sin(phase+j*.6));tile(im,sources[j%4],(28+j*(width+gap),y,width,360+(j%2)*52))
        txt(im,copy,(240,752),28,ink);label(im,'LESS, BUT MORE MEANINGFUL',(240,800),ink,10)
    elif e==9:
        label(im,'COLLECTED / '+f'{v+1:02d}',(74,55),ink,10,anchor='lm');txt(im,name,(240,113),47,ink)
        if v%2:boxes=[(24,191,270,335),(304,191,152,162),(304,363,152,163),(24,536,182,188),(216,536,240,188)]
        else:boxes=[(24,191,195,240),(229,191,227,360),(24,441,195,283),(229,561,109,163),(348,561,108,163)]
        for j,box in enumerate(boxes):tile(im,sources[j%4],box,1,ink)
        circ=cover(sources[3],116,116);mask=Image.new('L',(116,116));ImageDraw.Draw(mask).ellipse((0,0,115,115),fill=255);im.paste(circ,(165+int(wave*7),385),mask);ImageDraw.Draw(im).ellipse((165+int(wave*7),385,281+int(wave*7),501),outline=paper,width=5)
        txt(im,copy,(240,784),29,ink)
    elif e==10:
        im=ImageEnhance.Brightness(sources[0]).enhance(.46)
        words=copy.upper().split();lines=[];current=''
        for word in words:
            if len(current+' '+word)>10 and current:lines.append(current);current=word
            else:current=(current+' '+word).strip()
        if current:lines.append(current)
        for j,line in enumerate(lines):txt(im,line,(240+math.sin(phase+j*.45)*5,390+(j-(len(lines)-1)/2)*82),70,paper,'ArchivoBlack',width=440)
        label(im,'MANIFESTO / '+name.upper(),(240,76),paper,11)
        ImageDraw.Draw(im).line((36,711,444,711),fill=paper,width=1);txt(im,'make space for what matters',(240,757),27,paper)
    elif e==11:
        label(im,'DESIGN OFFICE / EST. 2026',(240,61),ink);txt(im,name,(240,126),44,ink,'BodoniModa')
        tile(im,sources[0],(28,208,258,422),1,ink);tile(im,sources[1],(298,208,154,205),1,ink);tile(im,sources[2],(298,425,154,205),1,ink)
        ImageDraw.Draw(im).line((28,673,452,673),fill=ink,width=1)
        txt(im,copy.upper(),(240,717),36,ink,'CormorantGaramond');label(im,'MATERIAL / LIGHT / FORM',(240,775),ink)
        label(im,f'PLATE {v+1:02d}',(42,648),ink,10,anchor='lm')
    elif e==12:
        im.paste('#141916',(0,0,W,H));label(im,'THE VIEW FROM HERE',(240,57),'#e9e1ce')
        for j in range(3):
            y=102+j*224;tile(im,sources[j],(43,y,394,205));d=ImageDraw.Draw(im)
            d.rectangle((238,y,244,y+205),fill='#141916')
            for yy in range(y+10,y+200,26):
                d.rounded_rectangle((23,yy,32,yy+12),radius=2,fill='#d6cbb4');d.rounded_rectangle((448,yy,457,yy+12),radius=2,fill='#d6cbb4')
            label(im,f'{j+1:02d}  /  35MM',(93,y+190),'#fff5de',9)
        txt(im,copy,(240,809),27,'#f1e8d6')
    else:
        im=ImageEnhance.Brightness(sources[0]).enhance(.6)
        phrase=(copy+' / ').upper();radius=175;step=2*math.pi/len(phrase)
        for j,ch in enumerate(phrase):
            a=-math.pi/2+j*step+.16*wave;x=240+radius*math.cos(a);y=416+radius*math.sin(a)
            glyph=Image.new('RGBA',(54,64));ImageDraw.Draw(glyph).text((27,32),ch,font=font('CormorantGaramond',33),fill=paper,anchor='mm')
            glyph=glyph.rotate(-a*180/math.pi-90,resample=Image.Resampling.BICUBIC,expand=True);im.paste(glyph,(int(x-glyph.width/2),int(y-glyph.height/2)),glyph)
        txt(im,'in my',(240,392),40,paper,'Pacifico');txt(im,'own orbit',(240,448),38,paper,'Pacifico')
        for j in range(7):star(im,52+(j*67)%390,140+(j*137)%560,4+3*math.sin(phase+j)**2,paper)
        label(im,name.upper(),(240,765),paper,12)
    return im

def render(r):
    dest=ROOT/'v3'/'previews'/(r['id']+'.mp4');poster=ROOT/'v3'/'posters'/(r['id']+'.jpg')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','480x854','-r','24','-i','pipe:0','-frames:v','72','-an','-c:v','libx264','-preset','fast','-threads','1','-crf','27','-maxrate','560k','-bufsize','280k','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        # Crossfade the final six frames to the exact opening frame to close cut engines.
        opening=frame(r,0)
        for f in range(72):
            im=frame(r,f)
            if f>=66:im=Image.blend(im,opening,(f-65)/6)
            if f==25:im.save(poster,quality=80,optimize=True)
            p.stdin.write(im.tobytes())
        p.stdin.close();err=p.stderr.read();assert p.wait()==0,err.decode()
    except BaseException:
        p.kill();p.wait();dest.unlink(missing_ok=True);raise
    return r['id'],dest.stat().st_size

def add_manifest(rs):
    path=ROOT/'v3/manifest.json';m=json.loads(path.read_text());old=[t for t in m['motionTemplates'] if '-r7-' not in t['id']];assert len(old)==100
    # Explicit nulls preserve the legacy optional values while completing required keys.
    for t in old:
        for key in ('bubbleText','curvedText'):t.setdefault(key,None)
        if t['compositionStyle']=='tornPaperScrapbook':t['compositionStyle']='polaroidPopIn'
    new=[]
    for r in rs:
        i=r['index'];e=r['engineIndex'];theme=THEMES[r['themeIndex']];cat=theme[2]
        # Make archetype-driven discovery explicit without introducing unsupported enums.
        if e==2:cat='2026 Recap'
        elif e==4:cat='Cut Out'
        elif e==6:cat='Digital Core'
        elif e==8:cat='Minimal'
        elif e==9:cat='Grids'
        elif e==10:cat='Aesthetic Fonts'
        elif e==11:cat='Business'
        slots=12 if e==2 else 6 if e in (0,1,5) else 4 if e in (6,8,9) else 3 if e in (7,11,12) else 1
        t=dict(id=r['id'],title=r['title'],kind=r['kind'],category=cat,badge='Free' if i<12 else 'Pro',premium=i>=12,ratio='9:16',duration=3.0,slotCount=slots,posterImage='posters/'+r['id']+'.jpg',previewVideo='previews/'+r['id']+'.mp4',lutID=m['luts'][(i*7)%len(m['luts'])]['id'],lutIntensity=.65,filmFX=dict(grain=.08,dust=.02,halation=.1,lightLeak=0,softGlow=.06,chromaticAberration=0,vhs=0,showsDateStamp=False),transition=['crossfade','flashWhite','crossfade','crossfade','whipLeft','flashWhite','glitch','crossfade','crossfade','crossfade','crossfade','crossfade','filmBurn','crossfade'][e],clipMotion='beatPulse',frameStyle=['outline','film35mm','postage','outline','tornPaper','outline','camcorder','polaroid','outline','outline','outline','outline','film35mm','outline'][e],captionMotion=['bouncePop','fade','fade','rise','bouncePop','typewriter','glitchSnap','rise','fade','fade','scalePulse','fade','fade','fade'][e],titleText=theme[1],subtitleText=theme[0].upper(),audioTrackID=m['audioTracks'][i%len(m['audioTracks'])]['id'],slotDurations=[3.0/slots]*slots,compositionStyle=COMPS[e],bubbleText="how's 2026 going?" if e==5 else None,curvedText=theme[1] if e==13 else None,accentBadge='2026' if e==2 else f'{r["variant"]+1:02d}')
        new.append(t)
    m.update(motionTemplates=old+new,revision=8,updatedAt='2026-12-25T07:20:00Z')
    path.write_text(json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
    (ROOT/'tools/motion-r7-recipes.json').write_text(json.dumps(rs,indent=2)+'\n')

def sheet(rs,path):
    chosen=[rs[e+14*v] for v in [0,3,6,9,12,15] for e in range(14)]+[rs[e+14*18] for e in range(12)]
    out=Image.new('RGB',(12*160,8*310),'#f1eee8')
    for n,r in enumerate(chosen):
        x=n%12*160;y=n//12*310;im=Image.open(ROOT/'v3/posters'/(r['id']+'.jpg'));im.thumbnail((150,267));out.paste(im,(x+5,y+4));label(out,f'{r["index"]+1:03d} / {r["engine"]}',(x+80,y+281),size=9);txt(out,THEMES[r['themeIndex']][0],(x+80,y+298),12,width=150)
    out.save(path,quality=90)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--sample',action='store_true');ap.add_argument('--workers',type=int,default=8);ap.add_argument('--sheet',type=Path);args=ap.parse_args();CACHE.mkdir(exist_ok=True)
    rs=recipes()
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:list(pool.map(prepare_one,sorted(CLIPS.glob('*.mp4'))))
    chosen=rs[:14] if args.sample else rs
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(render,r) for r in chosen]
        for n,fut in enumerate(cf.as_completed(futures),1):
            ident,size=fut.result();print(f'{n}/{len(chosen)} {ident}: {size/1000:.0f} KB',flush=True)
    if not args.sample:add_manifest(rs)
    if args.sheet:sheet(rs,args.sheet)
if __name__=='__main__':main()
