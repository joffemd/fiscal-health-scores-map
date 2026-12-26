"""Decide which Census government a report belongs to, and read back the statement of activities check."""
from census import *
UP={u['pid']:u for u in U}
def ident(r):
    cov=r.get('cov','') or ''; st=r['st']; stc=dict(r.get('stc') or []); top=max(stc,key=stc.get) if stc else st
    if st=='WV' and 'WV' in stc: top='WV'
    if st=='VA' and stc.get('WV',0)>.6*stc.get('VA',1): top='WV'
    if stc.get(st,0)<.5*stc.get(top,0): return None,'state '+top
    cty=[c for c,n in (r.get('cty') or []) if c not in('the','general','of','this','each','our','such','a') ]
    us=[UP[p] for p in r['p']]
    if not us:
        for m in re.finditer(r"(charter township|township|city|town|village|county|parish|borough)\s+of\s+([A-Z][\w.'’\- ]{2,28}?)(?=,|\s{2,}|\s+(?:[A-Z][a-z]+ County|County|Michigan|Illinois|Florida|Texas|Annual|ANNUAL|Financial|FINANCIAL|Table|Audit|Year|For|FOR|Basic|BASIC)|$)",cov,re.I):
            k,n=m.group(1).lower(),m.group(2).strip(); z=find(st,n+(' township' if 'township' in k else ' county' if k in('county','parish') else ''))
            if z: us=z; break
        if not us:
            m=re.search(r"([A-Z][\w.'’\- ]{2,25}?),?\s+(township|county|parish)\b",cov,re.I)
            if m: us=find(st,m.group(1).strip().split('  ')[-1]+' '+m.group(2))
        if not us: return None,'name'
    if len(us)>1:
        for c in cty:
            z=[u for u in us if nz(u['cty'])==nz(c)]
            if z: us=z; break
        else: return None,'county?'
    if len(us)>1:
        tw=r.get('tw') or [0]*5; kind={'CITY':tw[2],'VILLAGE':tw[1],'TOWN':tw[3],'TOWNSHIP':tw[0],'CHARTER TOWNSHIP':tw[0]}; us=sorted(us,key=lambda u:-kind.get(u['kind'],0))
    u=us[0]
    lows=re.sub(r'[^a-z]','',cov.lower().replace('saint','st')); b=re.sub(r'[^a-z]','',u['base'].lower().replace('saint','st'))
    # township file vs city
    if u['t']=='2' and (r.get('tw') or [0])[0]>10*max(1,(r['tw'][2]+r['tw'][1]+r['tw'][3])):
        z=[x for x in U if x['st']==st and x['t']=='3' and nz(x['base'])==nz(u['base']) and (not cty or nz(x['cty']) in [nz(c) for c in cty])]
        if z: u=z[0]
    # town file vs the village or city of the same name, and the reverse
    q=lambda *w: any(k+'of'+b in lows for k in w); other=None
    if u['t']=='2' and u['kind']!='TOWN' and q('town') and not q('village','city','borough'): other='3'
    if u['t']=='3' and q('village','city') and not q('town','township'): other='2'
    if other:
        z=[x for x in U if x['st']==st and x['t']==other and nz(x['base'])==nz(u['base'])]; c=[x for x in z if nz(x['cty']) in [nz(c) for c in cty] or nz(x['cty'])==nz(u['cty'])]; z=c or z
        if len(z)==1: u=z[0]
        elif z: return None,'a town and a village share this name'
    # county report filed under the name of a township or city in it
    if u['t']!='1' and (b+'county' in lows[:120] or 'countyof'+b in lows[:120]) and not re.search('(city|town|village|borough|township)of'+b+'|'+b+'(charter)?(township|city|town|village)',lows):
        z=[x for x in U if x['st']==st and x['t']=='1' and nz(x['base'])==nz(u['base'])]
        if len(z)==1: u=z[0]
    return u,'ok' if b in lows else 'nocover'
def altok(r):
    a=r.get('alt'); 
    if not a or not a.get('be') or not a.get('en'): return None
    ch,be,en=a['ch'],a['be'],a['en']; k=a['k']
    for s in range(0,3):
        if k<len(ch) and k+s<len(be) and k+s<len(en) and abs(be[k+s]+ch[k]-en[k+s])<=2 and ch[k]:
            g,b,t=a.get('g'),a.get('b'),a.get('t'); ex=abs(g[0])+(abs(b[0]) if b else 0) if g else abs(t[0])
            if k==2 and not b: 
                if t and abs(t[0])>ex: ex=abs(t[0])
                else: return None
            if t and g and not b and abs(t[0])>ex*1.0001 and k!=2 : return None
            return ex,ch[k]
    return None
