"""Census cartographic county file -> counties.json, already projected so browsers need not do it, with the name each county has on the map.
Run: counties.py cb_2025_us_county_5m.zip 20000 2 counties.json  (file from www2.census.gov/geo/tiger/GENZ2025/shp/)"""
import zipfile,struct,json,gzip,sys,os,csv,io,math,collections as C
W=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[W+'/scripts',W+'/scripts/extract']
import weekly as w
# the same projection as d3.geoAlbersUsa at scale 1, y pointing up
def conic(l0,cx,cy,p0,p1,sc,ox,oy):
    R=math.radians; s0=math.sin(R(p0)); n=(s0+math.sin(R(p1)))/2; c=1+s0*(2*n-s0); r0=math.sqrt(c)/n
    def raw(l,f): q=math.sqrt(c-2*n*math.sin(f))/n; l*=n; return q*math.sin(l),r0-q*math.cos(l)
    a,b=raw(R(cx),R(cy))
    def f(lon,lat): x,y=raw(R((lon+l0+180)%360-180),R(lat)); return (x-a)*sc+ox,(y-b)*sc-oy
    return f
L48=conic(96,-.6,38.7,29.5,45.5,1,0,0); AK=conic(154,-2,58.5,55,65,.35,-.307,.201); HI=conic(157,-3,19.9,8,18,1,-.205,.212)
src,S,TOL,out=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
z=zipfile.ZipFile(src); n=[x for x in z.namelist() if x.endswith('.shp')][0]; b=z.read(n); d=z.read(n[:-4]+'.dbf'); hl,rl=struct.unpack('<HH',d[8:12]); F={}; o=32; p=1
while d[o]!=13: F[d[o:o+11].split(b'\0')[0].decode()]=(p,d[o+16]); p+=d[o+16]; o+=32
g=lambda i,f:d[hl+i*rl+F[f][0]:hl+i*rl+F[f][0]+F[f][1]].decode('utf8','ignore').strip()
area=lambda r:sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(r,r[1:]+r[:1]))/2
G=[]; o=100; i=0
while o<len(b):
    L=struct.unpack('>i',b[o+4:o+8])[0]*2; c=b[o+8:o+8+L]; np,nt=struct.unpack('<ii',c[36:44]); ps=list(struct.unpack(f'<{np}i',c[44:44+4*np]))+[nt]; xy=struct.unpack(f'<{2*nt}d',c[44+4*np:44+4*np+16*nt]); rs=[]; pr={'02':AK,'15':HI}.get(g(i,'GEOID')[:2],L48)
    for j in range(np):
        P=[]
        for k in range(ps[j],ps[j+1]):
            x,y=pr(xy[2*k],xy[2*k+1]); v=(round((max(x,-.425) if pr is AK else x)*S),round(y*S))      # the far Aleutians fall outside the Alaska box
            if not P or P[-1]!=v: P.append(v)
        if len(P)>1 and P[0]==P[-1]: P.pop()
        if len(P)>=3 and area(P): rs.append(P)
    gid=g(i,'GEOID')
    if gid[:2]<'57': G.append([gid,g(i,'NAMELSAD'),rs])
    o+=8+L; i+=1
# arcs: cut at points where more than two lines meet
N=C.defaultdict(set); 
for _,_,rs in G:
    for r in rs:
        for k,v in enumerate(r): N[v]|={r[k-1],r[(k+1)%len(r)]}
use=C.Counter(); J={v for v,s in N.items() if len(s)!=2}
def dp(P):
    if len(P)<3: return P
    keep={0,len(P)-1}; st=[(0,len(P)-1)]
    while st:
        a,c=st.pop(); ax,ay=P[a]; bx,by=P[c]; dx,dy=bx-ax,by-ay; q=math.hypot(dx,dy); m=0; mi=None
        for k in range(a+1,c):
            px,py=P[k][0]-ax,P[k][1]-ay; e=abs(px*dy-py*dx)/q if q else math.hypot(px,py)
            if e>m: m,mi=e,k
        if mi and m>TOL: keep.add(mi); st+=[(a,mi),(mi,c)]
    return [P[k] for k in sorted(keep)]
A=[]; ID={}
def arc(P):
    k=tuple(P)
    if k in ID: return ID[k]
    if k[::-1] in ID: return ~ID[k[::-1]]
    ID[k]=len(A); A.append(dp(P)); return ID[k]
def ring(r):
    c=[k for k,v in enumerate(r) if v in J]
    if not c: m=r.index(min(r)); q=r[m:]+r[:m]; return [arc(q+[q[0]])]
    r=r[c[0]:]+r[:c[0]]; c=[k-c[0] for k in c]+[len(r)]; r=r+[r[0]]; return [arc(r[a:e+1]) for a,e in zip(c,c[1:])]
