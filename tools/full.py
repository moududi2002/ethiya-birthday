import sys, bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from build import *; from garment import *
import chars
def hexc(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)
ST={
 'ethia':dict(outfit='gown',main='#c9687f',alt='#e9b9bd',gold='#f0d59a',trim='#a83e5c',hem=.045,flare=1.0,gather=(16,.016)),
 'ethia2':dict(outfit='kameez',main='#8fb4d6',alt='#ffffff',gold='#f4f1ea',trim='#5f8dbb',hem=.40,flare=.42,gather=(12,.010),legs='#f1ede6',orna='#f6f2ec'),
 'labiba':dict(outfit='gown',main='#0f5d5a',alt='#2f8a80',gold='#d9c79a',trim='#0a403f',hem=.04,flare=.78,gather=(14,.013),hijab='#cfa893'),
 'mia':dict(outfit='panjabi',main='#1d2b52',alt='#2f4378',gold='#c9a96a',trim='#141d3a',hem=.50,flare=.22,gather=(8,.006),legs='#ece8df'),
 'ma':dict(outfit='saree',main='#8c1f2f',alt='#b8443f',gold='#dcb463',trim='#1f4b3a',hem=.035,flare=.42,gather=(13,.010),pleat=True,ghomta='#8c1f2f',blouse='#1f4b3a'),
 'dadi':dict(outfit='saree',main='#efe9dc',alt='#cfd8c4',gold='#5f7f58',trim='#5f7f58',hem=.035,flare=.40,gather=(13,.010),pleat=True,ghomta='#efe9dc',blouse='#c9d3bf'),
 'npcman':dict(outfit='lungi',main='#7a8fa3',alt='#5b7086',gold='#38506b',trim='#38506b',hem=.10,flare=.16,gather=(9,.008)),
 'npcwoman':dict(outfit='gown',main='#6b4a78',alt='#8d6a9a',gold='#d8c08e',trim='#4a3056',hem=.05,flare=.6,gather=(13,.011),hijab='#3d3346'),
}
def flower(dx,dy,R,p=5):
    r=np.hypot(dx,dy); a=np.arctan2(dy,dx); e=R*(.62+.38*np.cos(p*a)); return (1-sm(r,e*.82,e)) - .8*(1-sm(r,R*.16,R*.22))
def band(d,s,w,per=.03):
    """ornamental zari band of width w; d=distance 0..w, s=along"""
    e=np.exp(-((d-w*.06)/(w*.045))**2)+np.exp(-((d-w*.94)/(w*.045))**2)
    u=(s/per)%1-.5; q=(d/w-.5); dia=1-sm(np.abs(u)*1.3+np.abs(q)*1.6,.34,.42); hole=1-sm(np.abs(u)*1.3+np.abs(q)*1.6,.14,.2)
    dots=1-sm(np.hypot((np.abs(u)-.5)*per,q*w),w*.07,w*.11)
    return np.clip((e+dia-hole+dots)*((d>0)&(d<w)),0,1)
def paint_cloth(b,g,st,pos,tag,sl,stt,S):
    """pos texel map -> albedo, gold mask"""
    x,y,z=pos[...,0],pos[...,1],pos[...,2]; cz=g['cz']; th=np.arctan2(x,z-cz); r=np.hypot(x,z-cz); hem=g['hem']
    M,A,GO,T=[hexc(st[k]) for k in ('main','alt','gold','trim')]; sh=x.shape
    s=th*np.maximum(r,.1); shY=b.J[BONES.index('upperarm_l')][1]; nkY=b.J[BONES.index('neck_01')][1]; front=(z>cz)
    col=np.tile(M,(*sh,1)); gold=np.zeros(sh,np.float32); o=st['outfit']; h=y-hem
    def buti(rows,cols,R,p=5,off=0,mask=1,yy=None):
        yy=y if yy is None else yy; iy=np.floor(yy/rows); a=(th/(2*np.pi)*cols+.5*(iy%2)+off)%1-.5; return np.clip(flower(a*2*np.pi/cols*r,(yy/rows-iy-.5)*rows,R,p),0,1)*mask
    nd=np.hypot(x/1.0,(y-(nkY+.0))/1.25) # neck distance (front yoke)
    if o in('gown','kameez'):
        t=np.clip((shY-y)/(shY-hem),0,1); k=sm(t,.35,1)[...,None]*.55; col=col*(1-k)+A*k if o=='gown' else col
        gold=np.maximum(gold,buti(.085,26,.013)*(~sl)*sm(h,.16,.2)*(y<nkY-.17)*.9)
        bw=.075 if o=='gown' else .05
        gold=np.maximum(gold,band(h-.012,s,bw,.05)*(~sl)); tr=((h<bw+.02)&~sl)[...,None]; col=np.where(tr,T,col)
        if o=='gown': gold=np.maximum(gold,band(h-bw-.03,s,.03,.03)*(~sl))
        yk=(nd<.165)&(y<nkY+.03)&front&~sl; gold=np.maximum(gold,yk*band(nd-.115,np.arctan2(x,nkY-y)*.14,.04,.028)); gold=np.maximum(gold,yk*(nd<.115)*(nd>.05)*np.clip(flower((x/.03+.5*(np.floor(y/.026)%2))%1*.03-.015,(y/.026)%1*.026-.013,.0085),0,1))
        gold=np.maximum(gold,((np.abs(x)<.016)&front&(y<nkY-.13)&(y>g['yw']-.0)&~sl)*band(x+.016,y,.032,.03))
        wb=np.abs(y-g['yw']); gold=np.maximum(gold,(~sl)*band(y-g['yw']+.015,s,.03,.026)) if o=='gown' else gold
        gold=np.maximum(gold,sl*(stt>.84)*band((stt-.84)*.5,np.arctan2(z,y)*.05+x,.045,.024))
    elif o=='panjabi':
        tw=.5+.5*np.sin(s*900)*np.sin(y*900); col=col*(1+.10*(tw[...,None]-.5)); col=col*(1+.05*np.sin(s*160))[...,None]
        pk=(np.abs(x)<.021)&front&(y<nkY+.03)&(y>shY-.30)&~sl; col=np.where(pk[...,None],A*.85,col); gold=np.maximum(gold,pk*band(x+.021,y,.042,.026))
        gold=np.maximum(gold,(y>nkY-.012)*(~sl)*(np.abs(x)<.09)*band(y-(nkY-.012),s,.035,.02)*.9); gold=np.maximum(gold,sl*(stt>.90)*band((stt-.90)*.5,np.arctan2(z,y)*.05+x,.03,.02))
    elif o=='saree':
        col=col*(1-.0)
        gold=np.maximum(gold,buti(.075,28,.010,4)*(~sl)*(y<shY-.02)*.85)
        gold=np.maximum(gold,band(h-.006,s,.075,.045)*(~sl)); col=np.where(((h<.09)&~sl)[...,None],T if b.name=='ma' else M,col)
        # blouse shows on the right shoulder/sleeves, pallu goes to the left shoulder
        dline=(y-(g['yw']+.02))-(x+.16)*.95   # diagonal from right waist to left shoulder
        bl=(sl|((dline>0)&front&(y>g['yw'])))
        BL=hexc(st['blouse']); 
        gold=np.where(bl,0,gold); col=np.where(bl[...,None],BL,col); dd=-dline; e=(~bl)&front&(y>g['yw']-.05)&(dd<.055)&(dd>0)&~sl
        gold=np.where(e,band(dd,x+y,.055,.035),gold); col=np.where(e[...,None],T if b.name=='ma' else M,col)
        gold=np.maximum(gold,sl*(stt>.86)*band((stt-.86)*.5,np.arctan2(z,y)*.05+x,.035,.024))
    elif o=='lungi':
        lg=(y<g['yw']-.02)&~sl; ch=(np.sin(s*70)>.7)*.5+(np.sin(y*70)>.7)*.5; L=np.array([70,92,110],np.float32); col=np.where(lg[...,None],L+ch[...,None]*np.array([70,40,60]),col)
        ck=(np.sin(s*95)>.86)|(np.sin(y*95)>.86); col=np.where((~lg&ck)[...,None],A,col); pl=(np.abs(x)<.014)&front&~lg&~sl; col=np.where(pl[...,None],M*1.08,col)
    wv=1+.05*np.sin(np.arange(sh[1])*2.1)[None,:]*np.sin(np.arange(sh[0])*2.1)[:,None]+noise(sh,40,3)*.10+noise(sh,4,8)*.05
    col=col*wv[...,None]; gold=np.clip(gold,0,1).astype(np.float32); hi=(.85+.3*noise(sh,2,77)+.15)[...,None]
    col=col*(1-gold[...,None])+GO*hi*gold[...,None]
    return np.clip(col,0,255),gold
