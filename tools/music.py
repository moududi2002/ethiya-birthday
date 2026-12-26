import numpy as np, re, base64, subprocess, io, sys, os
from scipy.signal import fftconvolve, butter, sosfilt
import scipy.io.wavfile as wf
SR=44100; SF='/home/claude/src/sf/'; OUT='/home/claude/audio/'; rng=np.random.default_rng(11)
NN={n:i for i,n in enumerate(['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B'])}
_c={};_raw={}
def dec(b,ch=1): p=subprocess.run(['ffmpeg','-v','quiet','-i','-','-f','f32le','-ac',str(ch),'-ar',str(SR),'-'],input=b,capture_output=True); return np.frombuffer(p.stdout,np.float32)
def samp(ins,m):
    k=(ins,m)
    if k in _c: return _c[k]
    if ins not in _raw: s=open(SF+ins+'.js').read(); _raw[ins]={a:b for a,b in re.findall(r'"([A-G]b?\d)": "data:audio/mp3;base64,([^"]+)"',s)}
    n=[a for a in NN if NN[a]==m%12][0]+str(m//12-1); a=dec(base64.b64decode(_raw[ins][n])); i=np.argmax(np.abs(a)>.003); _c[k]=a[max(0,i-60):]; return _c[k]
def P(s): # 'D4' -> midi
    m=re.match(r'([A-G])([b#]?)(\d)',s); return NN[m[1]]+{'':0,'b':-1,'#':1}[m[2]]+12*(int(m[3])+1)
class Song:
    def __init__(s,bpm,beats): s.bpm=bpm; s.L=beats*60/bpm; s.n=int(s.L*SR); s.tail=int(5*SR); s.b=np.zeros((s.n+s.tail,2),np.float32); s.w=np.zeros_like(s.b)
    def note(s,ins,m,t,d,v=.5,pan=0,wet=.3,rel=.25,att=0,hum=.008):
        m=P(m) if isinstance(m,str) else m; a=samp(ins,m); t0=int(max(0,t*60/s.bpm+rng.normal(0,hum))*SR); n=int((d*60/s.bpm+rel)*SR); a=a[:n].copy(); r=min(len(a),int(rel*SR)); a[-r:]*=np.linspace(1,0,r)**1.5
        if att: k=min(len(a),int(att*SR)); a[:k]*=np.linspace(0,1,k)
        s.put(a*v*(1+rng.normal(0,.05)),t0,pan,wet)
    def put(s,a,t0,pan=0,wet=.2):
        a=a[:len(s.b)-t0]; l,r=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4); x=np.stack([a*l,a*r],1); s.b[t0:t0+len(a)]+=x; s.w[t0:t0+len(a)]+=x*wet
    def mel(s,ins,seq,t=0,**k):
        for x in seq.split():
            n,d=x.split(':'); d=float(d)
            if n!='-':
                for q in n.split('+'): s.note(ins,q,t,d,**k)
            t+=d
        return t
    def drum(s,kind,t,v=.4,pan=0): s.put(DR[kind]*v,int(t*60/s.bpm*SR),pan,.15)
    def out(s,name,loop=True,vol=.8):
        ir=IR; w=np.stack([fftconvolve(s.w[:,c],ir[:,c])[:len(s.b)] for c in(0,1)],1); x=s.b+w*.9
        if loop: y=x[:s.n].copy(); tl=x[s.n:]; y[:len(tl)]+=tl[:s.n]; x=np.concatenate([y,y[:SR]])
        else: f=int(1.5*SR); x[-f:]*=np.linspace(1,0,f)[:,None]
        x=x/np.abs(x).max()*vol if np.abs(x).max()>0 else x; x=np.tanh(x*1.15)/np.tanh(1.15)*vol/ .8*.8; save(name,x,96); print(name,round(len(x)/SR,1),flush=True)
def save(name,x,kb=64):
    x=np.asarray(x,np.float32); ch=1 if x.ndim==1 else 2; subprocess.run(['ffmpeg','-v','quiet','-y','-f','f32le','-ar',str(SR),'-ac',str(ch),'-i','-','-b:a',f'{kb}k',OUT+name+'.mp3'],input=x.tobytes(),check=True)
