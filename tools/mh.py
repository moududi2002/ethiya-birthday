"""MakeHuman (CC0) base mesh loader: numpy only."""
import numpy as np, gzip, json, os, functools
D='/home/claude/src/mpfb/mpfb2-master/src/mpfb/data/'
def load_obj():
    v=[];vt=[];f=[];ft=[];g=[];cur=None
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '): v.append(list(map(float,l.split()[1:4])))
        elif l.startswith('vt '): vt.append(list(map(float,l.split()[1:3])))
        elif l.startswith('g '): cur=l.split()[1]
        elif l.startswith('f '):
            a=[x.split('/') for x in l.split()[1:]]
            i=[int(x[0])-1 for x in a]; t=[int(x[1])-1 for x in a]
            if len(i)==3: i.append(i[2]); t.append(t[2])
            f.append(i);ft.append(t);g.append(cur)
    return np.array(v),np.array(vt),np.array(f),np.array(ft),np.array(g)
V0,VT,F,FT,G=load_obj()
VG=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
def vg(name):
    return np.concatenate([np.arange(a,b+1) for a,b in VG[name]])
@functools.lru_cache(None)
def target(path):
    d=np.zeros_like(V0)
    p=D+'targets/'+path+'.target.gz'
    for l in gzip.open(p,'rt'):
        if l[0]=='#': continue
        s=l.split()
        if len(s)==4: d[int(s[0])]=[float(s[1]),float(s[2]),float(s[3])]
    return d
def macro(gender,age,muscle,weight,height,race,proportion=.5):
    """gender 0 female..1 male; age 0.5 young .. 1 old; others 0..1; race dict"""
    o=np.zeros_like(V0)
    gs=[('female',1-gender),('male',gender)]
    if age<.5: a=(age-.1875)/.3125; ag=[('child',1-a),('young',a)]
    else: a=(age-.5)/.5; ag=[('young',1-a),('old',a)]
    def tri(x,n): return [('min'+n,max(0,1-2*x)),('average'+n,1-abs(2*x-1)),('max'+n,max(0,2*x-1))]
    for g,wg in gs:
        for y,wy in ag:
            w=wg*wy
            if w<=0: continue
            for r,wr in race.items():
                if wr>0:o+=w*wr*target(f'macrodetails/{r}-{g}-{y}')
            for m,wm in tri(muscle,'muscle'):
                for k,wk in tri(weight,'weight'):
                    ww=w*wm*wk
                    if ww<=0: continue
                    o+=ww*target(f'macrodetails/universal-{g}-{y}-{m}-{k}')
                    if height!=.5:
                        o+=ww*abs(2*height-1)*target(f'macrodetails/height/{g}-{y}-{m}-{k}-'+('max' if height>.5 else 'min')+'height')
                    if proportion!=.5:
                        o+=ww*abs(2*proportion-1)*target(f'macrodetails/proportions/{g}-{y}-{m}-{k}-'+('ideal' if proportion>.5 else 'uncommon')+'proportions')
    return o
def detail(d):
    o=np.zeros_like(V0)
    for k,w in d.items():
        if '/lr-' in k:
            o+=w*target(k.replace('/lr-','/l-'))+w*target(k.replace('/lr-','/r-'))
        else: o+=w*target(k)
    return o
RIG=json.load(open(D+'rigs/standard/rig.game_engine.json'))
WEI=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
BONES=[];  # parents first
def _add(n):
    if n in BONES: return
    p=RIG[n]['parent']
    if p: _add(p)
    BONES.append(n)
for n in RIG:_add(n)
PAR=[BONES.index(RIG[n]['parent']) if RIG[n]['parent'] else -1 for n in BONES]
def joints(v):
    J=[]
    for n in BONES:
        h=RIG[n]['head']
        J.append(v[vg(h['cube_name'])].mean(0) if h['strategy']=='CUBE' else (v[h['vertex_index']] if h['strategy']=='VERTEX' else v[h['vertex_indices']].mean(0)))
    return np.array(J)
def weights():
    W=np.zeros((len(V0),len(BONES)))
    for i,n in enumerate(BONES):
        for a,w in WEI.get(n,[]): W[a,i]=w
    s=W.sum(1,keepdims=True); W=np.where(s>0,W/np.maximum(s,1e-9),W)
    return W
