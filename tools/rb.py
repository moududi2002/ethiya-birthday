"""Rocketbox avatars (MIT) -> game characters: same bone names, rest pose and morph names as the older models."""
import bpy, sys, os, io, contextlib, numpy as np, cv2
sys.path.insert(0,'/home/claude/tools')
from PIL import Image
from chars import *
from build import top4, std
from glb import write_glb
SRC='/home/claude/src/rbx/'; C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
S={'pelvis':'Pelvis','spine_01':'Spine','spine_02':'Spine1','spine_03':'Spine2','neck_01':'Neck','head':'Head'}
for s,L in (('l','L'),('r','R')):
    S.update({'clavicle_'+s:L+' Clavicle','upperarm_'+s:L+' UpperArm','lowerarm_'+s:L+' Forearm','hand_'+s:L+' Hand','thigh_'+s:L+' Thigh','calf_'+s:L+' Calf','foot_'+s:L+' Foot','ball_'+s:L+' Toe0'})
    for i,f in enumerate(['thumb','index','middle','ring','pinky']):
        for k in range(3): S[f'{f}_0{k+1}_{s}']=f'{L} Finger{i}'+('' if k==0 else str(k))
S={k:'Bip01 '+v for k,v in S.items()}; INV={v:k for k,v in S.items()}; ORD=[n for n in BONES if n in S]
CH={'pelvis':'spine_01','spine_01':'spine_02','spine_02':'spine_03','spine_03':'neck_01','neck_01':'head'}
for s in 'lr':
    CH.update({'clavicle_'+s:'upperarm_'+s,'upperarm_'+s:'lowerarm_'+s,'lowerarm_'+s:'hand_'+s,'hand_'+s:'middle_01_'+s,'thigh_'+s:'calf_'+s,'calf_'+s:'foot_'+s,'foot_'+s:'ball_'+s})
    for f in ['thumb','index','middle','ring','pinky']: CH[f'{f}_01_{s}']=f'{f}_02_{s}';CH[f'{f}_02_{s}']=f'{f}_03_{s}'
def frame(d,h): d=d/np.linalg.norm(d); h=h-d*(h@d); h/=np.linalg.norm(h); return np.stack([d,h,np.cross(d,h)],1)
def frames(P):
    F_={}
    for n in ORD:
        s=n[-1]; c=CH.get(n)
        if n.split('_')[0] in('thumb','index','middle','ring','pinky') or n.startswith('hand'):
            ac=P['index_01_'+s]-P['pinky_01_'+s]
            if c is None: d=P[n]-P[n.replace('03','02')]
            else: d=P[c]-P[n]
            F_[n]=frame(d,np.cross(P['middle_01_'+s]-P['hand_'+s],ac)) if n.startswith('thumb') else frame(d,ac)
    return F_
def minrot(a,b_):
    a=a/np.linalg.norm(a);b_=b_/np.linalg.norm(b_); v=np.cross(a,b_); c=a@b_; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