def filt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
t_=np.arange(int(2.6*SR))/SR; IR=np.stack([filt(rng.normal(0,1,len(t_))*np.exp(-t_*2.6),200,5200) for _ in(0,1)],1); IR/=np.sqrt((IR**2).sum(0)); IR*=.55
def T(d): return np.arange(int(d*SR))/SR
def env(d,k): return np.exp(-T(d)*k)
def sweep(d,f0,f1,k): t=T(d); f=f1+(f0-f1)*np.exp(-t*k); return np.sin(2*np.pi*np.cumsum(f)/SR)
DR=dict(dha=sweep(.5,170,82,18)*env(.5,7)+.35*sweep(.5,420,390,9)*env(.5,14),na=.6*sweep(.3,520,500,9)*env(.3,20)+.25*filt(rng.normal(0,1,int(.3*SR)),2500)*env(.3,70),ge=sweep(.55,120,64,10)*env(.55,6),tin=.5*sweep(.4,410,400,5)*env(.4,11),sh=.35*filt(rng.normal(0,1,int(.09*SR)),5500)*env(.09,45),clap=sum(np.pad(filt(rng.normal(0,1,int(.12*SR)),900,5200)*env(.12,55),(int(o*SR),1400-int(o*SR))) for o in(0,.009,.017))*.7,bell=sum(a*np.sin(2*np.pi*f*T(.8))*env(.8,k) for f,a,k in((2093,.4,5),(4186,.2,8),(6271,.08,12))))
CH={'D':['D3','A3','D4','Gb4'],'A':['A2','E3','A3','Db4'],'Bm':['B2','Gb3','B3','D4'],'G':['G2','D3','G3','B3'],'Em':['E3','B3','E4','G4'],'Gbm':['Gb2','Db3','Gb3','A3'],'C':['C3','G3','C4','E4'],'F':['F2','C3','F3','A3'],'Am':['A2','E3','A3','C4'],'Dm':['D3','A3','D4','F4'],'Gg':['G2','D3','G3','B3'],'Eb':['Eb3','Bb3','Eb4','G4']}
THEME="A4:1 D5:1 E5:1 Gb5:2 E5:.5 D5:.5 E5:2 A4:1 B4:1 D5:1 Gb5:1 E5:3 -:1 A4:1 D5:1 E5:1 Gb5:2 A5:1 G5:1.5 Gb5:.5 E5:1 D5:1 E5:1 Gb5:.5 E5:.5 D5:3 -:1"
def arp(s,ins,ch,t,beats,pat=(0,1,2,3,2,1),st=.5,v=.3,**k):
    c=CH[ch]; i=0; x=t
    while x<t+beats-1e-6: s.note(ins,c[pat[i%len(pat)]%4],x,st*2.2,v,**k); x+=st; i+=1
def pad(s,ch,t,b,v=.16,ins='string_ensemble_1',up=0): 
    for q in CH[ch][1:]: s.note(ins,P(q)+up,t,b,v,pan=rng.uniform(-.5,.5),wet=.6,rel=.9,att=.5)
