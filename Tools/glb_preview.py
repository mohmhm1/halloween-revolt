import json,struct,io,numpy as np
from PIL import Image
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; t={5125:'<u4',5126:'<f4',5123:'<u2'}[a['componentType']]
        r=np.frombuffer(B,t,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)); return r.reshape(-1,k) if k>1 else r
    im=[]
    for i in j.get('images',[]):
        v=j['bufferViews'][i['bufferView']]; o=v.get('byteOffset',0); im.append(Image.open(io.BytesIO(B[o:o+v['byteLength']])).convert('RGB'))
    pr=j['meshes'][0]['primitives'][0]; A=pr['attributes']
    return j,acc(A['POSITION']).astype('f8'),acc(A['TEXCOORD_0']).astype('f8'),acc(pr['indices']).reshape(-1,3).astype('i8'),im
def render(P,U,F,tex,right,up,size=700,span=None,mid=None,unreal=False):
    """splat dense points per triangle"""
    right=np.array(right,float);up=np.array(up,float);fw=np.cross(right,up)*(-1 if unreal else 1)  # Unreal's directions are left-handed
    rng=np.random.default_rng(0);n=14;w=rng.dirichlet([1,1,1],n)
    pts=np.concatenate([(P[F]*x[None,:,None]).sum(1) for x in w]);uv=np.concatenate([(U[F]*x[None,:,None]).sum(1) for x in w])
    N=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12;N=np.tile(N,(n,1))
    T=np.asarray(tex);h,wd=T.shape[:2];c=T[np.clip((uv[:,1]%1*h).astype(int),0,h-1),np.clip((uv[:,0]%1*wd).astype(int),0,wd-1)]/255.
    c=np.clip(c*(.55+.6*np.clip(N@(fw*.8+up*.5),0,1))[:,None]*1.3,0,1)
    mid=(P.min(0)+P.max(0))/2 if mid is None else mid;span=(P.max(0)-P.min(0)).max()*1.04 if span is None else span
    x=((pts-mid)@right/span+.5)*size;y=(.5-(pts-mid)@up/span)*size;d=(pts-mid)@fw
    o=np.argsort(d);img=np.full((size,size,3),.85);xi=x.astype(int);yi=y.astype(int);ok=(xi>=0)&(xi<size)&(yi>=0)&(yi<size);o=o[ok[o]];img[yi[o],xi[o]]=c[o]
    return Image.fromarray((img*255).astype('u1'))