_b=build_body('labiba'); tp={n:_b.J[BONES.index(n)] for n in BONES}
AK=lambda *a:[f'AK_{x}' for x in a]
MX={'blinkL':{'AK_09_EyeBlinkLeft':1},'blinkR':{'AK_10_EyeBlinkRight':1},
 'smile':{'AK_44_MouthSmileLeft':1.0,'AK_45_MouthSmileRight':1.0,'AK_07_CheekSquintLeft':.35,'AK_08_CheekSquintRight':.35,'AK_28_MouthDimpleLeft':.2,'AK_29_MouthDimpleRight':.2},
 'laugh':{'AK_44_MouthSmileLeft':.85,'AK_45_MouthSmileRight':.85,'AK_25_JawOpen':.28,'AK_48_MouthUpperUpLeft':.35,'AK_49_MouthUpperUpRight':.35,'AK_07_CheekSquintLeft':.6,'AK_08_CheekSquintRight':.6,'AK_19_EyeSquintLeft':.45,'AK_20_EyeSquintRight':.45},
 'aa':{'AK_25_JawOpen':.55,'AK_34_MouthLowerDownLeft':.15,'AK_35_MouthLowerDownRight':.15},'oo':{'AK_38_MouthPucker':.75,'AK_25_JawOpen':.12},
 'browUp':{'AK_03_BrowInnerUp':.8,'AK_04_BrowOuterUpLeft':.8,'AK_05_BrowOuterUpRight':.8,'AK_21_EyeWideLeft':.4,'AK_22_EyeWideRight':.4},'browSad':{'AK_03_BrowInnerUp':.9},'browDown':{'AK_01_BrowDownLeft':.8,'AK_02_BrowDownRight':.8},
 'sour':{'AK_38_MouthPucker':.55,'AK_50_NoseSneerLeft':.7,'AK_51_NoseSneerRight':.7,'AK_19_EyeSquintLeft':.8,'AK_20_EyeSquintRight':.8,'AK_01_BrowDownLeft':.6,'AK_02_BrowDownRight':.6},'sad':{'AK_30_MouthFrownLeft':.6,'AK_31_MouthFrownRight':.6,'AK_03_BrowInnerUp':.7}}
XB=['eye_l','eye_r']
def load(av):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with contextlib.redirect_stdout(io.StringIO()): bpy.ops.import_scene.fbx(filepath=f'{SRC}{av}/{av}_facial.fbx')
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; o=[x for x in bpy.data.objects if x.type=='MESH' and x.data.shape_keys][0]; me=o.data
    mw=np.array(a.matrix_world); rp={n:C@(mw@np.r_[np.array(a.data.bones[S[n]].head_local),1])[:3] for n in ORD}; eye={n:C@(mw@np.r_[np.array(a.data.bones[b].head_local),1])[:3] for n,b in (('eye_l','Bip01 LEye'),('eye_r','Bip01 REye'))}; lm={b.name[6:]:C@(mw@np.r_[np.array(b.head_local),1])[:3] for b in a.data.bones}
    om=np.array(o.matrix_world); G=C@om[:3,:3]; nv=len(me.vertices); co=np.zeros(nv*3); me.vertices.foreach_get('co',co); toG=lambda x:x.reshape(-1,3)@G.T+C@om[:3,3]; P=toG(co)
    kb=me.shape_keys.key_blocks; base=np.zeros(nv*3); kb[0].data.foreach_get('co',base); M={}
    for m,d in MX.items():
        t=np.zeros((nv,3))
        for k,w in d.items(): q=np.zeros(nv*3); kb[k].data.foreach_get('co',q); t+=w*((q-base).reshape(-1,3)@G.T)
        M[m]=t
    # weights
    gn=[g.name for g in o.vertex_groups]; mp=[]
    for g in gn:
        b=a.data.bones.get(g); 
        if g=='Bip01 LEye': mp.append(len(BONES)); continue
        if g=='Bip01 REye': mp.append(len(BONES)+1); continue
        while b and b.name not in INV: b=b.parent
        mp.append(BONES.index(INV[b.name]) if b else BONES.index('pelvis'))
    W=np.zeros((nv,len(BONES)+2))
    for v in me.vertices:
        for g in v.groups: W[v.index,mp[g.group]]+=g.weight
    W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    # repose to the shared rest pose
    FS,FT_=frames(rp),frames(tp); A={}
    for n in ORD:
        if n in FS: A[n]=FS[n]@FT_[n].T
        elif n in CH and n!='head': A[n]=minrot(tp[CH[n]]-tp[n],rp[CH[n]]-rp[n])
        else: A[n]=np.eye(3)
    A['pelvis']=frame(np.array([0,1.,0]),rp['thigh_l']-rp['thigh_r'])@frame(np.array([0,1.,0]),tp['thigh_l']-tp['thigh_r']).T
    for n in('spine_01','spine_02','spine_03','neck_01','head'): A[n]=A['pelvis']
    R=np.tile(np.eye(3),(len(BONES)+2,1,1)); J=np.zeros((len(BONES)+2,3)); src=np.zeros((len(BONES)+2,3)); done={}
    for i,n in enumerate(BONES):
        p=RIG[n]['parent']; pi=BONES.index(p) if p else None
        if n in rp:
            R[i]=A[n].T; src[i]=rp[n]; J[i]=rp[n] if n=='pelvis' else J[pi]+R[pi]@(rp[n]-src[pi])
        else: R[i]=R[pi] if p else np.eye(3); src[i]=src[pi] if p else 0; J[i]=J[pi] if p else 0
    h=BONES.index('head')
    for k,n in enumerate(XB): i=len(BONES)+k; R[i]=R[h]; src[i]=eye[n]; J[i]=J[h]+R[h]@(eye[n]-src[h])
    X=np.einsum('bij,vbj->vbi',R,P[:,None]-src[None])+J[None]; P2=(X*W[...,None]).sum(1); RV=np.einsum('vb,bij->vij',W,R)
    # triangles split by material
    me.calc_loop_triangles(); cn=np.zeros(len(me.loops)*3); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)@G.T; cn/=np.linalg.norm(cn,axis=1,keepdims=True); uv=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv)
    lt=np.array([t.loops for t in me.loop_triangles]); tm=np.array([t.material_index for t in me.loop_triangles]); out={}
    for i,m in enumerate(me.materials):
        L_=lt[tm==i].reshape(-1); key=np.c_[lv[L_],np.round(uv[L_]*8192),np.round(cn[L_]*50)]; u,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); q=L_[fi]; vi=lv[q]
        n_=np.einsum('vij,vj->vi',RV[vi],cn[q]); n_/=np.linalg.norm(n_,axis=1,keepdims=True)
        out[m.name.split('_')[-1]]=dict(P=P2[vi],N=n_,U=np.c_[uv[q][:,0],1-uv[q][:,1]],T=inv.reshape(-1,3),W=W[vi],M={k:np.einsum('vij,vj->vi',RV[vi],d[vi]) for k,d in M.items()},src=P[vi],vi=vi)
    al=lambda x:J[h]+R[h]@(x-src[h]); return out,J,{k:al(v) for k,v in lm.items()}