def songs():
    s=Song(74,64) ; pr=['D','A','Bm','G','D','Gbm','G','A']*2
    for i,c in enumerate(pr): arp(s,'acoustic_grand_piano',c,i*4,4,v=.26,pan=-.2,wet=.45); i>3 and pad(s,c,i*4,4,.10)
    s.mel('music_box',THEME,0,v=.55,wet=.6,pan=.2); s.mel('flute',THEME,32,v=.30,wet=.6,att=.05); s.mel('celesta',THEME,32,v=.28,wet=.6,pan=.35); s.out('title')
    # happy birthday (public domain melody)
    s=Song(108,54); HB="C4:.75 C4:.25 D4:1 C4:1 F4:1 E4:2 C4:.75 C4:.25 D4:1 C4:1 G4:1 F4:2 C4:.75 C4:.25 C5:1 A4:1 F4:1 E4:1 D4:1 Bb4:.75 Bb4:.25 A4:1 F4:1 G4:1 F4:3"; hc=[('F',1,3),('C',4,3),('C',7,3),('F',10,3),('F',13,3),('F',16,3),('Bb',19,1),('F',20,2),('C',22,1),('F',23,3)]; CH['Bb']=['Bb2','F3','Bb3','D4']
    for r,t0 in enumerate((0,26)):
        s.mel('acoustic_grand_piano' if r==0 else 'celesta',HB,t0,v=.6,wet=.3); s.mel('music_box' if r==0 else 'flute',re.sub(r'([A-G]b?)(\d)',lambda m:m[1]+str(int(m[2])+1),HB),t0,v=.35,wet=.4,pan=.3)
        for c,a,b in hc:
            for k in range(b): q=CH[c]; s.note('acoustic_guitar_nylon' ,q[0 if k==0 else 1],t0+a+k,1,.4,pan=-.3); [s.note('pizzicato_strings' if r else 'acoustic_guitar_nylon',x,t0+a+k,.4,.22,pan=.2) for x in q[2:] if k]
            r and pad(s,c,t0+a,b,.14)
        for k in range(1,26): s.drum('clap',t0+k,.16 if r==0 else .24,rng.uniform(-.4,.4)); s.drum('sh',t0+k+.5,.2,.3)
    s.out('birthday',loop=False)
    # party
    s=Song(112,64); pr=['D','Bm','G','A']*4
    for i,c in enumerate(pr):
        for k in range(4): s.note('acoustic_bass',CH[c][0] if k%2==0 else CH[c][1],i*4+k,.8,.34 if k%2==0 else .24); [s.note('acoustic_guitar_nylon',q,i*4+k+.5,.4,.2,pan=-.35) for q in CH[c][1:]]; s.drum('dha' if k%4==0 else 'na',i*4+k,.30); s.drum('sh',i*4+k+.5,.3,.3); s.drum('tin',i*4+k+.75,.12)
    m1="Gb5:.5 A5:.5 B5:1 A5:.5 Gb5:.5 E5:1 D5:.5 E5:.5 Gb5:1 E5:1 D5:1 B4:.5 D5:.5 E5:1 Gb5:.5 E5:.5 D5:1 E5:1.5 Gb5:.5 E5:2"; m2="A4:.5 D5:.5 Gb5:1 E5:.5 D5:.5 Gb5:1 B4:.5 D5:.5 Gb5:1 E5:1 D5:1 G5:.5 Gb5:.5 E5:1 D5:.5 B4:.5 D5:1 D5:1 E5:1 D5:2"
    s.mel('celesta',m1,0,v=.42,pan=.2); s.mel('pizzicato_strings',m2,16,v=.6,pan=-.1); s.mel('flute',m1,32,v=.3,att=.03,wet=.4); s.mel('celesta',m2,48,v=.42,pan=.2); s.mel('music_box',m2,48,v=.3,pan=-.3); s.out('party',vol=.7)
    # dua
    s=Song(58,48); pr=['D','G','Em','A','Bm','G','D','A','G','A','Bm','D']
    for i,c in enumerate(pr): pad(s,c,i*4,4.2,.17); arp(s,'acoustic_grand_piano',c,i*4,4,(0,2,3,2),1,.16,wet=.6)
    s.mel('flute',"-:2 Gb5:1.5 E5:.5 D5:3 B4:1 D5:2.5 E5:.5 E5:3 -:2 Gb5:1 A5:1 B5:2 A5:1 Gb5:1 E5:3 D5:1 D5:3 E5:1 Gb5:2 E5:2 D5:2 B4:1 A4:1 B4:2 D5:2 E5:3 Gb5:1 D5:4 -:1",0,v=.34,wet=.7,att=.08,rel=.4); s.out('dua',vol=.62)
    # sisters
    s=Song(66,96); pr=['D','A','Bm','G','D','Gbm','G','A','Bm','Gbm','G','D','G','D','Em','A','D','A','Bm','G','G','A','D','D']
    for i,c in enumerate(pr): arp(s,'acoustic_grand_piano',c,i*4,4,(0,1,2,3,2,3,2,1),.5,.24+.05*(i>15),wet=.5); i>7 and pad(s,c,i*4,4.2,.12+.05*(i>15))
    s.mel('acoustic_grand_piano',THEME,0,v=.52,wet=.5); B2="Gb5:2 E5:1 D5:1 Db5:2 A4:2 B4:1 D5:1 G5:1 Gb5:1 Gb5:3 E5:1 D5:2 B4:1 D5:1 A4:3 B4:1 G4:1 B4:1 E5:1 D5:1 Db5:4"; s.mel('cello',re.sub(r'([A-G]b?)(\d)',lambda m:m[1]+str(int(m[2])-1),B2),32,v=.42,wet=.55,att=.1,rel=.4); s.mel('acoustic_grand_piano',B2,32,v=.38,wet=.5); s.mel('acoustic_grand_piano',re.sub(r'([A-G]b?)(\d)',lambda m:f'{m[1]}{m[2]}+{m[1]}{int(m[2])+1}',THEME),64,v=.42,wet=.5); s.mel('cello',"D4:3 E4:1 Gb4:4 D4:3 E4:1 B3:4 B3:4 Db4:4 D4:6 -:2",64,v=.34,wet=.5,att=.15); s.out('sisters',vol=.72)
    # outing: folk flavoured
    s=Song(100,64); pr=['D','D','G','D','Bm','G','A','D']*2; f1="D5:.5 E5:.5 Gb5:.5 A5:.5 B5:1 A5:1 Gb5:.5 A5:.5 Gb5:.5 E5:.5 D5:2 B4:.5 D5:.5 E5:1 D5:.5 B4:.5 A4:1 A4:.5 B4:.5 D5:1 E5:.5 Gb5:.5 E5:1 Gb5:.5 A5:.5 B5:1 D6:.5 B5:.5 A5:1 B5:.5 A5:.5 Gb5:1 E5:.5 D5:.5 E5:1 Gb5:.5 E5:.5 D5:.5 B4:.5 A4:1 B4:1 D5:3 -:1"
    for i,c in enumerate(pr):
        for k,q in enumerate((0,2,1,3,2,3,1,2)): s.note('acoustic_guitar_nylon',CH[c][q],i*4+k*.5,.8,.34 if k%4==0 else .24,pan=-.25)
        for k,(d,v) in enumerate((('dha',.34),('na',.2),('tin',.2),('na',.22),('ge',.3),('na',.2),('dha',.26),('na',.24))): s.drum(d,i*4+k*.5,v,.1)
        s.note('acoustic_bass',CH[c][0],i*4,1.8,.32); s.note('acoustic_bass',CH[c][1],i*4+2,1.6,.24)
    s.mel('flute',f1,0,v=.38,wet=.45,att=.03); s.mel('sitar',re.sub(r'([A-G]b?)(\d)',lambda m:m[1]+str(int(m[2])-1),f1),32,v=.34,wet=.35,pan=.25); s.mel('flute',f1,32,v=.2,wet=.5,att=.05,pan=-.2); s.out('outing',vol=.7)
    # restaurant
    s=Song(84,64); pr=['Dm','C','Bb','Am','Dm','C','Bb','Dm']*2; k1="A4:1 D5:.5 E5:.5 F5:1.5 E5:.5 E5:.5 D5:.5 C5:1 D5:2 D5:.5 F5:.5 G5:1 F5:.5 E5:.5 D5:1 C5:1.5 D5:.5 A4:2 A4:.5 D5:.5 F5:.5 A5:.5 G5:1 F5:1 G5:.5 F5:.5 E5:.5 C5:.5 D5:2 F5:.5 E5:.5 D5:1 C5:.5 A4:.5 C5:1 D5:3 -:1"
    for i,c in enumerate(pr):
        for q in(0,2.5): s.note('acoustic_guitar_nylon',CH[c][1],i*4+q,1,.26,pan=-.2)
        for k,(d,v) in enumerate((('dha',.28),('tin',.16),('na',.18),('na',.14),('ge',.22),('tin',.16),('dha',.22),('na',.18))): s.drum(d,i*4+k*.5,v)
        pad(s,c,i*4,4,.07)
    s.mel('sitar',k1,0,v=.46,wet=.4); s.mel('flute',k1,32,v=.28,wet=.5,att=.04); s.out('kacchi',vol=.6)
    # fair waltz
    s=Song(168,96); pr=['D','D','A','A','A','A','D','D','D','D','G','G','A','A','D','D']*2; w="Gb5:1 G5:1 Gb5:1 A5:2 Gb5:1 E5:1 F5:1 E5:1 G5:2 E5:1 Db5:1 D5:1 E5:1 A5:2 G5:1 Gb5:1 E5:1 Gb5:1 D5:3 Gb5:1 G5:1 Gb5:1 A5:2 D6:1 B5:1 A5:1 B5:1 G5:3 A5:1 B5:1 A5:1 G5:1 E5:1 Db5:1 D5:3 D5:2 -:1"
    for i,c in enumerate(pr): s.note('acoustic_bass',CH[c][0 if i%2==0 else 1],i*3,1,.36); [s.note('accordion',q,i*3+k,.35,.13,pan=-.3,rel=.08) for k in(1,2) for q in CH[c][1:]]; s.drum('ge',i*3,.2); s.drum('sh',i*3+1,.3); s.drum('sh',i*3+2,.3)
    s.mel('accordion',w,0,v=.30,rel=.1,wet=.25); s.mel('celesta',w,48,v=.42,pan=.3); s.mel('accordion',w,48,v=.24,rel=.1,wet=.25,pan=-.1); s.out('fair',vol=.62)
    # night / romance
    s=Song(70,64); pr=['G','D','Em','C','G','Bm','C','D']*2; CH['Bm']=['B2','Gb3','B3','D4']; r="B4:1 D5:1 G5:2 Gb5:1 E5:.5 D5:.5 D5:2 E5:1 G5:1 B5:1.5 A5:.5 G5:3 -:1 B4:1 D5:1 G5:1 A5:1 B5:2 A5:1 Gb5:1 G5:1 E5:1 C5:1 E5:1 D5:4"
    for i,c in enumerate(pr): arp(s,'acoustic_guitar_nylon',c,i*4,4,(0,2,3,2,1,2,3,2),.5,.34,pan=-.2,wet=.4); i%8>3 and pad(s,c,i*4,4,.09)
    s.mel('vibraphone',r,0,v=.42,wet=.6,pan=.2); s.mel('flute',r,32,v=.30,wet=.6,att=.06); s.mel('acoustic_grand_piano',r,32,v=.22,wet=.6,pan=.25); s.out('night',vol=.62)
    # finale
    s=Song(72,64); pr=['D','A','Bm','G','D','Gbm','G','A']*2
    for i,c in enumerate(pr): arp(s,'acoustic_grand_piano',c,i*4,4,(0,1,2,3,2,3,2,1),.5,.28,wet=.45); pad(s,c,i*4,4.2,.16+.05*(i>7)); s.note('acoustic_bass',CH[c][0],i*4,3.6,.26)
    s.mel('flute',THEME,0,v=.32,wet=.6,att=.05); s.mel('music_box',THEME,0,v=.4,wet=.5,pan=.3); s.mel('string_ensemble_1',re.sub(r'([A-G]b?)(\d)',lambda m:f'{m[1]}{m[2]}+{m[1]}{int(m[2])+1}',THEME),32,v=.26,wet=.5,att=.08,rel=.4); s.mel('acoustic_grand_piano',re.sub(r'([A-G]b?)(\d)',lambda m:f'{m[1]}{m[2]}+{m[1]}{int(m[2])+1}',THEME),32,v=.42,wet=.5); [s.drum('bell',i*8,.10,.4) for i in range(4,8)]; s.out('finale',vol=.75)
