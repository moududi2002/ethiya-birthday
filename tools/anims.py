import bpy, numpy as np, json, struct, glob, os, sys
sys.path.insert(0,'/home/claude/tools')
from mathutils import Matrix
from chars import *
from scipy.spatial.transform import Rotation as Rt
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float) # blender -> game axes
b=build_body('labiba'); J=b.J
S={'pelvis':'Pelvis','spine_01':'Spine','spine_02':'Spine1','spine_03':'Spine2','neck_01':'Neck','head':'Head'}
for s,L in (('l','L'),('r','R')):
    S.update({'clavicle_'+s:L+' Clavicle','upperarm_'+s:L+' UpperArm','lowerarm_'+s:L+' Forearm','hand_'+s:L+' Hand','thigh_'+s:L+' Thigh','calf_'+s:L+' Calf','foot_'+s:L+' Foot','ball_'+s:L+' Toe0'})
    for i,f in enumerate(['thumb','index','middle','ring','pinky']):
        for k in range(3): S[f'{f}_0{k+1}_{s}']=f'{L} Finger{i}'+('' if k==0 else str(k))
S={k:'Bip01 '+v for k,v in S.items()}
ORD=[n for n in BONES if n in S]
CH={'pelvis':'spine_01','spine_01':'spine_02','spine_02':'spine_03','spine_03':'neck_01','neck_01':'head'}
for s in 'lr':
    CH.update({'clavicle_'+s:'upperarm_'+s,'upperarm_'+s:'lowerarm_'+s,'lowerarm_'+s:'hand_'+s,'hand_'+s:'middle_01_'+s,'thigh_'+s:'calf_'+s,'calf_'+s:'foot_'+s,'foot_'+s:'ball_'+s})
    for f in ['thumb','index','middle','ring','pinky']: CH[f'{f}_01_{s}']=f'{f}_02_{s}';CH[f'{f}_02_{s}']=f'{f}_03_{s}'
def frame(d,h):
    d=d/np.linalg.norm(d); h=h-d*(h@d); h/=np.linalg.norm(h); return np.stack([d,h,np.cross(d,h)],1)
def frames(P):
    """semantic world frame per bone from a dict of joint positions"""
    F_={}
    for n in ORD:
        s=n[-1]; c=CH.get(n)
        if n.split('_')[0] in('thumb','index','middle','ring','pinky') or n.startswith('hand'):
            ac=P['index_01_'+s]-P['pinky_01_'+s]
            if c is None: p=n.replace('03','02'); d=P[n]-P[p]
            else: d=P[c]-P[n]
            if n.startswith('thumb'): F_[n]=frame(d,np.cross(P['middle_01_'+s]-P['hand_'+s],ac)); 
            else: F_[n]=frame(d,ac)
        elif n in('pelvis','spine_01','spine_02','spine_03','neck_01'): F_[n]=frame(P[c]-P[n],P['thigh_l']-P['thigh_r'] if n=='pelvis' else (P['upperarm_l']-P['upperarm_r']))
    return F_
tp={n:J[BONES.index(n)] for n in BONES}
legT=np.linalg.norm(tp['thigh_l']-tp['calf_l'])+np.linalg.norm(tp['calf_l']-tp['foot_l'])
def minrot(a,b_):
    a=a/np.linalg.norm(a);b_=b_/np.linalg.norm(b_); v=np.cross(a,b_); c=a@b_; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