def tex(av,kind):
    import glob; f=glob.glob(f'{SRC}{av}/*_{kind}.png')[0]; return Image.open(f)
def sub(p,keep):
    """keep triangles by mask"""
    T=p['T'][keep]; u,inv=np.unique(T.reshape(-1),return_inverse=True); q={k:v[u] for k,v in p.items() if k in('P','N','U','W','src','vi')}; q['M']={k:v[u] for k,v in p['M'].items()}; q['T']=inv.reshape(-1,3); return q
def mesh(name,p,mat,morph=False):
    j,w=top4(p['W']); m=dict(name=name,pos=p['P'],nrm=p['N'],uv=p['U'],idx=p['T'],mat=mat,jnt=j,wgt=w)
    if morph: m['morphs']={k:(v,None) for k,v in p['M'].items()}
    return m
if __name__=='__main__':
    for av in sys.argv[1:]:
        o,J,lm=load(av); print(av,{k:(len(v['P']),len(v['T'])) for k,v in o.items()},'h',max(v['P'][:,1].max() for v in o.values()),'min',min(v['P'][:,1].min() for v in o.values()))
        mats=[];ims=[];ms=[]
        for k,p in o.items():
            t=tex(av,k+'_color'); ims.append(t.resize((1024,1024)) if k!='opacity' else t); mats.append(std({'body':'cloth','head':'face','opacity':'hair'}[k],len(ims)-1,rough=.6,**({'ds':True,'alpha':.4} if k=='opacity' else {}))); ms.append(mesh({'body':'cloth','head':'face','opacity':'hair'}[k],p,len(mats)-1,k!='body'))
        nB=BONES+XB; par=list(PAR)+[BONES.index('head')]*2; write_glb(f'/home/claude/out/rb_{av}.glb',ms,nB,par,J,materials=mats,images=ims)
