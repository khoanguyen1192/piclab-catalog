#!/usr/bin/env python3
"""Measure decoded temporal variation and loop seams for every new preview."""
import concurrent.futures as cf,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
def check(t):
 p=ROOT/'v3'/t['previewVideo']
 raw=subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(p),'-vf','scale=96:170','-threads','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,check=True).stdout
 a=np.frombuffer(raw,np.uint8).reshape(72,170,96,3).astype(np.float32)
 seam=float(np.abs(a[0]-a[-1]).mean());motion=float(np.abs(a[1:]-a[:-1]).mean());spread=float(np.std(a,axis=0).mean())
 assert seam<8,(t['id'],seam)
 assert motion>.05 and spread>.1,(t['id'],motion,spread)
 return dict(id=t['id'],loopSeamMeanAbsoluteError=seam,adjacentFrameMeanAbsoluteError=motion,temporalStandardDeviation=spread)
def main():
 ts=json.loads((ROOT/'v3/manifest.json').read_text())['motionTemplates'][100:]
 with cf.ThreadPoolExecutor(max_workers=8) as p:r=list(p.map(check,ts))
 (ROOT/'tools/motion-r7-temporal-validation.json').write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(dict(checked=len(r),maxSeamMAE=max(t['loopSeamMeanAbsoluteError'] for t in r),minMotionMAE=min(t['adjacentFrameMeanAbsoluteError'] for t in r),minTemporalStdDev=min(t['temporalStandardDeviation'] for t in r)),indent=2))
 sheet=Image.new('RGB',(6*120,14*220),'#f5f0e7')
 for i,t in enumerate(ts[:14]):
  raw=subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(ROOT/'v3'/t['previewVideo']),'-vf','scale=120:214','-threads','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,check=True).stdout
  a=np.frombuffer(raw,np.uint8).reshape(72,214,120,3)
  for j,f in enumerate([0,12,25,38,52,71]):sheet.paste(Image.fromarray(a[f]),(j*120,i*220))
 sheet.save('/tmp/piclab-r7-temporal-sheet.jpg',quality=90)
if __name__=='__main__':main()