def cloth_mesh(b,g,st,S,mat):
    V,Fc=g['v'],g['f']; RV=g['rest']; sl=g['sl']; stt=g['st']; cz=g['cz']; top=RV[~sl][:,1].max(); hem=RV[:,1].min()
    th=np.arctan2(RV[:,0],RV[:,2]-cz)/(2*np.pi)+.5; fs=sl[Fc].mean(1)>.5
    U=np.zeros((*Fc.shape,2)); tq=th[Fc]; w=(tq.max(1)-tq.min(1))>.5; tq=np.where(w[:,None]&(tq<.5),tq+1,tq)
    U[...,0]=tq*.985; U[...,1]=(RV[Fc][...,1]-hem)/(top-hem)*.76+.005
    # sleeves
    for s,sg,u0 in (('l',1,0),('r',-1,.5)):
        a,h_=b.J[BONES.index('upperarm_'+s)],b.J[BONES.index('hand_'+s)]; ax=(h_-a)/np.linalg.norm(h_-a); e1=np.cross(ax,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1)
        q=fs&(V[Fc][...,0].mean(1)*sg>0); p=V[Fc[q]]-a; an=np.arctan2(p@e2,p@e1)/(2*np.pi)+.5; ww=(an.max(1)-an.min(1))>.5; an=np.where(ww[:,None]&(an<.5),an+1,an)
        U[q,:,0]=u0+an*.46+.005; U[q,:,1]=.775+.22*np.clip(stt[Fc[q]],0,1)
    N=vnormals(V,Fc); nq=len(Fc); c=Fc.reshape(-1); uu=np.round(U.reshape(-1,2),5)
    key=np.c_[c,uu]; ku,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.reshape(-1); vi=ku[:,0].astype(int); uv=ku[:,1:]
    I=inv.reshape(nq,4); T=tris(I); fsv=np.zeros(len(vi)); fsv[I.reshape(-1)]=np.repeat(fs,4)
    A=np.c_[RV[vi],fsv,stt[vi],g['t'][vi]]; uvr=uv.copy()
    o,m=raster(uvr,T,A,S); 
    # wrap-around copies (u>1)
    o2,m2=raster(uvr-np.array([1,0]),T,A,S); o[~m&m2]=o2[~m&m2]; m|=m2
    col,gold=paint_cloth(b,g,st,o[...,:3],o[...,5],o[...,3]>.5,o[...,4],S)
    col=dilate(col,m,8); col[col.sum(-1)==0]=hexc(st['main'])
    orm=np.zeros((S,S,3),np.uint8); orm[...,0]=255; orm[...,1]=np.clip(205-gold*125,0,255); orm[...,2]=np.clip(gold*190,0,255)
    j,w=top4(g['W'][vi]); return dict(name='cloth',pos=V[vi],nrm=N[vi],uv=np.c_[uv[:,0],1-uv[:,1]],idx=T,mat=mat,jnt=j,wgt=w),Image.fromarray(col.astype(np.uint8)),Image.fromarray(orm).resize((S//2,S//2))
def simple_mesh(b,name,V,Fc,W,mat,uv=None,N=None,morphs=None):
    j,w=top4(W); return dict(name=name,pos=V,nrm=vnormals(V,Fc) if N is None else N,uv=np.zeros((len(V),2)) if uv is None else uv,idx=tris(Fc) if Fc.shape[1]==4 else Fc,mat=mat,jnt=j,wgt=w,**({'morphs':morphs} if morphs else {}))
def bodyW(b,P,region,k=6):
    t=cKDTree(b.v[region]); d,i=t.query(P,k=k); w=1/np.maximum(d,1e-4); w/=w.sum(1,keepdims=True); return (b.W[region[i]]*w[...,None]).sum(1)
def pad(b,W): return np.c_[W,np.zeros((len(W),len(b.bones)-W.shape[1]))]
def soften_arm(W):
    W=W.copy(); 
    for s in 'lr':
        ar=[i for i,n in enumerate(BONES) if n in('upperarm_'+s,'lowerarm_'+s,'hand_'+s)]; a=W[:,ar].sum(1); W[:,ar]*=.35; W[:,BONES.index('spine_03')]+=a*.35; W[:,BONES.index('clavicle_'+s)]+=a*.3
    return W/W.sum(1,keepdims=True)
def collider(b,g):
    body=vg('body'); hn=b.W[:,[BONES.index('head'),BONES.index('neck_01')]].sum(1); ear=np.zeros(len(b.v),bool)
    m=body[hn[body]>.3]; V=np.concatenate([b.v[m],g['v']]); N=np.concatenate([b.N[m],vnormals(g['v'],g['f'])]); return cKDTree(V),V,N
def frontz(b,x,y):
    body=vg('body'); v=b.v[body]; n=b.N[body]; m=(n[:,2]>-.35)&(v[:,2]>.0)&(b.W[body][:,HB]>.5); t=cKDTree(v[m][:,:2]); d,i=t.query(np.c_[x,y],k=4); w=1/(d+1e-4); w/=w.sum(1,keepdims=True); return (v[m][:,2][i]*w).sum(1)
def scarf(b,g,kind,mat):
    r=b.eyeR; ex,ey,ez=b.eyeC; nk=b.J[BONES.index('neck_01')]; shY=b.J[BONES.index('upperarm_l')][1]; hv=b.v[vg('body')]; top=hv[:,1].max(); hh=hv[hv[:,1]>ey]; hw=np.abs(hh[(np.abs(hh[:,1]-ey-.02)<.02)][:,0]).max()
    chin=hv[(np.abs(hv[:,0])<.01)&(hv[:,2]>ez-.02)&(hv[:,1]<b.lipY-.015)&(hv[:,1]>b.lipY-.08)]; chinY=chin[chin[:,2]>chin[:,2].max()-.012][:,1].min(); hc=np.array([0,ey+.02,ez-.10])
    nu,nt=96,46; ph=np.arange(nu)/nu*2*np.pi; s,c=np.sin(ph),np.cos(ph)
    if kind=='hijab':
        ytop=ey+3.35*r; ybot=chinY-.003; ym=(ytop+ybot)/2-.004; hgt=(ytop-ybot)/2
        ax=np.sign(s)*np.abs(s)**.92*hw*.83; ay=ym+c*hgt; HH=hv[(hv[:,2]>ez-.062)&(hv[:,1]>chinY-.03)]; sil=np.array([np.abs(HH[np.abs(HH[:,1]-q_)<.012][:,0]).max() if (np.abs(HH[:,1]-q_)<.012).any() else .0 for q_ in ay]); ax=np.sign(ax)*np.minimum(np.abs(ax),np.maximum(sil+.001,.0)); ax=np.fft.irfft(np.where(np.arange(nu//2+1)<9,np.fft.rfft(ax),0),nu); az=frontz(b,ax,ay); az=np.where(c<-.8,np.minimum(az,az[nu//2+0]*0+az)-.004*sm(-c,.8,1),az)
        # smooth the depth profile
        F_=np.fft.rfft(az); F_[7:]=0; az=np.fft.irfft(F_,nu); A=np.c_[ax,ay,az+.004]
        Hm=np.c_[s*.195,shY-np.where(c<0,.17*(-c)+.075*(1+c),.13*c+.075*(1-c)),-c*np.where(c<0,.13,.135)+nk[2]*.3]
    else:
        q=(1+c)/2; yA=(top-.012)*q+(shY-.15)*(1-q); k=sm(yA,nk[1]-.03,nk[1]+.09); xa=(hw+.018)*np.sqrt(np.clip(1-((yA-(ey-.02))/(top-.012-(ey-.02)))**2,0,1)); xa=np.where(yA>ey-.02,xa,(hw+.018)*sm(yA,shY-.17,ey-.01)**.55)
        za=np.where(yA>ey-.02,hc[2]+.055,hc[2]+.055+.0*yA); za=za+(1-k)*.045; A=np.c_[np.sign(s)*xa,yA,za]
        Hm=np.c_[s*.225,shY-np.where(c<0,.20*(-c)+.13*(1+c),.36*c+.13*(1-c)),-c*np.where(c<0,.13,.16)+nk[2]*.3]
    C=hc+np.c_[s*.105,c*.10+.0,np.where(c>0,-.06*c-.03,.02)]; Np=np.c_[s*.085,np.full(nu,nk[1]+.02),-c*.09+nk[2]-.005]
    if kind!='hijab': C=hc+np.c_[s*(hw+.03),np.clip(c,-.4,1)*.12,np.full(nu,-.06)]
    P=np.zeros((nu,nt,3)); 
    for i in range(nu):
        pl=np.array([A[i],C[i],Np[i],Hm[i]]) if c[i]>-.55 else np.array([A[i],(A[i]+Np[i])/2,Np[i],Hm[i]])
        if kind!='hijab' and c[i]<-.2: pl=np.array([A[i],(A[i]*.5+Hm[i]*.5),Hm[i]])
        L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pl,axis=0),axis=1))]; tt=np.linspace(0,L[-1],nt); P[i]=np.c_[[np.interp(tt,L,pl[:,k]) for k in range(3)]].T
    tree,cv,cn=collider(b,g); fx=np.zeros((nu,nt),bool); fx[:,0]=1; fx[:,-1]=1
    off=np.full((nu,nt),.012 if kind=='hijab' else .013)
    P=membrane(P,True,tree,cv,cn,off,it=70,fixed=fx); fx[:,-1]=0
    # let the hem settle outside the dress
    off[:,nt*2//3:]=.017; P[:,-1]=push(P[:,-1],tree,cv,cn,.019); P=membrane(P,True,tree,cv,cn,off,it=25,fixed=np.repeat((np.arange(nt)==0)[None]|(np.arange(nt)>=nt-1)[None],nu,0))
    Fc=grid_faces(nu,nt,True); N=vnormals(P.reshape(-1,3),Fc); 
    if (N*(P.reshape(-1,3)-hc)).sum()<0: Fc=Fc[:,::-1]; N=-N
    N=N.reshape(P.shape); t=np.linspace(0,1,nt)[None]; cc=c[:,None]; ss=s[:,None]
    if kind=='hijab':
        fr=sm(-cc,-.25,.5); d=.0024*np.sin(t*46+2.2*ss+np.sin(ss*3)*1.5)*fr*sm(t,.12,.3)*(1-sm(t,.86,1)*.4)
        d+=.0014*np.sin(ph[:,None]*19+t*7)*sm(t,.5,.9); d+=.0022*np.sin(t*30+ss*4)*(1-fr)*sm(np.abs(ss),.2,.8)*sm(t,.08,.25)
        e=(P[...,0]*.75+(P[...,1]-(shY-.02)))  # overlapping wrap edge
        d+=.0065*(1-sm(e,-.004,.004))*sm(-cc,.05,.35)*sm(t,.1,.25); d+=.004*(1-sm(t,0,.05))
    else:
        d=.006*np.sin(ph[:,None]*15+t*3)*sm(t,.35,.95)+.003*np.sin(t*20+3*ss)*sm(np.abs(ss),.1,.6)+.003*(1-sm(t,0,.05))
    P=P+N*d[...,None]; 
    # rolled inner edge
    inn=P[:,0]-N[:,0]*.012+(hc-P[:,0])*(.10 if kind=='hijab' else .03); inn[:,2]-=(.022 if kind=='hijab' else .006); Q=np.concatenate([inn[:,None],P],1); Fc=grid_faces(nu,nt+1,True); V=Q.reshape(-1,3); NN=vnormals(V,Fc)
    if (NN*(V-hc)).sum()<0: Fc=Fc[:,::-1]; NN=-NN
    reg=vg('body'); hm=b.W[reg][:,[i for i,n in enumerate(BONES) if n.split('_')[0] in('hand','index','middle','ring','pinky','thumb')]].sum(1)<.1; W=soften_arm(bodyW(b,V,reg[hm]))
    W=W.reshape(nu,nt+1,-1)
    for _ in range(14): W=(W+np.roll(W,1,0)+np.roll(W,-1,0)+np.concatenate([W[:,:1],W[:,:-1]],1)+np.concatenate([W[:,1:],W[:,-1:]],1))/5
    if kind=='hijab': kk=(1-sm(np.arange(nt+1)/nt,.10,.35))[None,:,None]
    else: kk=(sm(V[:,1],nk[1]+.02,nk[1]+.10)).reshape(nu,nt+1,1)
    hd=np.zeros(W.shape[-1]); hd[HB]=1; W=W*(1-kk)+hd*kk
    # seam-safe uv (duplicate first column)
    Qv=np.concatenate([Q,Q[:1]],0); Nv=np.concatenate([NN.reshape(nu,nt+1,3),NN.reshape(nu,nt+1,3)[:1]],0); Wv=np.concatenate([W,W[:1]],0); F2=grid_faces(nu+1,nt+1,False)
    if (np.cross(Qv.reshape(-1,3)[F2[:,1]]-Qv.reshape(-1,3)[F2[:,0]],Qv.reshape(-1,3)[F2[:,2]]-Qv.reshape(-1,3)[F2[:,0]])*(Nv.reshape(-1,3)[F2[:,0]])).sum()<0: F2=F2[:,::-1]
    uv=np.stack(np.meshgrid(np.linspace(0,1,nu+1),np.r_[0,np.linspace(.01,1,nt)],indexing='ij'),-1).reshape(-1,2)
    return simple_mesh(b,'scarf',Qv.reshape(-1,3),F2,pad(b,Wv.reshape(-1,Wv.shape[-1])),mat,uv=uv,N=Nv.reshape(-1,3))
def scarf_tex(col,gold=None,S=512,border=False):
    c=hexc(col); im=np.tile(c,(S,S,1)); im*=(1+noise((S,S),30,4)*.10+noise((S,S),3,5)*.07+.03*np.sin(np.arange(S)*1.9)[:,None])[...,None]
    y=np.arange(S)/S; Y=np.tile(y[:,None],(1,S)); X=np.tile(np.arange(S)/S,(S,1))
    if gold is not None:
        g=np.maximum(band(Y-.022,X*2.0,.05 if border else .012,.045),band(Y-.90,X*2.0,.085 if border else .03,.06)); 
        if border: iy=np.floor(Y/.11); a=((X*16+.5*(iy%2))%1-.5)/16*2; g=np.maximum(g,np.clip(flower(a*.9,(Y/.11-iy-.5)*.11,.014,4),0,1)*((Y>.12)&(Y<.88))*.8)
        im=im*(1-g[...,None])+hexc(gold)*g[...,None]
    return Image.fromarray(np.clip(im,0,255).astype(np.uint8))
def orna(b,g,mat):
    """scarf worn across the chest, both ends falling behind the shoulders"""
    shY=b.J[BONES.index('upperarm_l')][1]; tree,cv,cn=collider(b,g); nu,nt=90,18; u=np.linspace(-1,1,nu); P=np.zeros((nu,nt,3))
    key=np.array([[-1,-.13,shY-.52,-.17],[-.62,-.125,shY-.05,-.12],[-.45,-.105,shY+.06,-.02],[-.28,-.085,shY-.02,.12],[0,0,shY-.135,.17],[.28,.085,shY-.02,.12],[.45,.105,shY+.06,-.02],[.62,.125,shY-.05,-.12],[1,.13,shY-.52,-.17]])
    from scipy.interpolate import PchipInterpolator
    cur=np.c_[[PchipInterpolator(key[:,0],key[:,k])(u) for k in (1,2,3)]].T; tg=np.gradient(cur,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)
    rad=cur-np.array([0,0,b.J[BONES.index('spine_03')][2]]); rad[:,1]*=.0; rad+=np.array([0,1.0,0])*np.exp(-((np.abs(u)-.45)/.12)**2)[:,None]*.2; rad/=np.linalg.norm(rad,axis=1,keepdims=True); wd=np.cross(tg,rad); wd/=np.linalg.norm(wd,axis=1,keepdims=True)
    w=np.linspace(-1,1,nt); hw=.045+.045*np.exp(-(u/.3)**2)+.035*sm(np.abs(u),.6,1)
    P=cur[:,None]+wd[:,None]*(w[None,:,None]*hw[:,None,None]); fx=np.zeros((nu,nt),bool); fx[[0,-1]]=1
    P=membrane(P,False,tree,cv,cn,.013,it=22,fixed=None,lam=.3); Fc=grid_faces(nu,nt,False); V=P.reshape(-1,3); N=vnormals(V,Fc); 
    if (N*(V-[0,shY-.1,0])).sum()<0: Fc=Fc[:,::-1]; N=-N
    P=P+N.reshape(P.shape)*(.0065*np.cos(w*np.pi*4.5+u[:,None]*2)[...,None]+.002); V=push(P.reshape(-1,3),tree,cv,cn,.004); N=vnormals(V,Fc)
    reg=vg('body'); W=soften_arm(bodyW(b,V,reg)); W[:,HB]=0; W/=W.sum(1,keepdims=True); W=W.reshape(nu,nt,-1)
    for _ in range(10): W=(W+np.concatenate([W[:1],W[:-1]])+np.concatenate([W[1:],W[-1:]])+np.concatenate([W[:,:1],W[:,:-1]],1)+np.concatenate([W[:,1:],W[:,-1:]],1))/5
    uv=np.stack(np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nt),indexing='ij'),-1).reshape(-1,2)[:,::-1]
    return simple_mesh(b,'orna',V,Fc,pad(b,W.reshape(-1,W.shape[-1])),mat,uv=uv,N=N)