def pts(ar):
    P=[]
    for a in ar: q=A[a] if a>=0 else A[~a][::-1]; P+=q[:-1]
    return P
geo=[]; lost=[]; small=0
for gid,nm,rs in G:
    O=[]; big=max(abs(area(r)) for r in rs) if rs else 0
    for r in rs:
        if abs(area(r))<min(big,S*S*1.4e-7): small+=1; continue      # islets of under a square mile or so
        a=ring(r); P=pts(a)
        if len(P)<3 or area(P)*area(r)<=0:
            if abs(area(r))<big: small+=1; continue
            lost.append(gid)
        O.append(a)
    geo.append([gid,nm,O])
# names: the Census list of governments gives each county's code; the map's own spelling wins where it is scored
R={r['CENSUS_ID_PID6']:r for r in csv.DictReader(io.TextIOWrapper(gzip.open(w.D('data','census_general_purpose_2026.csv.gz')),encoding='utf8'))}; E=json.load(open(W+'/entities.json',encoding='utf8')); U,_=w.reference(); K={}; un=[]
code=lambda p:R[p]['FIPS_STATE'].zfill(2)+R[p]['FIPS_COUNTY'].zfill(3)
for p,u in U.items():
    if p in R and u['type']=='County': K[code(p)]=u['name']
dup=C.Counter()
# spelled another way, or merged with a city, in the Census list; codes checked below against the outline file's own names
BY={('IN','Marion County'):'18097',('MT','Anaconda-Deer Lodge County'):'30023',('GA','Macon-Bibb County'):'13021',('NM','Doña Ana County'):'35013',('GA','Clarke County'):'13059',('AK','Sitka Borough'):'02220',('AK','Wrangell Borough'):'02275'}
for e in E:
    if e['type']!='County': continue
    h=[u for u in w.find(e['st'],e['name'],e['region']) if u['t']=='1'] or w.find(e['st'],e['name'],e['region'])
    if h and h[0]['pid'] in R: c=code(h[0]['pid']); dup[c]+=1; K[c]=e['name']
    elif (e['st'],e['name']) in BY: c=BY[e['st'],e['name']]; dup[c]+=1; K[c]=e['name']
    else: un.append((e['st'],e['name']))
print('by hand',[(k,[x[1] for x in geo if x[0]==c]) for k,c in BY.items()])
import unicodedata
fo=lambda t:''.join(c for c in unicodedata.normalize('NFD',t) if c.isalpha()).lower()
print('name differs from the outline file',[(x[0],x[1],K[x[0]]) for x in geo if x[0] in dup and fo(x[1])!=fo(K[x[0]])])
have={x[0] for x in geo}; print('scored counties without a code',un); print('code not in the outline file',[(c,K[c]) for c in K if c not in have]); print('two records, one shape',[(c,K[c]) for c,k in dup.items() if k>1]); scored={c for c in dup if c in have}
print('shapes',len(geo),'| scored',len(scored),'| shapes without a county government',sum(x[0] not in K for x in geo),[x[1]+' '+x[0][:2] for x in geo if x[0] not in K][:400:12]); print('small rings dropped',small,'lost',lost,'empty',[x[:2] for x in geo if not x[2]])
used=set()
def flat(x):
    for y in x:
        if isinstance(y,list): flat(y)
        else: used.add(y if y>=0 else ~y)
for x in geo: flat(x[2])
re={a:k for k,a in enumerate(sorted(used))}; mp=lambda x:[mp(y) if isinstance(y,list) else (re[y] if y>=0 else ~re[~y]) for y in x]
arcs=[]
for a in sorted(used):
    P=[(x,-y) for x,y in A[a]]; arcs.append([*P[0]]+[w for p,q in zip(P,P[1:]) for w in(q[0]-p[0],q[1]-p[1])])
# s: units per unit of map scale; a: border lines (start, then steps); c: county code, name, 1 if it has no county government, rings as line numbers (~n is line n backwards)
T={'s':S,'a':arcs,'c':[[c,K.get(c,nm),int(c not in K),mp(po)] for c,nm,po in geo if po]}
j=json.dumps(T,separators=(',',':'),ensure_ascii=False).encode(); open(out,'wb').write(j); print(out,'arcs',len(arcs),'points',sum(map(len,arcs))//2,round(len(j)/1e6,2),'MB,',round(len(gzip.compress(j))/1e6,3),'MB compressed')
