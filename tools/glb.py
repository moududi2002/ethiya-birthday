import numpy as np, json, struct, io
def write_glb(path, meshes, bones=None, parents=None, joints=None, extra_nodes=(), materials=None, images=None):
    """meshes: dict(name,pos,nrm,uv,idx,mat,[jnt,wgt],[morphs {name:(dp,dn)}],[color]) ; joints: world rest pos (identity rest rotation)"""
    B=bytearray(); views=[]; acc=[]
    def view(b,target=None):
        while len(B)%4: B.append(0)
        v={'buffer':0,'byteOffset':len(B),'byteLength':len(b)}
        if target: v['target']=target
        B.extend(b); views.append(v); return len(views)-1
    def ac(a,typ,ct,target=None,mm=False):
        d={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}[ct]
        a=np.ascontiguousarray(a,dtype=d)
        r={'bufferView':view(a.tobytes(),target),'componentType':ct,'count':len(a),'type':typ}
        if mm: r['min']=a.min(0).tolist(); r['max']=a.max(0).tolist()
        acc.append(r); return len(acc)-1
    g={'asset':{'version':'2.0','generator':'ethiya-birthday tools'},'scene':0,'nodes':[],'meshes':[]}
    roots=[]
    if bones:
        for i,n in enumerate(bones):
            p=parents[i]; t=joints[i]-(joints[p] if p>=0 else 0)
            g['nodes'].append({'name':n,'translation':[float(x) for x in t]})
        for i in range(len(bones)):
            ch=[j for j in range(len(bones)) if parents[j]==i]
            if ch: g['nodes'][i]['children']=ch
        roots.append(0)
        ibm=np.tile(np.eye(4),(len(bones),1,1)); ibm[:,:3,3]=-joints
        g['skins']=[{'joints':list(range(len(bones))),'skeleton':0,'inverseBindMatrices':ac(ibm.transpose(0,2,1).reshape(-1,16),'MAT4',5126)}]
    for m in meshes:
        at={'POSITION':ac(m['pos'],'VEC3',5126,34962,True),'NORMAL':ac(m['nrm'],'VEC3',5126,34962)}
        if m.get('uv') is not None: at['TEXCOORD_0']=ac(m['uv'],'VEC2',5126,34962)
        if m.get('uv1') is not None: at['TEXCOORD_1']=ac(m['uv1'],'VEC2',5126,34962)
        if m.get('color') is not None: at['COLOR_0']=ac(m['color'],'VEC3',5126,34962)
        if m.get('jnt') is not None:
            at['JOINTS_0']=ac(m['jnt'],'VEC4',5121,34962); at['WEIGHTS_0']=ac(m['wgt'],'VEC4',5126,34962)
        n=len(m['pos'])
        pr={'attributes':at,'indices':ac(np.asarray(m['idx']).reshape(-1),'SCALAR',5123 if n<65536 else 5125,34963)}
        if m.get('mat') is not None: pr['material']=m['mat']
        me={'name':m['name'],'primitives':[pr]}
        if m.get('morphs'):
            pr['targets']=[]
            for k,(dp,dn) in m['morphs'].items():
                t={'POSITION':ac(dp,'VEC3',5126,None,True)}
                if dn is not None: t['NORMAL']=ac(dn,'VEC3',5126)
                pr['targets'].append(t)
            me['extras']={'targetNames':list(m['morphs'])}
        g['meshes'].append(me)
        nd={'name':m['name'],'mesh':len(g['meshes'])-1}
        if m.get('jnt') is not None: nd['skin']=0
        g['nodes'].append(nd); roots.append(len(g['nodes'])-1)
    if images:
        g['images']=[];g['textures']=[];g['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]
        for im in images:
            f=io.BytesIO(); im.save(f,'WEBP' ,quality=88) if im.mode!='RGBA' else im.save(f,'WEBP',quality=88)
            g['images'].append({'bufferView':view(f.getvalue()),'mimeType':'image/webp'})
            g['textures'].append({'sampler':0,'extensions':{'EXT_texture_webp':{'source':len(g['images'])-1}}})
        g['extensionsUsed']=['EXT_texture_webp']
    if materials: g['materials']=materials
    g['scenes']=[{'nodes':roots}]; g['accessors']=acc; g['bufferViews']=views; 
    while len(B)%4: B.append(0)
    g['buffers']=[{'byteLength':len(B)}]
    j=json.dumps(g,separators=(',',':'),default=float).encode(); j+=b' '*(-len(j)%4)
    with open(path,'wb') as fo:
        fo.write(struct.pack('<III',0x46546C67,2,12+8+len(j)+8+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+B)