def legs(b,mat,top,off=.012,flare=.0,cut=.055):
    f=F[G=='helper-tights']; lw=b.W[:,[i for i,n in enumerate(BONES) if n.split('_')[0] in('thigh','calf','pelvis')]].sum(1); yy=b.v[:,1]
    m=(lw[f]>.4).all(1)&(yy[f]>cut).all(1)&(yy[f]<top).all(1); u,ff=subset(b.v,f[m]); V,ff,W=sub1(b.v[u],ff,b.W[u]); V=lap(V,ff,6); N=vnormals(V,ff)
    kn=b.J[BONES.index('calf_l')][1]; V=V+N*(off*sm(kn+.16-V[:,1],0,.12)-.004*sm(V[:,1]-kn,.0,.12)+flare*sm(kn+.1-V[:,1],0,kn))[:,None]+N*(.0014*np.sin(V[:,1]*60+V[:,0]*40)*sm(kn-V[:,1],-.05,.2))[:,None]
    W/=np.maximum(W.sum(1,keepdims=True),1e-6); return simple_mesh(b,'legs',V,ff,pad(b,W),mat,uv=V[:,:2]*8)
def shoes(b,mat):
    from scipy.spatial import ConvexHull
    out=[]
    for sd in 'lr':
        fw=b.W[:,[BONES.index('foot_'+sd),BONES.index('ball_'+sd)]].sum(1); vi=vg('body'); q=b.v[vi][(fw[vi]>.5)&(b.v[vi][:,1]<.035)]; h=ConvexHull(q[:,[0,2]]); c2=q[h.vertices][:,[0,2]]; c=(c2.min(0)+c2.max(0))/2; an=np.arange(36)/36*2*np.pi; D=np.c_[np.cos(an),np.sin(an)]; R=np.array([((c2-c)@d).max() for d in D]); R=.5*R+.25*(np.roll(R,1)+np.roll(R,-1)); 
        # support function -> outline
        dR=(np.roll(R,-1)-np.roll(R,1))/(4*np.pi/36); O=c+D*R[:,None]+np.c_[-np.sin(an),np.cos(an)]*dR[:,None]; toe=sm(O[:,1],c[1],c[1]+.09); P=[]
        for y,k,th in ((.0,1.02,0),(.010,1.07,0),(.012,1.03,0),(.026,1.04,.008),(.040,.96,.012),(.050,.80,.010),(.056,.55,.012),(.058,.2,.014)):
            o=c+(O-c)*k; P.append(np.c_[o[:,0],np.full(36,y)+th*(1-toe),o[:,1]])
        P.append(np.c_[np.tile(c,(36,1))[:,0],np.full(36,.05),np.tile(c,(36,1))[:,1]]); P=np.stack(P,1); Fc=grid_faces(36,P.shape[1],True); V=P.reshape(-1,3); N=vnormals(V,Fc)
        if (N*(V-[c[0],.03,c[1]])).sum()<0: Fc=Fc[:,::-1]
        t=sm(V[:,2],b.J[BONES.index('ball_'+sd)][2]-.02,b.J[BONES.index('ball_'+sd)][2]+.02); W=np.zeros((len(V),len(b.bones))); W[:,BONES.index('foot_'+sd)]=1-t; W[:,BONES.index('ball_'+sd)]=t; out.append(simple_mesh(b,'shoes',V,Fc,W,mat))
    return merge(out,'shoes')