out={};blob=bytearray()
LOOP=('idle','walk','run','talk','laugh','clap','cheer','listen','sit_chair')
REF={}
fl=sorted(glob.glob('/home/claude/src/rb/Assets/Animations/**/*.fbx',recursive=True),key=lambda x:(0 if 'idle_breathe_01' in x and 'sit' not in x else 1,x))
for f in fl:
    nm=os.path.basename(f)[:-8]; bpy.ops.wm.read_factory_settings(use_empty=True)
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()): bpy.ops.import_scene.fbx(filepath=f)
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; hlp=bpy.data.objects.get('MotionExtractionHelper'); sc=bpy.context.scene
    act=[x for x in bpy.data.actions if x.name.startswith('Bip01|')][0]; f0,f1=map(int,act.frame_range); loco=('walk' in nm or 'run' in nm); step=1 if loco else 2
    mw=np.array(a.matrix_world); 
    rest={n:C@(mw[:3,:3]@np.array(a.data.bones[S[n]].matrix_local)[:3,:3]) for n in ORD}; rest={n:m/np.cbrt(np.linalg.det(m)) for n,m in rest.items()}
    rp={n:C@(mw@np.r_[np.array(a.data.bones[S[n]].head_local),1])[:3] for n in ORD}
    if nm[0] not in REF: REF[nm[0]]=(rest,rp)
    rest,rp=REF[nm[0]]
    if not out:
        print('rest arm dir',(rp['lowerarm_l']-rp['upperarm_l']),'toe',rp['ball_l']-rp['foot_l'], 'pelvis',rp['pelvis'])
    FS=frames(rp); FT_=frames(tp); A={}
    for n in ORD:
        if n in FS: A[n]=FS[n]@FT_[n].T
        elif n in CH: A[n]=minrot(tp[CH[n]]-tp[n],rp[CH[n]]-rp[n])
        elif n=='head': A[n]=A['neck_01']*0+np.eye(3)
        else: A[n]=np.eye(3)
    # forearm twist follows hand rest
    A['pelvis']=frame(np.array([0,1.,0]),rp['thigh_l']-rp['thigh_r'])@frame(np.array([0,1.,0]),tp['thigh_l']-tp['thigh_r']).T
    for n in('spine_01','spine_02','spine_03'): A[n]=A['pelvis']
    A['neck_01']=A['pelvis'];A['head']=A['pelvis']
    legS=np.linalg.norm(rp['thigh_l']-rp['calf_l'])+np.linalg.norm(rp['calf_l']-rp['foot_l']); k=legT/legS
    fr=list(range(f0,f1+1,step)); 
    mx=int((10 if 'idle' in nm or 'talk' in nm or 'breathe' in nm else 8)*30/step)
    if not loco and len(fr)>mx: fr=fr[:mx]
    Q=np.zeros((len(fr),len(ORD),4)); T=np.zeros((len(fr),3)); H=[]
    for i,t in enumerate(fr):
        sc.frame_set(t); W={}
        for n in ORD:
            m=C@(mw[:3,:3]@np.array(a.pose.bones[S[n]].matrix)[:3,:3]); m/=np.cbrt(np.linalg.det(m)); W[n]=m@rest[n].T@A[n]
        for j,n in enumerate(ORD):
            p=RIG[n]['parent']; L=W[n] if p not in W else W[p].T@W[n]; Q[i,j]=Rt.from_matrix(L).as_quat()
        pp=C@(np.array(a.matrix_world)@np.r_[np.array(a.pose.bones[S['pelvis']].head),1])[:3]; T[i]=(pp-np.array([0,rp['pelvis'][1],0]))*k; H.append(C@np.array(hlp.matrix_world.translation) if hlp else np.zeros(3))
    # target pelvis joint vs source: use hip height relation
    H=np.array(H)*k
    if loco: T[:,[0,2]]-=np.linspace(0,1,len(fr))[:,None]*(T[-1]-T[0])[[0,2]]; T[:,[0,2]]-=T[:,[0,2]].mean(0)
    for i in range(1,len(fr)): sgn=np.sign((Q[i]*Q[i-1]).sum(1)); sgn[sgn==0]=1; Q[i]*=sgn[:,None]
    T[:,[0,2]]-=T[0,[0,2]] if not loco else 0
    fps=30/step; loop=any(x in nm for x in LOOP) and 'sit_down' not in nm
    if loop and not loco and len(fr)>12:
        m=max(4,int(fps*.5)); n=len(fr)
        for i in range(m):
            w=(i+1)/(m+1); w=w*w*(3-2*w); q=Q[n-m+i]*(1-w); s=np.sign((Q[n-m+i]*Q[i*0]).sum(1))[:,None]; q=q+Q[0]*s*w; Q[n-m+i]=q/np.linalg.norm(q,axis=1,keepdims=True); T[n-m+i]=T[n-m+i]*(1-w)+T[0]*w
    sp=float(np.linalg.norm((H[-1]-H[0])[[0,2]])/((len(fr)-1)/fps)) if len(fr)>1 else 0
    out[nm]={'n':len(fr),'fps':fps,'loop':loop,'speed':round(sp,3),'off':len(blob)}
    blob+=np.clip(np.round(Q*32767),-32767,32767).astype('<i2').tobytes()+np.round(T*10000).clip(-32767,32767).astype('<i2').tobytes()
    len(fr)<0 or 'sit' in nm and print(nm,len(fr),out[nm]['speed'],T[0].round(3),T[-1].round(3),flush=True)
h=json.dumps({'bones':ORD,'refLeg':legT,'clips':out}).encode(); h+=b' '*(-len(h)%4)
open('/home/claude/out/anims.bin','wb').write(struct.pack('<I',len(h))+h+blob); print(len(blob)//1024,'KB')
