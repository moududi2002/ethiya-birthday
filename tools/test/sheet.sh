#!/bin/bash
# sheet.sh scene [cols] : contact sheet of a scene -> /tmp/sheet_N.jpg
cd /home/claude/tools/viewer; rm -f /tmp/sh$1_*.jpg; SC=$1 OUT=/tmp/sh$1 node play.mjs sheet.js ${W:-800} ${H:-450} ${TOUCH} 2>&1 | grep -v agent; python3 - $1 ${2:-4} <<'P'
import sys,glob
from PIL import Image
n,c=sys.argv[1],int(sys.argv[2]); f=sorted(glob.glob(f'/tmp/sh{n}_*.jpg'),key=lambda x:int(x.split('_')[-1][:-4])); 
if f:
  a=Image.open(f[0]); k=1900/c/a.width; w,h=int(a.width*k),int(a.height*k); S=Image.new('RGB',(w*c,h*((len(f)+c-1)//c)))
  for i,x in enumerate(f): S.paste(Image.open(x).resize((w,h),1),((i%c)*w,(i//c)*h))
  S.save(f'/tmp/sheet_{n}.jpg',quality=88)
P