def hairline(b,P,male):
    r=b.eyeR; ex,ey,ez=b.eyeC; zc=ez-.075; az=np.degrees(np.arctan2(np.abs(P[...,0]),P[...,2]-zc)); dy=(P[...,1]-ey)/r
    k=np.array([0,25,45,62,75,88,100,120,180]); h=np.array([3.55,3.45,2.9,2.2,.9,-.4,.6,-2.0,-4.2]) if male else np.array([3.45,3.3,2.7,1.9,.7,-.6,.6,-2.2,-4.4]); return dy-np.interp(az,k,h)
def paint_scalp(b):
    old=chars.skin_color; male=b.c['macro'][0]>.5
    def f(bb,pos,nrm,uv0,face,masks,lay):
        col=old(bb,pos,nrm,uv0,face,masks,lay); hl=hairline(b,pos,male)+noise(pos.shape[:2],3,31)*(.8 if male else .35)+noise(pos.shape[:2],10,32)*(.5 if male else .25); m=sm(hl,-.1,.55) if male else sm(hl,-.22,.18)*(1-masks['ears'])*(pos[...,1]>b.J[BONES.index('neck_01')][1]+.02); m=m[...,None]*.93
        hc=np.array(b.c['hair'],np.float32); return col*(1-m)+hc*m
    return f