def nz(d): return rng.normal(0,1,int(d*SR))
def mixat(n,items): x=np.zeros(int(n*SR)); [x.__setitem__(slice(int(t*SR),int(t*SR)+len(a)),x[int(t*SR):int(t*SR)+len(a)]+a[:max(0,len(x)-int(t*SR))]) for t,a in items]; return x
def norm(x,v=.8): return x/np.abs(x).max()*v
def rev(x,k=.3,tail=.8): y=np.r_[x,np.zeros(int(tail*SR))]; return y+k*fftconvolve(y,IR[:,0])[:len(y)]
def murmur(d,nv=14,seed=0,lo=180,hi=2400):
    """walla: many band-limited, syllable-gated voices without words"""
    R=np.random.default_rng(seed); n=int(d*SR); o=np.zeros(n); t=np.arange(n)/SR
    for i in range(nv):
        f0=R.uniform(95,240); vib=np.cumsum(f0*(1+.10*np.interp(t,np.arange(0,d+1,.35),R.normal(0,1,len(np.arange(0,d+1,.35))))))/SR; src=sum(np.sin(2*np.pi*vib*h)/h for h in range(1,9)); g=np.interp(t,np.arange(0,d+1,.13),np.clip(R.normal(.1,.8,len(np.arange(0,d+1,.13))),0,1.4)); talk=np.interp(t,np.arange(0,d+2,1.6),(R.random(len(np.arange(0,d+2,1.6)))>.4)*1.); fm=R.uniform(400,900); o+=filt(src*g*talk,fm*.6,fm*2.6)*R.uniform(.3,1)
    return filt(o,lo,hi)
