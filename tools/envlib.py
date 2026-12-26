"""Tiny modelling library on numpy -> Blender: builds one mesh per material, bakes a lightmap, exports GLB + collider json. Game axes: x right, y up, z front."""
import bpy, numpy as np, json, os, sys, cv2, time
sys.path.insert(0,'/home/claude/tools')
from chars import noise, sm
ENV='/home/claude/env/'; TEX=ENV+'tex/'; os.makedirs(TEX,exist_ok=True)
SG=json.load(open(ENV+'signs.json'))
def rot(ax,ay=0,az=0):
    c,s=np.cos,np.sin; X=np.array([[1,0,0],[0,c(ax),-s(ax)],[0,s(ax),c(ax)]]);Y=np.array([[c(ay),0,s(ay)],[0,1,0],[-s(ay),0,c(ay)]]);Z=np.array([[c(az),-s(az),0],[s(az),c(az),0],[0,0,1]]); return Y@X@Z
class Env:
    def __init__(s,name): s.name=name; s.m={}; s.mats={}; s.col=[]; s.lights=[]; s.meta={}; s.M=[(np.eye(3),np.zeros(3))]; s.R=np.random.default_rng(5)
    def mat(s,n,color=(1,1,1),tex=None,emis=0,alpha=False,tile=1.0,refl=0,two=False,nolm=False,vary=0): s.mats[n]=dict(color=color,tex=tex,emis=emis,alpha=alpha,tile=tile,refl=refl,two=two,nolm=nolm or emis>0,vary=vary); return n
    def push(s,p=(0,0,0),ry=0,rx=0,rz=0,k=1): R,t=s.M[-1]; s.M.append((R@rot(rx,ry,rz)*k,t+R@np.array(p,float)))
    def pop(s): s.M.pop()
    def raw(s,mat,V,Q,UV,smooth=False):
        """V (n,3), Q list of quads/tris index, UV per-corner (len(Q),4,2)"""
        R,t=s.M[-1]; V=np.asarray(V,float)@R.T+t; d=s.m.setdefault(mat,dict(v=[],f=[],uv=[],n=0,sm=[])); d['v'].append(V)
        for q,u in zip(Q,UV): d['f'].append([i+d['n'] for i in q]); d['uv'].append(u); d['sm'].append(smooth)
        d['n']+=len(V)
    def quad(s,mat,a,b,c,d,uv=None,sub=1):
        P=np.array([a,b,c,d],float); t=s.mats[mat]['tile']; w=np.linalg.norm(P[1]-P[0]); h=np.linalg.norm(P[3]-P[0])
        U=np.array([[0,0],[w/t,0],[w/t,h/t],[0,h/t]]) if uv is None else (np.array([[uv[0],1-uv[3]],[uv[2],1-uv[3]],[uv[2],1-uv[1]],[uv[0],1-uv[1]]]) if len(uv)==4 and np.isscalar(uv[0]) else np.array(uv))
        s.raw(mat,P,[[0,1,2,3]],[U])
    def sign(s,id,c,w,h,ry=0,rx=0,mat='sign',two=False):
        s.push(c,ry,rx); s.quad(mat,(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0),uv=SG[id]); s.pop()
    def box(s,mat,c,sz,ry=0,solid=False,skip='',bev=0,rx=0,rz=0):
        """centre-bottom positioned box. skip: subset of 'udlrfb' faces"""
        x,y,z=np.array(sz)/2; t=s.mats[mat]['tile']; s.push(c,ry,rx,rz)
        if bev:
            b=min(bev,x*.9,y*.9,z*.9); V=[];Q=[];U=[]
            me=bpy.data.meshes.new('b'); import bmesh; bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
            for v in bm.verts: v.co=(v.co.x*2*x,v.co.y*2*y,v.co.z*2*z)
            bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b,segments=2,affect='EDGES',profile=.5); bm.verts.index_update(); V=np.array([v.co[:] for v in bm.verts])+[0,y,0]
            for f in bm.faces:
                n=np.abs(np.array(f.normal)); k=int(n.argmax()); ax=[(2,1),(0,2),(0,1)][k]; q=[v.index for v in f.verts]; Q.append(q); U.append(V[q][:,ax]/t)
            bm.free(); s.raw(mat,V,Q,U,True)
        else:
            y2=2*y; F=dict(f=[(-x,0,z),(x,0,z),(x,y2,z),(-x,y2,z)],b=[(x,0,-z),(-x,0,-z),(-x,y2,-z),(x,y2,-z)],r=[(x,0,z),(x,0,-z),(x,y2,-z),(x,y2,z)],l=[(-x,0,-z),(-x,0,z),(-x,y2,z),(-x,y2,-z)],u=[(-x,y2,z),(x,y2,z),(x,y2,-z),(-x,y2,-z)],d=[(-x,0,-z),(x,0,-z),(x,0,z),(-x,0,z)])
            for k,p in F.items():
                if k not in skip: s.quad(mat,*p)
        if solid: s.solid((0,0,0),2*x,2*z)
        s.pop()
    def solid(s,c,w,d,ry=0):
        R,t=s.M[-1]; k=np.linalg.norm(R[:,0]); p=R@np.array(c,float)+t; a=np.arctan2(R[0,2],R[2,2])+ry; s.col.append([round(float(v),3) for v in (p[0],p[2],w*k/2,d*k/2,a)])
    def lathe(s,mat,c,prof,n=20,ry=0,uvs=(1,1),cap=False,rx=0,rz=0):
        prof=np.array(prof,float); m=len(prof); an=np.arange(n+1)/n*2*np.pi; V=np.stack([np.outer(np.sin(an),prof[:,0]),np.tile(prof[:,1],(n+1,1)),np.outer(np.cos(an),prof[:,0])],-1).reshape(-1,3); Q=[];U=[]
        L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]; L/=max(L[-1],1e-6)
        for i in range(n):
            for j in range(m-1):
                a=i*m+j; q=[a,a+m,a+m+1,a+1]; Q.append(q); U.append(np.array([[i/n*uvs[0],L[j]*uvs[1]],[(i+1)/n*uvs[0],L[j]*uvs[1]],[(i+1)/n*uvs[0],L[j+1]*uvs[1]],[i/n*uvs[0],L[j+1]*uvs[1]]]))
        s.push(c,ry,rx,rz); s.raw(mat,V,Q,U,True); s.pop()
    def cyl(s,mat,c,r,h,n=14,r2=None,rx=0,rz=0,ry=0): r2=r if r2 is None else r2; s.lathe(mat,c,[(1e-4,0),(r,0),(r,.001),(r2,h-.001),(r2,h),(1e-4,h)],n,rx=rx,rz=rz,ry=ry)
    def ball(s,mat,c,r,n=12,sy=1): a=np.linspace(-np.pi/2,np.pi/2,n//2+2); s.lathe(mat,c,np.c_[np.maximum(np.cos(a)*r,1e-4),np.sin(a)*r*sy],n)
    def tube(s,mat,P,r,n=6):
        P=np.array(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; up=np.array([0,1.,0]) if np.abs(T[:,1]).max()<.95 else np.array([.3,.1,1.]); A=np.cross(T,up); A/=np.linalg.norm(A,axis=1,keepdims=True)+1e-9; B=np.cross(T,A); an=np.arange(n)/n*2*np.pi
        V=(P[:,None]+r*(A[:,None]*np.cos(an)[None,:,None]+B[:,None]*np.sin(an)[None,:,None])).reshape(-1,3); Q=[];U=[]
        for i in range(len(P)-1):
            for j in range(n): Q.append([i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n]); U.append(np.array([[i,j/n],[i+1,j/n],[i+1,(j+1)/n],[i,(j+1)/n]])*.3)
        s.raw(mat,V,Q,U,True)
    def cloth(s,mat,p0,w,h,folds=6,amp=.04,ry=0,gather=1.0,uv=None):
        """hanging curtain, top-left at p0"""
        n=folds*4; an=np.linspace(0,1,n+1); X=an*w; Z=amp*np.sin(an*folds*2*np.pi); V=[];Q=[];U=[]; t=s.mats[mat]['tile']
        for j in range(4):
            k=j/3; V+= [(x*(1-.0*k),-h*k,z*(.7+.5*k)) for x,z in zip(X,Z)]
        for j in range(3):
            for i in range(n): a=j*(n+1)+i; Q.append([a+n+1,a+n+2,a+1,a]); U.append(np.array([[X[i]*1.5/t,-h*(j+1)/3/t],[X[i+1]*1.5/t,-h*(j+1)/3/t],[X[i+1]*1.5/t,-h*j/3/t],[X[i]*1.5/t,-h*j/3/t]]))
        s.push(p0,ry); s.raw(mat,V,Q,U,True); s.pop()
    def light(s,p,e,r=.08,col=(1,.75,.45),kind='POINT',size=(.5,.5),rot_=None):
        R,t=s.M[-1]; s.lights.append(dict(p=R@np.array(p,float)+t,e=e,r=r,col=col,kind=kind,size=size,rot=rot_))
    def fairy(s,pts,n,sag=.15,mats=('bulbW',),r=.018,wire='wire',seed=0):
        for a,b in zip(pts[:-1],pts[1:]):
            a,b=np.array(a,float),np.array(b,float); u=np.linspace(0,1,n); P=a+(b-a)*u[:,None]; P[:,1]-=sag*4*u*(1-u)
            if wire: s.tube(wire,P[::max(1,n//10)] if n>12 else P,.004,3)
            for i,p in enumerate(P): s.ballq(mats[(i+seed)%len(mats)],p-[0,.02,0],r)
    def ballq(s,mat,c,r):
        V=np.array([(0,r,0),(r,0,0),(0,0,r),(-r,0,0),(0,0,-r),(0,-r,0)])+c; Q=[[0,2,1],[0,3,2],[0,4,3],[0,1,4],[5,1,2],[5,2,3],[5,3,4],[5,4,1]]; s.raw(mat,V,Q,[np.zeros((3,2))]*8,True)
    def tree(s,c,h=5,crown=2.0,mat='leaf',trunk='bark',n=90,flower=None,seed=0,solid=True):
        R=np.random.default_rng(seed); s.push(c); b=np.array([(0,0,0),(R.normal(0,.08),h*.25,R.normal(0,.08)),(R.normal(0,.15),h*.45,R.normal(0,.15)),(R.normal(0,.2),h*.68,R.normal(0,.2))]); 
        for i,(p,q) in enumerate(zip(b[:-1],b[1:])):
            k=len(b); s.tube(trunk,[p,(p+q)/2,q],.13*h/5*(1-.25*i),8)
        for i in range(6): a=i/6*6.28+R.random(); e=b[2]+np.array([np.cos(a)*crown*.6,h*.28+R.random()*.4,np.sin(a)*crown*.6]); s.tube(trunk,[b[2],(b[2]+e)/2+[0,.1,0],e],.04*h/5,5)
        for i in range(n):
            a=R.random()*6.28; u=R.random()**.4; el=R.random()*2-1; ce=np.array([np.cos(a)*crown*u*np.sqrt(1-el*el*.8),h*.82+el*crown*.55,np.sin(a)*crown*u*np.sqrt(1-el*el*.8)]); w=.55+.45*R.random(); s.push(ce,R.random()*6.28,R.normal(-.5,.5)); m=mat if not(flower and R.random()<.4) else flower; s.quad(m,(-w,-w*.7,0),(w,-w*.7,0),(w,w*.7,0),(-w,w*.7,0),uv=(0,0,1,1)); s.pop()
        if solid: s.solid((0,0,0),.4,.4)
        s.pop()
    def palm(s,c,h=6,seed=0):
        R=np.random.default_rng(seed); s.push(c,R.random()*6); P=[(.0,0,0),(.1,h*.3,0),(.32,h*.65,0),(.7,h,0)]; from scipy.interpolate import CubicSpline; sp=CubicSpline(np.linspace(0,1,4),np.array(P)); s.tube('bark',sp(np.linspace(0,1,9)),.12,8); T=np.array(P[-1])
        for i in range(13):
            a=i/13*6.28+R.random()*.3; L=2.0+R.random()*.5; dr=.5+R.random()*.7; Q=[T+np.array([np.cos(a)*L*u,.55*u-dr*2.0*u*u,np.sin(a)*L*u]) for u in np.linspace(0,1,6)]; sd=np.array([-np.sin(a),0,np.cos(a)])
            for j in range(5):
                w0,w1=.34*np.sin(np.pi*min(1,.15+j/5)),.34*np.sin(np.pi*min(1,.15+(j+1)/5)); s.quad('palm',Q[j]-sd*w0-[0,.1*w0,0],Q[j]+sd*w0-[0,.1*w0,0],Q[j+1]+sd*w1,Q[j+1]-sd*w1,uv=[[0,j/5],[1,j/5],[1,(j+1)/5],[0,(j+1)/5]])
        s.solid((0,0,0),.35,.35); s.pop()
    # ------------------------------------------------ bake + export
    def finish(s,res=2048,samples=96,world=(.02,.03,.06),scale=3.0,nolm_scale=1,maxb=8):
        t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; C=lambda p:(p[0],-p[2],p[1])
        obs=[]; imgs={}
        for n,d in s.m.items():
            mt=s.mats[n]; V=np.concatenate(d['v']); V=np.c_[V[:,0],-V[:,2],V[:,1]]; me=bpy.data.meshes.new(n); me.from_pydata(V.tolist(),[],d['f']); ul=me.uv_layers.new(name='uv0'); ul.data.foreach_set('uv',np.concatenate([np.asarray(u).reshape(-1,2) for u in d['uv']]).ravel()); me.polygons.foreach_set('use_smooth',d['sm'])
            m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value=(*mt['color'],1); bs.inputs['Roughness'].default_value=.8
            if mt['tex']:
                if mt['tex'] not in imgs: imgs[mt['tex']]=bpy.data.images.load(mt['tex'])
                ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=imgs[mt['tex']]; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*mt['color'],1); nt.links.new(ti.outputs['Color'],mx.inputs[6]); nt.links.new(mx.outputs[2],bs.inputs['Base Color'])
                if mt['alpha']: nt.links.new(ti.outputs['Alpha'],bs.inputs['Alpha'])
            if mt['emis']: bs.inputs['Emission Color'].default_value=(*mt['color'],1); bs.inputs['Emission Strength'].default_value=0 if n.startswith(('bulb','tubeL','lampG')) else mt['emis']*.6; 
            if mt['emis'] and mt['tex']: nt.links.new(mx.outputs[2],bs.inputs['Emission Color'])
            me.materials.append(m); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); obs.append((o,mt))
        for l in s.lights:
            L=bpy.data.lights.new('l',l['kind']); L.energy=l['e']; L.color=l['col']
            if l['kind']=='AREA': L.shape='RECTANGLE'; L.size,L.size_y=l['size']
            elif l['kind']=='SUN': L.angle=.02
            else: L.shadow_soft_size=l['r']
            o=bpy.data.objects.new('l',L); o.location=C(l['p']); sc.collection.objects.link(o)
            if l['rot'] is not None: o.rotation_euler=l['rot']
        w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(*world,1)
        lm=[o for o,m in obs if not m['nolm']]
        bpy.ops.object.select_all(action='DESELECT')
        for o in lm: o.data.uv_layers.new(name='uv1'); o.data.uv_layers.active=o.data.uv_layers['uv1']; o.select_set(True)
        bpy.context.view_layer.objects.active=lm[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.2,island_margin=0.0015,area_weight=0,correct_aspect=False,scale_to_bounds=False); 
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); 
        try: bpy.ops.uv.pack_islands(margin=0.0012,rotate=False)
        except Exception as e: print(e)
        bpy.ops.object.mode_set(mode='OBJECT'); t1=time.time()
        im=bpy.data.images.new('LM',res,res,float_buffer=True); 
        for o in lm:
            nt=o.data.materials[0].node_tree; n=nt.nodes.new('ShaderNodeTexImage'); n.image=im; nt.nodes.active=n; n.select=True
        sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=samples; cy.max_bounces=maxb; cy.diffuse_bounces=4; cy.transparent_max_bounces=12; cy.use_denoising=False; cy.sample_clamp_indirect=4; cy.caustics_reflective=False; cy.caustics_refractive=False
        sc.render.bake.use_pass_color=False; sc.render.bake.use_pass_direct=True; sc.render.bake.use_pass_indirect=True; sc.render.bake.margin=6; sc.render.bake.use_clear=True
        bpy.ops.object.bake(type='DIFFUSE'); t2=time.time()
        A=np.empty(res*res*4,np.float32); im.pixels.foreach_get(A); A=A.reshape(res,res,4)[::-1,:,:3].copy()
        A=denoise(A); np.save(ENV+s.name+'_lm.npy',A.astype(np.float16)); hi=np.percentile(A.max(-1)[A.max(-1)>0],99.7); print(s.name,'p99.7',hi,'uv',round(t1-t0),'bake',round(t2-t1))
        k=min(scale,hi); E=np.clip(A/k,0,1); E=np.where(E<=.0031308,E*12.92,1.055*E**(1/2.4)-.055); from PIL import Image
        Image.fromarray((E*255+.5+ (np.random.default_rng(1).random(E.shape)-.5)*.8).clip(0,255).astype(np.uint8)).save(ENV+s.name+'_lm.webp',quality=90,method=6)
        # export via own writer
        from glb import write_glb
        ms=[];mats=[]; texl=sorted({m['tex'] for o,m in obs if m['tex']})
        for i,(o,m) in enumerate(obs):
            me=o.data; me.calc_loop_triangles(); L=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',L); vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); nr=np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector',nr); nr=nr.reshape(-1,3); u0=np.empty(len(me.loops)*2); me.uv_layers['uv0'].data.foreach_get('uv',u0); u0=u0.reshape(-1,2)
            u1=np.zeros_like(u0)
            if not m['nolm']: x=np.empty(len(me.loops)*2); me.uv_layers['uv1'].data.foreach_get('uv',x); u1=x.reshape(-1,2)
            K=np.c_[vi,np.round(nr*200),np.round(u0*4096),np.round(u1*16384)]; _,fi,inv=np.unique(K,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); p=co[vi[fi]]; nn=nr[fi]
            ms.append(dict(name=o.name,pos=np.c_[p[:,0],p[:,2],-p[:,1]],nrm=np.c_[nn[:,0],nn[:,2],-nn[:,1]],uv=np.c_[u0[fi][:,0],1-u0[fi][:,1]],uv1=np.c_[u1[fi][:,0],1-u1[fi][:,1]] if not m['nolm'] else None,idx=inv[L].reshape(-1,3),mat=i))
            x={'name':o.name,'pbrMetallicRoughness':{'baseColorFactor':[*m['color'],1],'metallicFactor':0,'roughnessFactor':1},'extras':{'emis':m['emis'],'refl':m['refl'],'lm':not m['nolm'],'tex':os.path.basename(m['tex']) if m['tex'] else None}}
            if m['two'] or m['alpha']: x['doubleSided']=True
            if m['alpha']: x['alphaMode']='MASK'; x['alphaCutoff']=.45
            mats.append(x)
        write_glb(ENV+s.name+'.glb',ms,materials=mats); tri=sum(len(m['idx']) for m in ms)
        json.dump({'colliders':s.col,'lmScale':float(k),**s.meta},open(ENV+s.name+'.json','w'),separators=(',',':')); print(s.name,'tris',tri,'mats',len(ms),'KB',os.path.getsize(ENV+s.name+'.glb')//1024,'total s',round(time.time()-t0),flush=True)
def denoise(A):
    m=(A.sum(-1)>0).astype(np.float32); L=np.log1p(np.maximum(A,0)*4).astype(np.float32); B=np.stack([cv2.bilateralFilter(L[...,i],7,.22,2.2) for i in range(3)],-1); B=np.stack([cv2.bilateralFilter(B[...,i],7,.12,2.2) for i in range(3)],-1); return np.expm1(B)/4*(m[...,None]>0)
# --------------------------------------------------- textures
from PIL import Image, ImageDraw
def save(n,a,alpha=None):
    p=TEX+n+('.png'); a=np.clip(a,0,255).astype(np.uint8)
    if alpha is not None: a=np.dstack([a,np.clip(alpha,0,255).astype(np.uint8)])
    Image.fromarray(a).save(p); return p
def tn(S,c,seed): # tileable noise
    r=np.random.default_rng(seed); g=r.random((c,c)).astype(np.float32); g=np.pad(g,2,mode='wrap'); k=S//c; return cv2.resize(g,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)[2*k:2*k+S,2*k:2*k+S]-.5
def textures():
    S=512; X,Y=np.meshgrid(np.arange(S)/S,np.arange(S)/S); T={}; c=lambda *a:np.array(a,np.float32); one=np.ones((S,S,1))
    n=tn(S,4,1)*.5+tn(S,16,2)*.3+tn(S,64,3)*.2; T['plaster']=save('plaster',c(255,255,255)*(.93+.10*n+.05*tn(S,128,4))[...,None])
    g=np.minimum(np.abs((X*2)%1-.5),np.abs((Y*2)%1-.5)); g=np.minimum(.5-np.abs((X*2)%1-.5),.5-np.abs((Y*2)%1-.5)); id=(np.floor(X*2)+np.floor(Y*2)); t=c(226,214,196)*(1+.05*n+.03*np.sin(id*7))[...,None]; vein=np.exp(-(np.abs(tn(S,4,8)+tn(S,8,9)*.6)/.02)**2)*.10; t=t*(1-vein)[...,None]; t=np.where((g<.008)[...,None],c(150,138,122),t); T['tile']=save('tile',t)
    p=Y*6; b=np.floor(p); q=X+b*.37; gr=np.sin((tn(S,8,11)*1.2+Y*6*9+tn(S,32,12)*.4)*6.28)*.5+tn(S,64,13); w=c(150,96,56)*(1+.10*gr+.12*np.sin(b*5.1))[...,None]; w=np.where(((p%1)<.02)[...,None],c(60,34,18),w); T['wood']=save('wood',w); 
    gr=np.sin((tn(S,4,14)*2.0+Y*10+tn(S,16,15)*.6)*6.28); T['woodd']=save('woodd',c(118,66,36)*(1+.14*gr+.16*tn(S,64,16))[...,None])
    by=np.floor(Y*8); bx=X*4+(by%2)*.5; e=np.minimum(np.minimum(bx%1,1-bx%1)*.25*4,np.minimum((Y*8)%1,1-(Y*8)%1)); bid=np.sin(np.floor(bx)*12.9+by*78.2)*.5; br=c(168,86,62)*(1+.18*bid+.2*n)[...,None]; br=np.where((e<.07)[...,None],c(176,160,144)*(1+.2*n)[...,None],br); T['brick']=save('brick',br)
    T['asphalt']=save('asphalt',c(92,90,92)*(1+.35*tn(S,128,21)+.35*tn(S,256,22)+.25*n)[...,None]); T['dirt']=save('dirt',c(126,104,76)*(1+.5*n+.25*tn(S,128,23))[...,None])
    T['grass']=save('grass',c(74,104,48)*(1+.7*tn(S,128,24)+.4*n)[...,None])
    pv=np.minimum(np.minimum((X*4+(np.floor(Y*8)%2)*.5)%1,1-(X*4+(np.floor(Y*8)%2)*.5)%1),np.minimum((Y*8)%1,1-(Y*8)%1)); T['paver']=save('paver',np.where((pv<.05)[...,None],c(84,78,72),c(158,134,116)*(1+.3*n+.12*np.sin(np.floor(X*4)*3.3+np.floor(Y*8)*9.1))[...,None]))
    rp=np.abs(((X*16)%1)-.5); T['tin']=save('tin',c(150,156,160)*(.75+.5*rp*2*.6+.12*n)[...,None])
    wv=.5+.25*np.sin(X*S*.8)+.25*np.sin(Y*S*.8); T['fabric']=save('fabric',c(255,255,255)*(.86+.10*wv+.06*n)[...,None])
    # floral curtain
    im=np.ones((S,S,3),np.float32)*c(244,232,214)*(.95+.05*wv)[...,None]; 
    for i in range(4):
        for j in range(4):
            cx=((i+.5*(j%2))/4+.12)%1; cy=(j+.5)/4; dx=(X-cx+.5)%1-.5; dy=(Y-cy+.5)%1-.5; r=np.hypot(dx,dy); a=np.arctan2(dy,dx); f=r<.055*(.7+.3*np.cos(5*a)); im[f]=c(196,84,96); im[r<.014]=c(240,196,90); lf=(np.hypot((dx-.05),(dy-.045)*2.2)<.032)|(np.hypot((dx+.055),(dy-.03)*2.2)<.028); im[lf]=c(84,124,84)
    T['floral']=save('floral',im)
    # leaves (alpha)
    R=np.random.default_rng(3)
    def leaves(nm,cols,nl=260,sz=26,shape=2.6):
        L=np.zeros((S,S,4),np.uint8); L[...,:3]=np.array(cols[0])
        for i in range(nl):
            a=R.random()*6.28; r=(R.random()**.6)*S*.42; x,y=S/2+np.cos(a)*r,S/2+np.sin(a)*r*.9; an=R.random()*360; k=np.array(cols[R.integers(len(cols))])*(.65+.5*R.random()); q=cv2.ellipse2Poly((int(x),int(y)),(int(sz*(.7+.5*R.random())),int(sz/shape)),int(an),0,360,30); cv2.fillPoly(L,[q],(*[int(v) for v in np.clip(k,0,255)],255)); 
            d=np.array([np.cos(np.radians(an)),np.sin(np.radians(an))])*sz*.6; cv2.line(L,(int(x-d[0]),int(y-d[1])),(int(x+d[0]),int(y+d[1])),(*[int(v*.75) for v in np.clip(k,0,255)],255),1)
        Image.fromarray(L).save(TEX+nm+'.png'); return TEX+nm+'.png'
    T['leaf']=leaves('leaf',[(58,92,40),(72,112,48),(44,78,38)]); T['krishna']=leaves('krishna',[(206,58,34),(226,84,40),(190,40,40)],300,18,1.7); T['marigold']=leaves('marigold',[(240,160,30),(246,184,50),(230,130,24)],420,16,1.1); T['rose']=leaves('rose',[(196,40,70),(226,90,120),(246,220,214),(96,130,70)],300,20,1.4)
    L=np.zeros((S,S//2,4),np.uint8); L[...,:3]=(66,104,48)
    for i in range(64):
        y=int(i/64*S); 
        for sd in (-1,1): cv2.line(L,(S//4,y),(int(S//4+sd*S*.235),min(S-1,y+60)),(int(56+30*R.random()),int(92+34*R.random()),44,255),5)
    cv2.line(L,(S//4,0),(S//4,S),(120,120,60,255),7); Image.fromarray(L).save(TEX+'palm.png'); T['palm']=TEX+'palm.png'
    # window: warm lit with curtain silhouettes
    W=np.zeros((256,256,3),np.float32); W[:]=c(255,196,112); yy=np.arange(256)/256; W*=(1.05-.4*yy)[:,None,None]; xx=np.arange(256)/256; cu=(np.abs(xx-.5)>.27); W[:,cu]*=(.72+.18*np.sin(xx[cu]*90))[None,:,None]; 
    for v in (0,125,250): W[:,v:v+7]=c(66,42,26); W[v:v+7]=c(66,42,26)
    for v in range(20,250,21): W[:,v:v+2]*=.45
    T['window']=save('window',W); T['bark']=save('bark',c(108,84,64)*(1+.35*np.sin((X*18+tn(S,8,31)*1.5)*6.28)*.5+.4*n)[...,None])
    ch=((np.floor(X*8)+np.floor(Y*8))%2); T['check']=save('check',np.where(ch[...,None]>0,c(250,246,238),c(178,34,44))*(.94+.06*wv)[...,None])
    # islamic lattice panel
    U_=(X*4)%1-.5;V_=(Y*4)%1-.5; r=np.maximum(np.abs(U_),np.abs(V_)); r2=np.maximum(np.abs(U_+V_),np.abs(U_-V_))/1.414; st=np.minimum(np.maximum(r,0),r2); ln=(np.abs(np.maximum(np.minimum(r,r2*1.0),0)-.30)<.022)|(np.abs(r2-.30)<.022)|(np.abs(r-.30)<.022); T['lattice']=save('lattice',np.where(ln[...,None],c(206,164,92),c(74,24,28)*(1+.2*n)[...,None]))
    T['sign']=ENV+'signs.png'
    st=np.floor(X*8)%2; T['stripeR']=save('stripeR',np.where(st[...,None]>0,c(206,52,48),c(250,240,220))*(.93+.07*wv)[...,None]); T['stripeB']=save('stripeB',np.where(st[...,None]>0,c(38,110,150),c(250,240,220))*(.93+.07*wv)[...,None]); T['stripeY']=save('stripeY',np.where(st[...,None]>0,c(236,160,34),c(170,40,90))*(.93+.07*wv)[...,None])
    json.dump(T,open(ENV+'tex.json','w')); return T
if __name__=='__main__': textures(); print('tex ok')