def hair_tex(c,S=512):
    """4 strand-card columns with alpha"""
    R=np.random.default_rng(5); im=np.zeros((S,S,4),np.float32); base=np.array(c,np.float32); n=170; al=np.zeros((S,S),np.float32); lum=np.full((S,S),.75,np.float32)
    for k in range(4):
        x0=k*S//4; w=S//4
        for i in range(n):
            x=R.random(); L=.55+.5*R.random() if i>25 else 1.02; edge=min(x,1-x)*2; L*= .55+.45*min(1,edge*2.2) if i>25 else 1
            ys=np.arange(0,int(min(1,L)*S)); X=x0+3+(w-6)*(x+.05*np.sin(ys/S*3+R.random()*6)*(ys/S)); br=.55+.9*R.random()
            wd=1.6 if i%3 else 2.4
            for o in (-1,0,1):
                xi=np.clip((X+o).astype(int),x0+1,x0+w-2); a=(1-(ys/(L*S))**6)*np.clip(ys/S*(70+80*(i%7)/7)-.02*(i%5),0,1); a=a*(1 if o==0 else .6); upd=a>al[ys,xi]*.9; al[ys[upd],xi[upd]]=np.maximum(al[ys[upd],xi[upd]],a[upd]); lum[ys[upd],xi[upd]]=br
    lum=cv2.GaussianBlur(lum,(0,0),.7); im[...,:3]=np.clip(base*lum[...,None]*1.5+np.array([10,6,4])*(lum[...,None]>1.2),0,255); im[...,3]=np.clip(al*255,0,255); return Image.fromarray(im.astype(np.uint8),'RGBA')
