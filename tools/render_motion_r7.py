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

def soft_text(im, s, xy, size=36, color='#ffffff', face='CormorantGaramond', anchor='mm', width=410, shadow=True):
    size = int(size)
    while size > 12 and font(face, size).getlength(s) > width: size -= 1
    fnt = font(face, size)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((xy[0], xy[1] + 2), s, font=fnt, fill=(0, 0, 0, 150), anchor=anchor)
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        im.paste(sh, (0, 0), sh)
    ImageDraw.Draw(im).text(xy, s, font=fnt, fill=color, anchor=anchor)

def film_grade(im, warmth=1.04, sat=1.08, bright=0.95):
    im = ImageEnhance.Brightness(im).enhance(bright)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    return im

def frame(r, f):
    e = r['engineIndex']; v = r['variant']
    name, copy, cat, _, palette = THEMES[r['themeIndex']]
    paper, ink, accent = palette
    phase = 2 * math.pi * f / 72
    wave = math.sin(phase)
    ease = (1 - math.cos(phase)) / 2
    fi = int((1 - math.cos(phase)) * 0.5 * 35)
    sources = [film_grade(Image.fromarray(bank(c)[min(fi, len(bank(c)) - 1)])) for c in r['clips']]
    beat = (f // 12) % 6
    src = sources[[0, 1, 2, 3, 1, 0][beat]]

    # 14 TRUE MUSE MINIMAL LUXURY ENGINES — Luminous full-bleed footage, 1 focal point, ZERO visual clutter!
    if e == 0:
        # Muse "that's a wrap ★ on this year" — Pure White Minimal Gallery Pop
        im = Image.new('RGB', (W, H), '#ffffff')
        sz_w = 340 + int(10 * math.sin(phase * 2))
        sz_h = int(sz_w * 1.18)
        tile(im, src, ((W - sz_w) // 2, 200, sz_w, sz_h), radius=14)
        soft_text(im, copy, (240, 134), 30, '#1a1a1a', 'CormorantGaramond', shadow=False)
        star(im, 392, 126, 11, '#d4af37')
        star(im, 96, 650, 9, '#d4af37')
        soft_text(im, name.lower(), (240, 706), 24, '#6b6b6b', 'CormorantGaramond', shadow=False)
    elif e == 1:
        # Muse Black Cinema Window — Pure #000000 with centered fast-cut 4:5 cinema frame
        im = Image.new('RGB', (W, H), '#000000')
        tile(im, src, (32, 178, 416, 512), radius=12)
        soft_text(im, name.lower(), (240, 742), 26, '#e8e4dc', 'CormorantGaramond', shadow=False)
    elif e == 2:
        # Muse 12-Month 2026 Recap Grid (clean dark #0A0A0C, 12 tight rounded tiles JAN..DEC)
        im = Image.new('RGB', (W, H), '#0a0a0c')
        soft_text(im, '2026', (240, 92), 68, '#ffffff', 'BodoniModa', shadow=False)
        months = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
        active = int(f / 6) % 12
        for k, m in enumerate(months):
            x = 24 + (k % 3) * 148
            y = 172 + (k // 3) * 154
            pic = ImageEnhance.Brightness(sources[k % 4]).enhance(1.05 if active == k else 0.72)
            tile(im, pic, (x, y, 138, 124), radius=10)
            if k == active:
                ImageDraw.Draw(im).rounded_rectangle((x - 1, y - 1, x + 139, y + 125), radius=11, outline='#ffffff', width=2)
            label(im, m, (x + 69, y + 138), '#ffffff' if k == active else '#8a8a92', 11)
    elif e == 3:
        # Muse Romantic Cursive ("Cozy Moments At Home" / "Season to be Jolly") — Bright full-bleed + 1 airy cursive title
        im = sources[0].copy()
        cols = ['#ffffff', '#fff2d8', '#e63946']
        col = cols[v % 3]
        words = copy.split()
        cut = max(1, len(words) // 2)
        lines = [' '.join(words[:cut]), ' '.join(words[cut:])]
        for j, line in enumerate(lines):
            soft_text(im, line, (240, 380 + j * 76 + int(wave * 4)), 62, col, 'Pacifico', width=410)
    elif e == 4:
        # Muse Cut-Out Kinetic Pop — Bright full-bleed + crisp bold stacked editorial accent typography (NO clunky boxes!)
        im = src.copy()
        cols = ['#ffffff', '#d8ff66', '#ff9ebb', '#ffe566']
        col = cols[v % 4]
        words = copy.split()
        for j, w in enumerate(words[:4]):
            y = 330 + j * 64 + int(math.sin(phase + j * 0.7) * 5)
            soft_text(im, w, (240, y), 58, col if j % 2 == 0 else '#ffffff', 'Syne', width=400)
    elif e == 5:
        # Muse Single Minimal iMessage Bubble ("what are you wearing?" / "how's 2026 going?") — Clean full-bleed!
        im = src.copy()
        d = ImageDraw.Draw(im)
        bubble_copy = ["how's 2026 going?", "show me one memory", "what are you wearing?", "take me back here"][v % 4]
        bw = min(370, max(240, int(font('Syne', 21).getlength(bubble_copy)) + 52))
        bx = (W - bw) // 2
        by = 365 + int(wave * 5)
        is_blue = (v % 2 == 0)
        d.rounded_rectangle((bx, by, bx + bw, by + 56), radius=26, fill='#2f7cf6' if is_blue else '#f2f2f7')
        soft_text(im, bubble_copy, (240, by + 28), 21, '#ffffff' if is_blue else '#111111', 'Syne', width=bw - 30, shadow=False)
    elif e == 6:
        # Muse Minimal Camera / Film Timestamp — Pure luminous footage + delicate subtle corner marks & date stamp
        im = src.copy()
        d = ImageDraw.Draw(im)
        for x, y, sx, sy in [(30, 56, 1, 1), (450, 56, -1, 1), (30, 796, 1, -1), (450, 796, -1, -1)]:
            d.line((x, y, x + sx * 24, y), fill=(255, 255, 255), width=2)
            d.line((x, y, x, y + sy * 24), fill=(255, 255, 255), width=2)
        d.ellipse((46, 78, 56, 88), fill='#ff3b30')
        soft_text(im, f'REC  00:0{f // 24}:{f % 24:02d}', (132, 83), 13, '#ffffff', 'SpaceMono')
        soft_text(im, copy.lower(), (240, 756), 24, '#fff4df', 'CormorantGaramond')
    elif e == 7:
        # Muse Overlapping Polaroid Scrapbook — Clean warm dark backdrop + 3 floating soft-shadow Polaroids
        im = Image.new('RGB', (W, H), '#141210' if v % 2 == 0 else '#f4efe6')
        tc = '#f5f2eb' if v % 2 == 0 else '#221f1c'
        rotated(im, sources[0], (38, 128, 224, 272), -8 + wave * 2, '')
        rotated(im, sources[1], (208, 252, 224, 272), 7 - wave * 2, '')
        rotated(im, sources[2], (98, 468, 240, 260), -3 + wave * 1.5, name.upper())
        soft_text(im, copy, (240, 78), 34, tc, 'Pacifico', shadow=False)
    elif e == 8:
        # Muse Minimal Vertical Slits — 4 sleek tall floating vertical panels on pure obsidian/ivory
        bg = '#0c0c0e' if v % 2 == 0 else '#f5f2ec'
        fg = '#ffffff' if v % 2 == 0 else '#18181a'
        im = Image.new('RGB', (W, H), bg)
        gap = 8; sw = (432 - 3 * gap) // 4
        for j in range(4):
            y = 148 + int(22 * math.sin(phase + j * 0.8))
            tile(im, sources[j % 4], (24 + j * (sw + gap), y, sw, 510), radius=10)
        soft_text(im, name.lower(), (240, 738), 30, fg, 'CormorantGaramond', shadow=False)
    elif e == 9:
        # Muse Editorial Grid (clean tight 4-photo collage with 6px gaps + subtle circular cutout accent)
        im = Image.new('RGB', (W, H), '#0c0c0e')
        boxes = [(14, 14, 222, 396), (244, 14, 222, 286), (14, 418, 222, 422), (244, 308, 222, 532)]
        for j, box in enumerate(boxes):
            tile(im, sources[j % 4], box, radius=14)
        circ = cover(sources[beat % 4], 124, 124)
        mask = Image.new('L', (124, 124))
        ImageDraw.Draw(mask).ellipse((0, 0, 123, 123), fill=255)
        cx, cy = 178 + int(wave * 6), 362
        im.paste(circ, (cx, cy), mask)
        ImageDraw.Draw(im).ellipse((cx, cy, cx + 124, cy + 124), outline='#ffffff', width=3)
    elif e == 10:
        # Muse Aesthetic Lowercase Bold ("too busy drinking coffee" / "your routine, your wellness.")
        im = sources[0].copy()
        words = copy.lower().split()
        lines, cur = [], ''
        for w in words:
            if len(cur + ' ' + w) > 13 and cur: lines.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        if cur: lines.append(cur)
        for j, line in enumerate(lines):
            y = 410 + (j - (len(lines) - 1) / 2) * 62 + int(wave * 3)
            soft_text(im, line, (240, y), 52, '#ffffff', 'BodoniModa', width=410)
    elif e == 11:
        # Muse Clean 3-Panel Split Moodboard (full-bleed edge-to-edge 3 editorial panels + 1 crisp title)
        im = Image.new('RGB', (W, H), '#ffffff')
        tile(im, sources[0], (16, 16, 448, 430), radius=12)
        tile(im, sources[1], (16, 456, 219, 316), radius=12)
        tile(im, sources[2], (245, 456, 219, 316), radius=12)
        soft_text(im, name.upper(), (240, 810), 22, '#1a1a1a', 'SpaceMono', shadow=False)
    elif e == 12:
        # Muse Clean 3-Stack Cinema Split (full-bleed 3 horizontal widescreen cinema frames!)
        im = Image.new('RGB', (W, H), '#000000')
        for j in range(3):
            y = 14 + j * 278
            tile(im, sources[j % 4], (14, y, 452, 268), radius=14)
        soft_text(im, copy.lower(), (240, 427), 34, '#ffffff', 'CormorantGaramond')
    else:
        # Muse Spiraling / Floating Editorial Serif Orbit — Luminous full-bleed + airy orbiting words
        im = sources[0].copy()
        phrase = (copy + '  ✦  ').lower()
        rad = 152; step = 2 * math.pi / len(phrase)
        for j, ch in enumerate(phrase):
            a = -math.pi / 2 + j * step + 0.22 * wave
            x = 240 + rad * math.cos(a); y = 420 + rad * math.sin(a)
            glyph = Image.new('RGBA', (52, 60), (0, 0, 0, 0))
            ImageDraw.Draw(glyph).text((26, 30), ch, font=font('CormorantGaramond', 30), fill='#ffffff', anchor='mm')
            glyph = glyph.rotate(-a * 180 / math.pi - 90, resample=Image.Resampling.BICUBIC, expand=True)
            im.paste(glyph, (int(x - glyph.width / 2), int(y - glyph.height / 2)), glyph)
        soft_text(im, name.lower(), (240, 420), 34, '#ffffff', 'Pacifico')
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
    m.update(motionTemplates=old+new,revision=9,updatedAt='2026-12-25T07:35:00Z')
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