def loopfix(x,d=1.0): k=int(d*SR); y=x[:-k].copy(); w=np.linspace(0,1,k); y[:k]=y[:k]*w+x[-k:]*(1-w); return np.concatenate([y,y[:SR]])
def sfx():
    kn=lambda f:sweep(.16,f*1.5,f,60)*env(.16,38)+.25*filt(nz(.16),300,2600)*env(.16,75)
    save('knock',norm(rev(mixat(1.0,[(0,kn(190)),(.24,kn(185)*.9),(.50,kn(195))]),.12,.5),.9)); t=T(1.1); save('door',norm(rev(np.sin(2*np.pi*np.cumsum(260+190*np.sin(t*5)*np.sin(t*2.2)+30*rng.normal(0,1,len(t)).cumsum()/200)/SR)*np.sin(np.pi*t/1.1)**1.2*(.5+.5*np.sign(np.sin(2*np.pi*(34+18*t)*t)))*.35+mixat(1.1,[(0,.5*sweep(.1,500,240,40)*env(.1,50)),(.95,.6*sweep(.14,160,90,40)*env(.14,30))]),.15,.4),.55))
    st=lambda f,h:filt(nz(.13),120,h)*env(.13,42)*np.minimum(1,T(.13)*240)+.7*sweep(.13,f,f*.6,30)*env(.13,40)
    for i in range(4): save(f'step{i}',norm(st(110+i*9,1400+i*260),.5),48)
    save('blow',norm(filt(nz(1.0),350,2600)*np.sin(np.pi*np.minimum(1,T(1.0)/1.0))**.7*np.exp(-T(1.0)*1.2),.55)); save('cut',norm(np.r_[filt(nz(.5),700,4500)*np.sin(np.pi*T(.5)/.5)*.5,sum(np.sin(2*np.pi*f*T(.5))*env(.5,14)*a for f,a in((2900,.5),(4300,.3)))],.5))
    c=lambda k,v:filt(nz(.10),700*k,4600*k)*env(.10,60)*v; save('applause',norm(rev(mixat(3.4,[(rng.uniform(0,3.1)*1.0,c(rng.uniform(.7,1.3),rng.uniform(.2,1))) for _ in range(230)]),.25,.5)*np.r_[np.linspace(.3,1,int(.4*SR)),np.ones(int(2.2*SR)),np.linspace(1,0,int(3.9*SR)-int(.4*SR)-int(2.2*SR))],.7))
    ch=lambda ns,g=.09,k=4:mixat(1.6+len(ns)*g,[(i*g,sum(np.sin(2*np.pi*440*2**((P(n)-69)/12)*h*T(1.4))*env(1.4,k*h**.6)/h**1.7 for h in(1,2,3))) for i,n in enumerate(ns)])
    save('chime',norm(rev(ch(['D6','Gb6','A6','D7']),.3),.5)); save('star',norm(rev(ch(['A5','D6','E6','Gb6','A6','D7'],.07,5),.4),.5)); save('gift',norm(rev(np.r_[filt(nz(.35),1800,8000)*(.4+.6*rng.random(int(.35*SR)).cumsum()%1)*np.sin(np.pi*T(.35)/.35)*.5,ch(['Gb5','A5','D6','Gb6'],.06,5)],.25),.55)); save('click',norm(sweep(.06,1500,900,50)*env(.06,70),.3),48); save('pop',norm(rev(sweep(.1,700,120,50)*env(.1,40)+.6*filt(nz(.1),900)*env(.1,60),.2,.4),.7),48)
    cr=lambda:mixat(.3,[(rng.uniform(0,.2),filt(nz(.02),1500,7000)*env(.02,150)*rng.uniform(.3,1)) for _ in range(22)]); save('crunch',norm(np.r_[cr(),np.zeros(int(.12*SR)),cr()*.6,np.zeros(int(.1*SR)),cr()*.35],.55)); save('munch',norm(np.concatenate([np.r_[filt(nz(.12),200,1300)*np.sin(np.pi*T(.12)/.12),np.zeros(int(.16*SR))]*v for v in(1,.8,.6)]),.35)); save('drink',norm(mixat(1.4,[(i*.38,sweep(.16,260,520,-0.0+12)*env(.16,18)) for i in range(3)]),.4)); save('plate',norm(rev(sum(np.sin(2*np.pi*f*T(.5))*env(.5,k)*a for f,k,a in((2350,16,.5),(3710,20,.35),(5230,26,.2)))+.2*filt(nz(.5),2000)*env(.5,60),.15,.3),.4))
    b=lambda:sum(np.sin(2*np.pi*f*T(.5))*env(.5,9)*a for f,a in((2637,.5),(5300,.25),(7900,.1))); save('ricksha',norm(mixat(1.1,[(0,b()),(.16,b()),(.42,b())]),.35)); 
    def fw(s): R=np.random.default_rng(s); w=sweep(.9,900,2300,-0+1.2)*np.linspace(0,1,int(.9*SR))*.10*np.sin(np.pi*T(.9)/.9); bm=filt(nz(1.8),30,700)*env(1.8,4.5)*1.2+sweep(1.8,110,38,9)*env(1.8,6); cr=mixat(1.8,[(R.uniform(.12,1.3),filt(nz(.02),2500)*env(.02,180)*R.uniform(.1,.5)) for _ in range(90)]); return norm(rev(np.r_[w,bm+cr],.5,1.2),.8)
    save('firework0',fw(1),80); save('firework1',fw(2),80); save('creak',norm(rev(filt(sum(np.sin(2*np.pi*np.cumsum(f*(1+.05*np.sin(T(1.4)*7)))/SR)*a for f,a in((310,.4),(470,.3),(820,.15)))*np.abs(np.sin(T(1.4)*9))**6*np.sin(np.pi*T(1.4)/1.4),200),.3,.4),.35)); save('whoosh',norm(filt(nz(.7),250,3000)*np.sin(np.pi*T(.7)/.7)**2,.4)); save('sizzle',norm(loopfix(filt(nz(4),2500,9000)*(.5+.5*np.interp(T(4),np.arange(0,4.2,.05),rng.random(84)))),.25),48)
    # ambiences (loops)
    D=12; t=T(D+1); cric=sum(np.sin(2*np.pi*f*t)*np.clip(np.sin(2*np.pi*r*t+p),0,1)**3*(np.sin(2*np.pi*t*q+p)>-.2)*a for f,r,p,q,a in((4300,17,0,.45,.10),(4720,21,2,.31,.07),(3900,14,4,.27,.06))); wind=filt(nz(D+1),60,420)*(.5+.4*np.sin(t*.7)); save('amb_night',norm(loopfix(np.convolve(cric,np.ones(8)/8,'same')+wind*.22),.4),64)
    plates=mixat(D+1,[(rng.uniform(0,D),sum(np.sin(2*np.pi*f*T(.3))*env(.3,22)*a for f,a in((rng.uniform(2100,3300),.5),(rng.uniform(3600,5200),.3)))*rng.uniform(.1,.5)) for _ in range(16)]); save('amb_rest',norm(loopfix(murmur(D+1,18,1)/6+plates*.5+filt(nz(D+1),80,500)*.06),.4),64)
    horn=lambda f,d:filt(np.sign(np.sin(2*np.pi*f*T(d)))+np.sign(np.sin(2*np.pi*f*1.26*T(d))),250,1500)*np.minimum(1,T(d)*30)*np.minimum(1,(d-T(d))*20); street=murmur(D+1,14,2)/6+filt(nz(D+1),40,260)*.5*(.6+.4*np.sin(t*.9))+mixat(D+1,[(2.2,horn(390,.25)*.10),(2.6,horn(390,.18)*.10),(7.7,horn(470,.4)*.07)]+[(x,b()*.16) for x in(4.4,4.6,9.6,9.75,10.0)]); save('amb_street',norm(loopfix(street),.42),64)
    save('amb_fair',norm(loopfix(murmur(D+1,26,3,200,3400)/6+filt(nz(D+1),100,900)*.08+mixat(D+1,[(rng.uniform(0,D),sweep(.35,rng.uniform(700,1000),rng.uniform(1300,1700),-0+4)*np.sin(np.pi*T(.35)/.35)*.05) for _ in range(10)])),.4),64)
if __name__=='__main__':
    if 'sfx' in sys.argv or len(sys.argv)==1: sfx()
    if 'songs' in sys.argv or len(sys.argv)==1: songs()