def cards(b,paths,widths,col3=True):
    """paths list of (n,3) with outward normals -> ribbon mesh"""
    P=[];Nn=[];U=[];I=[];own=[]
    for q,((c,nr),w) in enumerate(zip(paths,widths)):
        n=len(c); tg=np.gradient(c,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; s=np.cross(tg,nr); s/=np.linalg.norm(s,axis=1,keepdims=True)+1e-9; nn=np.cross(s,tg)
        t=np.linspace(0,1,n); W=(w*(1-.55*sm(t,.55,1))*(.55+.45*sm(t,0,.04)))[:,None]; k0=len(P)*0+sum(len(x) for x in P); col=(q%4)/4; 
        for a,(o,bu) in enumerate(((-1,0),(0,.28),(1,0))):
            P.append(c+s*W*o+nn*W*bu); nv=nn+s*o*.55; Nn.append(nv/np.linalg.norm(nv,axis=1,keepdims=True)); U.append(np.c_[np.full(n,col+.012+(o+1)/2*.226),t]); own.append(np.c_[np.full(n,q),t])
        for a in range(2):
            i=np.arange(n-1)+k0+a*n; I.append(np.c_[i,i+n,i+1]); I.append(np.c_[i+1,i+n,i+n+1])
    return np.concatenate(P),np.concatenate(Nn),np.concatenate(U),np.concatenate(I),np.concatenate(own)
def scalp_pts(b,n,male,lo=.1,hi=99,seed=1):
    body=b.bf; R=np.random.default_rng(seed); c=b.v[body].mean(1); hw=b.W[body][...,HB].mean(1); er=b.masks['ears']; uv=VT[b.bt].mean(1); e=er[np.clip(((1-uv[:,1])*2047).astype(int),0,2047),np.clip((uv[:,0]*2047).astype(int),0,2047)]
    hl=hairline(b,c,male); m=(hw>.5)&(e<.3)&(hl>lo)&(hl<hi)&(np.linalg.norm(c-np.array([0,b.eyeC[1]+.02,b.eyeC[2]-.09]),axis=1)>.06); f=body[m]; ar=np.linalg.norm(np.cross(b.v[f[:,2]]-b.v[f[:,0]],b.v[f[:,3]]-b.v[f[:,1]]),axis=1); i=R.choice(len(f),n,p=ar/ar.sum()); a,b_=R.random((2,n,1)); q=b.v[f[i]]; qn=b.N[f[i]]
    bl=lambda q:(q[:,0]*(1-a)+q[:,1]*a)*(1-b_)+(q[:,3]*(1-a)+q[:,2]*a)*b_; N=bl(qn); return bl(q),N/np.linalg.norm(N,axis=1,keepdims=True)
def grow(b,g,roots,nrm,length,seg,part=.012,layer=(.004,.02),back=.5,seed=2,front_lock=.0,wave=.004,bun=False):
    R=np.random.default_rng(seed); tree,cv,cn=collider(b,g); n=len(roots); p=roots.copy(); h=layer[0]+(layer[1]-layer[0])*R.random(n); sg=np.where(roots[:,0]>part,1,-1); r=b.eyeR; ey=b.eyeC[1]; nk=b.J[BONES.index('neck_01')]; shY=b.J[BONES.index('upperarm_l')][1]
    fr_=sm(roots[:,2]-(b.eyeC[2]-.09),-.05,.05); d=np.c_[sg*(.10+.80*fr_),-.15+0*sg,np.full(n,-.75)]+R.normal(0,.05,(n,3)); d-=nrm*(d*nrm).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1,keepdims=True)
    L=length if not np.isscalar(length) else np.full(n,length); ds=(L/(seg*3))[:,None]; path=[p+nrm*.001]; lock=R.random(n)<front_lock; lock&=np.abs(np.degrees(np.arctan2(np.abs(roots[:,0]),roots[:,2]-b.eyeC[2]+.075)))<75; az=R.random(n)*6
    for k in range(seg*3):
        grav=np.array([0,-1.,0]); f=np.tile(grav,(n,1)); under=p[:,1]<ey+.03
        bk=np.where(lock,.0,back*(p[:,2]>nk[2]-.055)); f[:,2]-=bk*2.2*under; f[:,2]-=.5*(~under); f[:,0]+=np.where(lock,sg*.10,-.55*np.sign(p[:,0])*(np.abs(p[:,0])>.13)*(p[:,1]<shY+.02))
        if bun: f=np.c_[sg*.35*(p[:,2]>b.eyeC[2]-.07),np.full(n,-.30),np.full(n,-1.)]
        a=.14 if k<seg else .22; d=d*(1-a)+f*a; d/=np.linalg.norm(d,axis=1,keepdims=True); q=p+d*ds
        o=np.minimum(h,.002+.004*k); q2=push(q,tree,cv,cn,o) if True else q; mv=q2-p; d=mv/(np.linalg.norm(mv,axis=1,keepdims=True)+1e-9); p=p+d*ds; p=push(p,tree,cv,cn,o*.9); lim=np.where(lock,.105,.118)*(b.c['h']/1.66)+.03*(p[:,1]>shY+.06); ov=np.abs(p[:,0])-lim; p[:,0]-=np.sign(p[:,0])*np.maximum(ov,0)*.45*(p[:,1]<ey-.06); p[:,2]=np.where(~lock&(p[:,1]<shY+.03)&(p[:,2]>nk[2]-.03),p[:,2]-.012,p[:,2])
        if k%3==2: path.append(p.copy())
    path=np.stack(path,1); t=np.linspace(0,1,path.shape[1])[None]; path[...,0]+=wave*np.sin(t*9+az[:,None])*t; path[...,2]+=wave*.6*np.cos(t*8+az[:,None])*t
    # smooth along
    for _ in range(5): path[:,1:-1]=(path[:,:-2]+path[:,1:-1]*2+path[:,2:])/4
    hc=np.array([0,ey+.02,b.eyeC[2]-.09]); nr=path-hc; nr[...,1]*=sm(path[...,1],ey-.05,ey+.02); nr/=np.linalg.norm(nr,axis=-1,keepdims=True); tp=b.v[vg('body')][:,1].max(); e=np.diff(path,axis=1); e/=np.linalg.norm(e,axis=-1,keepdims=True)+1e-9; up_=np.diff(path[...,1],axis=1)[:,3:].max(1)>.004; bend=(e[:,1:]*e[:,:-1]).sum(-1).min(1); bad=(bend<.35)|up_|(np.abs(path[...,0]).max(1)>.150)|(path[...,1].max(1)>tp+.028)|(path[...,2].min(1)<b.eyeC[2]-.30); print('hair kept',(~bad).sum(),'of',len(bad),'bend',(bend<.35).sum(),'up',up_.sum())
    ok=np.nonzero(~bad)[0]; return [(path[i],nr[i]) for i in ok],lock[ok],ok
def cut_(c,zlim,hc):
    c=c.copy(); k=np.nonzero(c[:,2]<zlim)[0]
    if len(k): i=max(1,k[0]); e=c[i-1]+(hc-c[i-1])*.25; m=len(c)-i; c[i:]=c[i-1]+(e-c[i-1])*(np.arange(1,m+1)/m)[:,None]
    return c
