"""copy baked environments + lights + textures into the web app"""
import json,os,sys,subprocess,shutil
from PIL import Image
sys.path.insert(0,'/home/claude/tools'); import envs
A='/home/claude/ethiya-birthday/public/assets/'; E='/home/claude/env/'
names=sys.argv[1:] or ['home','lane','kacchi','street','fair']
for n in names:
    e,_=getattr(envs,n)(); j=json.load(open(E+n+'.json')); j['colliders']=e.col; j.update(e.meta)
    L=[l for l in e.lights if l['kind']=='POINT']; j['lights']=[dict(p=[round(float(x),2) for x in l['p']],e=l['e'],c=[round(float(x),3) for x in l['col']]) for l in L]
    json.dump(j,open(A+'env/'+n+'.json','w'),separators=(',',':')); im=Image.open(E+n+'_lm.webp'); im.save(A+'env/'+n+'_lm.webp',quality=84,method=6)
T=set()
for n in names:
    for m in json.loads(subprocess.run(['python3','-c',f"import struct;f=open('{E}{n}.glb','rb');f.read(12);l,_=struct.unpack('<II',f.read(8));print(f.read(l).decode())"],capture_output=True,text=True).stdout)['materials']:
        if m['extras']['tex']: T.add(m['extras']['tex'])
for t in T:
    src=E+('' if t=='signs.png' else 'tex/')+t; im=Image.open(src); im.save(A+'tex/'+t.replace('.png','.webp'),quality=86,method=6)
print(len(T),'textures')
subprocess.run(['node','opt/opt.mjs',E,A+'env',*names])
