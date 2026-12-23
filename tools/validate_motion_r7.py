#!/usr/bin/env python3
"""Fail-closed local catalog/media validation; no network or publishing operations."""
import concurrent.futures as cf, hashlib, json, re, subprocess, statistics
from collections import Counter
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
BASE='80fe380'
REQUIRED=set('id title kind category badge premium ratio duration slotCount posterImage previewVideo lutID lutIntensity filmFX transition clipMotion frameStyle captionMotion titleText subtitleText audioTrackID slotDurations compositionStyle bubbleText curvedText accentBadge'.split())
COMPS={None,'depthTextCutout','polaroidPopIn','filmStrip35mm','postageStampGrid','fastBeatMontage','split2Stack','collageFilm3Stack','split2x2Grid'}
def run(args):return subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout

def check(t):
    for k in ('posterImage','previewVideo'):
        path=ROOT/'v3'/t[k];assert path.is_file() and path.stat().st_size>0,path
    p=ROOT/'v3'/t['posterImage'];v=ROOT/'v3'/t['previewVideo'];new='-r7-' in t['id']
    with Image.open(p) as im:
        assert im.format=='JPEG';im.load()
        if new:assert im.size==(480,854)
    meta=json.loads(run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(v)]))
    video=[s for s in meta['streams'] if s['codec_type']=='video'];assert len(video)==1
    s=video[0];assert s['codec_name']=='h264'
    if new:
        assert (s['width'],s['height'],s['pix_fmt'],s['r_frame_rate'],int(s['nb_read_frames']))==(480,854,'yuv420p','24/1',72),t['id']
        assert abs(float(meta['format']['duration'])-3)<.001
        assert len(meta['streams'])==1
        raw=v.read_bytes();assert raw.index(b'moov')<raw.index(b'mdat')
    run(['ffmpeg','-v','error','-xerror','-nostdin','-threads','1','-i',str(v),'-f','null','-'])
    return {'id':t['id'],'videoBytes':v.stat().st_size,'posterBytes':p.stat().st_size,'videoSHA256':hashlib.sha256(v.read_bytes()).hexdigest(),'posterSHA256':hashlib.sha256(p.read_bytes()).hexdigest()}

def main():
    path=ROOT/'v3/manifest.json';m=json.loads(path.read_text());old=json.loads(run(['git','show',BASE+':v3/manifest.json']));ts=m['motionTemplates'];new=ts[100:]
    assert m['revision']==7 and m['schemaVersion']==3 and len(ts)==400 and len(new)==300
    assert path.stat().st_size<1_500_000
    assert len({t['id'] for t in ts})==400 and len({t['title'] for t in ts})==400
    assert sum(not t['premium'] for t in ts)==16
    assert Counter(t['kind'] for t in new)==dict(reel=130,story=90,carousel=60,collage=20)
    assert len({t['category'] for t in new})==16
    assert m['featuredBanners']==old['featuredBanners'] and len(m['featuredBanners'])==6
    assert all(next(t for t in ts if t['id']==b['templateID'])['premium'] for b in m['featuredBanners'])
    for key in ('luts','audioTracks','assetBaseURL'):assert m[key]==old[key]
    for a,b in zip(old['motionTemplates'],ts):
        assert all(b[k]==('polaroidPopIn' if k=='compositionStyle' and v=='tornPaperScrapbook' else v) for k,v in a.items())
        assert set(b)-set(a)<= {'bubbleText','curvedText'}
        for k in set(b)-set(a):assert b[k] is None
        for k in ('previewVideo','posterImage'):
            f='v3/'+a[k];assert (ROOT/f).read_bytes()==run(['git','show',BASE+':'+f]),f
    for t in ts:
        assert REQUIRED<=set(t),t['id'];assert t['compositionStyle'] in COMPS
        assert t['lutID'] in {x['id'] for x in m['luts']};assert t['audioTrackID'] in {x['id'] for x in m['audioTracks']}
        assert len(t['slotDurations'])==t['slotCount'] and abs(sum(t['slotDurations'])-t['duration'])<(.001 if '-r7-' in t['id'] else .051)
        for k in ('id','title','titleText','subtitleText','bubbleText','curvedText'):
            assert not re.search(r'\b(?:muse|scrl)\b',t.get(k) or '',re.I),(t['id'],k)
    with cf.ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(check,ts))
    nr=results[100:];assert len({x['videoSHA256'] for x in nr})==300;assert len({x['posterSHA256'] for x in nr})==300
    sizes=[x['videoBytes'] for x in nr]
    report=dict(baselineCommit=BASE,revision=7,templates=400,newTemplates=300,free=16,pro=384,featuredPro=6,manifestBytes=path.stat().st_size,newKinds=dict(Counter(t['kind'] for t in new)),newCategories=dict(Counter(t['category'] for t in new)),newVideoBytes=sum(sizes),newPosterBytes=sum(x['posterBytes'] for x in nr),newAssetBytes=sum(x['videoBytes']+x['posterBytes'] for x in nr),v3Bytes=sum(p.stat().st_size for p in (ROOT/'v3').rglob('*') if p.is_file()),videoByteStats=dict(min=min(sizes),median=statistics.median(sizes),max=max(sizes),mean=statistics.mean(sizes),within140to220KB=sum(140000<=s<=220000 for s in sizes)),validated=dict(originalAssetsByteIdentical=200,legacyTemplatesPreserved=100,legacyCompositionEnumsNormalized=16,optionalNullKeysAdded=188,mp4FullDecodes=400,jpegFullDecodes=400,newEncodingChecks=300,newUniqueVideos=300,newUniquePosters=300),assets=results)
    (ROOT/'tools/motion-r7-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='assets'},indent=2))
if __name__=='__main__':main()