def build(name,variant=None):
    st=ST[variant or name]; b,ft,sttx=None,None,None
    b0=build_body(name); b0.masks={'ears':mask_tex('ears')}
    import build as B_; f=paint_scalp(b0); chars_old=chars.skin_color; b0m=b0
    import builtins
    B_.mask_tex=mask_tex; B_.skin_color=f
    npc=name.startswith('npc'); b,ft,stx=base_parts(name,512 if npc else 1024) if False else B_.base_parts(name,512 if npc else 1024); B_.skin_color=chars_old
    b.masks['ears']=mask_tex('ears'); male=b.c['macro'][0]>.5; age=b.c['macro'][1]
    J=lambda n:b.J[BONES.index(n)]
    waist=J('spine_02')[1]-.02 if not male else J('spine_01')[1]
    g=make_garment(b,waist,st['hem'],st['flare'],sleeve=.95 if st['outfit']!='lungi' else .55,gather=st['gather'],loose=.020 if not male else .017,pleat=st.get('pleat',False),ring=.035 if not npc else .06)
    skirt_bones(b,g); g['W']=np.pad(g['W'],((0,0),(0,max(0,len(b.bones)-g['W'].shape[1]))))
    if variant=='ethia2' or name=='ethia':
        nkp=J('head')+[0,-.02,-.065]; shY=J('upperarm_l')[1]
        b.addb('hair_1','head',nkp); b.addb('hair_2','hair_1',[0,shY-.08,-.13]); b.addb('hair_3','hair_2',[0,shY-.28,-.14]); b.addb('hairf_l','head',J('head')+[.075,-.04,.0]); b.addb('hairf_r','head',J('head')+[-.075,-.04,.0]); g['W']=np.pad(g['W'],((0,0),(0,5)))
    b.boneIdx={n:i for i,n in enumerate(b.bones)}
    mats=[];imgs=[]
    def img(i): imgs.append(i); return len(imgs)-1
    def mat(m): mats.append(m); return len(mats)-1
    mF=mat(std('face',img(ft),rough=.5)); mS=mat(std('skin',img(stx),rough=.58)); mE=mat(std('eye',img(eye_tex(b.c['iris'])),rough=.05)); mT=mat(std('teeth',color=(.80,.75,.68),rough=.3)); mTo=mat(std('tongue',color=(.42,.13,.13),rough=.45)); 
    Wp=pad(b,b.W)
    # drop skin hidden by cloth
    hid=np.zeros(len(b.v),bool); fing=[i for i,n in enumerate(BONES) if n.split('_')[0] in('hand','index','middle','ring','pinky','thumb')]; vis=(b.W[:,fing].sum(1)>.02)|(b.W[:,HB]+b.W[:,BONES.index('neck_01')]>.35)|(b.v[:,1]>J('neck_01')[1]-.045)&(np.abs(b.v[:,0])<.09)
    lowarm=b.W[:,[BONES.index('lowerarm_l'),BONES.index('lowerarm_r')]].sum(1)>.5; vis|=lowarm&(np.abs(b.v[:,0])>abs(J('hand_l')[0])-(.10 if st['outfit']!='lungi' else .5))
    vis|=(b.v[:,1]<.12*(1.6 if st['outfit']=='lungi' else 1))&(b.v[:,1]>.045); kf=vis[b.bf].any(1)
    s=~b.inside&kf; ms=[mk(b,'face',b.bf[b.inside],b.bt[b.inside],b.fuv,mF,morph='body',W=Wp)]
    if npc: ms[0]['morphs']={k:v for k,v in ms[0]['morphs'].items() if k in('smile','aa','blinkL','blinkR')}
    ms.append(mk(b,'skin',b.bf[s],b.bt[s],VT,mS,W=Wp)); ms.append(merge([eye_mesh(b,1,mE),eye_mesh(b,-1,mE)],'eyes'))
    # lashes with painted alpha
    lt=np.zeros((128,512,4),np.uint8); lt[...,:3]=(14,9,9); lc=np.zeros((128,512),np.uint8); R=np.random.default_rng(2)
    for i in range(120): x=int(R.random()*512); l=95+int(28*R.random()); cv2.line(lc,(x,0),(x+int((x-200)/512*46),l),255,3,cv2.LINE_AA)
    lc[:14]=255; lt[...,3]=lc; mL=mat(std('lash',img(Image.fromarray(lt,'RGBA')),rough=.9,ds=True,alpha=.35))
    ex=head_extras(b,{'teeth':mT,'tongue':mTo,'lash':mL}) ; teeth=ex[:2]; tongue=ex[2]; la=[x for x in ex if x['name'].endswith('lashes-2')]
    for x in la:
        c=b.eyeC*np.array([np.sign(x['pos'][:,0].mean()),1,1]); d=np.linalg.norm(x['pos']-c,axis=1); d=(d-d.min())/(d.max()-d.min()); X=np.abs(x['pos'][:,0]); x['uv']=np.c_[(X-X.min())/(X.max()-X.min()),d]
    if not npc: ms+= [merge(teeth,'teeth'),tongue,merge(la,'lashes')] if not male else [merge(teeth,'teeth'),tongue]
    cm,ct,orm=cloth_mesh(b,g,st,1024 if not npc else 512,0); i1,i2=img(ct),img(orm); mm=std('cloth',i1,rough=1,ds=True,metal=1); mm['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':i2}; cm['mat']=mat(mm); ms.append(cm)
    if 'legs' in st: ms.append(legs(b,mat(std('legs',color=tuple((hexc(st['legs'])/255)**2.2),rough=.85)),st['hem']+.26,off=.014 if male else .016,flare=.012 if male else .05))
    if not npc or True: ms.append(shoes(b,mat(std('shoes',color=(.06,.03,.018) if (male or name in('ma','dadi')) else tuple((hexc(st['trim'])/255)**2.2*.5),rough=.45))))
    if 'hijab' in st: ms.append(scarf(b,g,'hijab',mat(std('hijab',img(scarf_tex(st['hijab'],st['gold'] if not npc else None)),rough=.82,ds=True))))
    if 'ghomta' in st: ms.append(scarf(b,g,'ghomta',mat(std('ghomta',img(scarf_tex(st['ghomta'],st['gold'],border=True)),rough=.8,ds=True))))
    if 'orna' in st: ms.append(orna(b,g,mat(std('orna',img(scarf_tex(st['orna'],'#b9cfe4')),rough=.85,ds=True))))
    # hair
    if 'hijab' not in st:
        mH=mat(std('hair',img(hair_tex(b.c['hair'],256 if npc else 512)),rough=.5,ds=True,alpha=.38))
        def hmesh(paths,w,wfn):
            P,N_,U,I,own=cards(b,paths,w); W=np.zeros((len(P),len(b.bones))); wfn(P,own,W); W/=W.sum(1,keepdims=True); return simple_mesh(b,'hair',P,I,W,mH,uv=U,N=N_)
        onlyhead=lambda P,o,W:W.__setitem__((slice(None),HB),1)
        if name=='ethia':
            p1,n1=scalp_pts(b,330,False,.05,seed=1); pf,nf=scalp_pts(b,420,False,-.1,99,seed=8); kf_=(np.abs(pf[:,0]-.016)<.030)&(pf[:,2]>b.eyeC[2]-.13); p1=np.r_[p1,pf[kf_]]; n1=np.r_[n1,nf[kf_]]; near=np.abs(p1[:,0]-.016)<.012; p1[near,0]=.016+np.sign(p1[near,0]-.016)*.0015; p2,n2=scalp_pts(b,130,False,-.2,.9,seed=3); p=np.r_[p1,p2]; n=np.r_[n1,n2]; R=np.random.default_rng(4); LL=(p[:,1]-(J('spine_01')[1]+.02))*(.93+.16*R.random(len(p)))+.05
            pa,lock,okk=grow(b,g,p,n,LL,15,part=.016,layer=(.004,.026),front_lock=.42); B=b.boneIdx; sy=J('upperarm_l')[1]
            def wf(P,o,W):
                lk=lock[o[:,0].astype(int)]&(P[:,2]>-.02); y=P[:,1]; h1=B['hair_1']; y1,y2,y3=np.array(b.jl)[[h1,B['hair_2'],B['hair_3']]][:,1]
                a=sm(y1+.03-y,0,.10); c2=sm(y2+.07-y,0,.14); c3=sm(y3+.07-y,0,.14); W[:,HB]=1-a; W[:,h1]=a*(1-c2); W[:,B['hair_2']]=a*c2*(1-c3); W[:,B['hair_3']]=a*c2*c3
                fl=np.where(P[:,0]>0,B['hairf_l'],B['hairf_r']); i=np.nonzero(lk)[0]; a2=sm(np.array(b.jl)[B['hairf_l']][1]+.02-y,0,.10)[i]; W[i]=0; W[i,HB]=1-a2; W[i,fl[i]]=a2
            ms.append(hmesh(pa,.013+.007*R.random(len(pa)),wf))
        elif male:
            nn=1000 if not npc else 260; p,n=scalp_pts(b,nn,True,.15,seed=2); R=np.random.default_rng(3); hc=np.array([0,b.eyeC[1]+.02,b.eyeC[2]-.09]); up=sm(n[:,1],.25,.75); fr=sm(p[:,2]-hc[2],-.05,.09); L=(.015+up*(.013+.017*fr))*(.8+.4*R.random(nn)); paths=[]
            for i in range(nn):
                sd=np.sign(p[i,0]+.02); comb=np.array([sd*.25*(1-up[i])+.22*up[i],.25+.35*fr[i]*up[i],-.85]); comb=comb if up[i]>.25 else np.array([0,-.75,-.65]); comb=comb+R.normal(0,.12,3); d=comb-n[i]*(comb@n[i])*(1-.0); d/=np.linalg.norm(d); d=d+n[i]*(.62*up[i]*(.45+.75*fr[i])+.04); d/=np.linalg.norm(d); q=[p[i]+n[i]*.0005]; m=5
                for k in range(m-1): q.append(q[-1]+d*L[i]/(m-1)); d=d*.9+comb*.13*up[i]-n[i]*(.20*up[i]+.03); d/=np.linalg.norm(d)
                paths.append((np.array(q),np.tile(n[i],(m,1))))
            ms.append(hmesh(paths,(.0034+.0026*up+.002*R.random(nn))*(1 if not npc else 1.8),onlyhead))
        else:
            p,n=scalp_pts(b,420,False,-.1,99,seed=5); kp=(p[:,2]>b.eyeC[2]-.085)&(p[:,1]>b.eyeC[1]-.01); p,n=p[kp],n[kp]; nr_=np.abs(p[:,0])<.012; p[nr_,0]=np.sign(p[nr_,0])*.0012; R=np.random.default_rng(6); pa,_,_=grow(b,g,p,n,np.full(len(p),.125),7,part=.0,layer=(.002,.0045),back=.2,wave=.0,bun=True); hcz=np.array([0,b.eyeC[1]+.02,b.eyeC[2]-.10]); pa=[(cut_(c_,b.eyeC[2]-.040,hcz),n_) for c_,n_ in pa]; ms.append(hmesh(pa,.010+.004*R.random(len(pa)),onlyhead))
    if name=='mia':
        R=np.random.default_rng(9); n=1100; r=b.eyeR; x=(R.random(n)*2-1); y=R.random(n); X=x*1.72*r; w=(1-np.abs(x)**2.2); Y=b.lipTop+.0008+(y*.62*w+.02)*r-.32*r*np.abs(x)**2; Z=frontz(b,X,Y); P=np.c_[X,Y,Z+.0004]; Nn=np.tile([0,.1,1.],(n,1))+np.c_[x*.5,0*x,0*x]; Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); D=np.c_[x*1.1+np.sign(x)*.15,-.9+0*x,.10+0*x]+R.normal(0,.12,(n,3)); D/=np.linalg.norm(D,axis=1,keepdims=True)
        hp,hn,hu,hi,src=strands(b,P,Nn,D,(.42+.22*R.random(n))*r,.00042,2,curl=.12,lift=.12); reg=b.lipv; reg=vg('body')[b.W[vg('body')][:,HB]>.5]; M,_,_,_=nearest_morph(b,P,reg); M={k:(v[0][src],np.zeros((len(src),3))) for k,v in M.items()}; W=np.zeros((len(hp),len(b.bones))); W[:,HB]=1; ms.append(simple_mesh(b,'moustache',hp,hi,W,mat(std('moustache',color=(.012,.008,.006),rough=.6,ds=True)),uv=hu,N=hn,morphs=M))
    if name=='ethia':
        # round glasses
        r=b.eyeR; ex_,ey,ez=b.eyeC; Rg=.0238; zc=ez+r*1.62; tub=.00105; V=[];Fq=[]
        def tube(path,rad,closed):
            n=len(path); tg=np.roll(path,-1,0)-np.roll(path,1,0) if closed else np.gradient(path,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); a=np.cross(tg,[.01,.02,1.]) if closed else np.cross(tg,[0,1.,.05]); a/=np.linalg.norm(a,axis=1,keepdims=True); c=np.cross(tg,a); k0=sum(len(v) for v in V); an=np.arange(7)/7*2*np.pi
            V.append((path[:,None]+rad*(a[:,None]*np.cos(an)[None,:,None]+c[:,None]*np.sin(an)[None,:,None])).reshape(-1,3))
            for i in range(n if closed else n-1):
                for j in range(7): Fq.append([k0+i*7+j,k0+i*7+(j+1)%7,k0+((i+1)%n)*7+(j+1)%7,k0+((i+1)%n)*7+j])
        an=np.linspace(0,2*np.pi,44,endpoint=False); ear=np.abs(b.v[vg('body')][:,0])[(np.abs(b.v[vg('body')][:,1]-ey)<.012)&(b.v[vg('body')][:,2]<ez-.06)].max(); lens=[]
        for sd in (1,-1):
            cx=sd*(ex_+.0004); ring=np.c_[cx+Rg*np.cos(an),ey-.0015+Rg*np.sin(an),zc-np.abs(cx+Rg*np.cos(an))*.10-.0*an]; tube(ring,tub,True); lens.append(ring)
            x0=abs(cx)+Rg; tube(np.array([[sd*x0,ey+.004,zc-x0*.10],[sd*(x0+.006),ey+.005,zc-.018],[sd*(ear-.012),ey+.004,ez-.045],[sd*(ear-.008),ey-.002,ez-.085],[sd*(ear-.010),ey-.018,ez-.098]]),.0009,False)
        bx=ex_-Rg; t=np.linspace(-1,1,9); tube(np.c_[t*bx,ey+.004+.003*(1-t**2),zc-.0045+.003*(1-t**2)-0*t],.001,False)
        V_=np.concatenate(V); W=np.zeros((len(V_),len(b.bones))); W[:,HB]=1; ms.append(simple_mesh(b,'glasses',V_,np.array(Fq),W,mat(std('glasses',color=(.06,.035,.03),rough=.25,metal=.7,ds=True))))
        Lv=[];Lf=[]
        for ring in lens: k=len(Lv); Lv+=[ring.mean(0)+[0,0,.001]]+list(ring); Lf+=[[k,k+1+i,k+1+(i+1)%44] for i in range(44)]
        lm=std('lens',color=(1,1,1),rough=.03); lm['alphaMode']='BLEND'; lm['pbrMetallicRoughness']['baseColorFactor'][3]=.10; W=np.zeros((len(Lv),len(b.bones))); W[:,HB]=1; ms.append(simple_mesh(b,'lens',np.array(Lv),np.array(Lf),W,mat(lm),N=np.tile([0,0,1.],(len(Lv),1))))
    out=OUT+(variant or name)+'.glb'; write_glb(out,ms,b.bones,b.par,np.array(b.jl),materials=mats,images=imgs)
    print(variant or name,'tris',{m['name']:len(m['idx']) for m in ms},'KB',os.path.getsize(out)//1024,flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]: build('ethia','ethia2') if a=='ethia2' else build(a)
