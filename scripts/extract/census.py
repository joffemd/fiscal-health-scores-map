"""Match government names to the Census Bureau 2026 Government Units list (General Purpose tab)."""
import re,json,csv,gzip,os,collections as C
REPO=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')+'/'
g=list(csv.DictReader(gzip.open(REPO+'data/census_general_purpose_2026.csv.gz','rt')))
STN={'AL':'alabama','AK':'alaska','AZ':'arizona','AR':'arkansas','CA':'california','CO':'colorado','CT':'connecticut','DE':'delaware','FL':'florida','GA':'georgia','HI':'hawaii','ID':'idaho','IL':'illinois','IN':'indiana','IA':'iowa','KS':'kansas','KY':'kentucky','LA':'louisiana','ME':'maine','MD':'maryland','MA':'massachusetts','MI':'michigan','MN':'minnesota','MS':'mississippi','MO':'missouri','MT':'montana','NE':'nebraska','NV':'nevada','NH':'new hampshire','NJ':'new jersey','NM':'new mexico','NY':'new york','NC':'north carolina','ND':'north dakota','OH':'ohio','OK':'oklahoma','OR':'oregon','PA':'pennsylvania','RI':'rhode island','SC':'south carolina','SD':'south dakota','TN':'tennessee','TX':'texas','UT':'utah','VT':'vermont','VA':'virginia','WA':'washington','WV':'west virginia','WI':'wisconsin','WY':'wyoming','DC':'district of columbia'}
def nz(s):
    s=s.lower().replace('&',' and '); s=re.sub(r"['’`.]",'',s); s=re.sub(r'\bsaint\b','st',s); s=re.sub(r'\bsainte\b','ste',s); s=re.sub(r'\bmount\b','mt',s); s=re.sub(r'\bfort\b','ft',s); return re.sub(r'[^a-z0-9]','',s)
U=[]
for r in g:
    n=r['UNIT_NAME']; m=re.match(r'^(.*?) OF (.+)$',n); kind,b=(m.group(1),m.group(2)) if m else ('',n)
    U.append(dict(pid=r['CENSUS_ID_PID6'],st=r['STATE'],kind=kind,base=b,t=r['UNIT_TYPE'][0],cty=r['COUNTY_AREA_NAME'],pop=int(str(r['POPULATION']).replace(',','')) if r['POPULATION'] else None,act=r['ACTIVE'],yr=r['POPULATION_SOURCE_YEAR'],fc=str(r['FIPS_STATE'])+str(r['FIPS_COUNTY'])))
BY=C.defaultdict(list)
for u in U:
    k=nz(u['base']); BY[(u['st'],k,u['t'])].append(u)
    k2=nz(re.sub(r'\s+(CITY|TOWN|VILLAGE|BOROUGH|TOWNSHIP)$','',u['base'],flags=re.I))
    if k2!=k: BY[(u['st'],k2,u['t']+'x')].append(u)
# file names that differ from the Census name: combined city-county governments and odd spellings
ALIAS=[('GA',r'athens.*clarke','ATHENS-CLARKE COUNTY'),('KS',r'wyandotte county and kansas','WYANDOTTE COUNTY AND KANSAS CITY'),('KY',r'louisville.*jefferson','LOUISVILLE-JEFFERSON COUNTY'),
 ('HI',r'honolulu','HONOLULU'),('LA',r'east baton rouge|^baton rouge','BATON ROUGE-EAST BATON ROUGE'),('LA',r'lafayette.*(consolidated|city-parish)|city-parish of lafayette','LAFAYETTE'),('LA',r'terrebonne','TERREBONNE'),
 ('TN',r'lynchburg.*moore|^moore county','LYNCHBURG-MOORE COUNTY'),('TN',r'nashville','NASHVILLE-DAVIDSON COUNTY'),('TN',r'hartsville|trousdale','HARTSVILLE-TROUSDALE COUNTY'),('MT',r'butte.*silver','BUTTE-SILVER BOW'),
 ('CO',r'county of broomfield','BROOMFIELD'),('CO',r'county of denver','DENVER'),('CO',r'^creede','CITY OF CREEDE'),('CO',r'^ca.on city','CANON'),('NC',r'cajahs? mountain','CAJAH MOUNTAIN'),('MI',r'grosse pointe shores','VILLAGE OF GROSSE POINTE SHORES'),
 ('FL',r'^islamorada','ISLAMORADA'),('IL',r'city of galesburg township','GALESBURG CITY')]
def find(st,name,county=None,want=None):
    """returns list of census units. want: 'c' county, 'm' municipality, 't' township"""
    n=re.sub(r'^the (city|town|village) of ','',name.strip(),flags=re.I); n=re.sub(r'\s+(plt|plantation)$','',n,flags=re.I) if st=='ME' else n
    for q,rx,base in ALIAS:
        if q==st and re.search(rx,n,re.I): return [u for u in U if u['st']==st and u['base']==base]
    n=re.sub(r'\b(consolidated government|unified government|metropolitan government|metro government|urban county government|urban county)\b','',n,flags=re.I).strip(' ,-')
    cty=re.search(r'\b(county|parish|borough)\b',n,re.I) if (re.search(r'\b(county|parish)\b',n,re.I) or st=='AK') else None
    tw=re.search(r'\b(charter\s+)?(township|twp)\b',n,re.I)
    b=nz(re.sub(r'\b(county|parish|(charter )?township|twp)\b','',n,flags=re.I) if cty or tw else n)
    b2=nz(re.sub(r'\s+(city|town|village|borough)$','',n,flags=re.I))
    out=[]
    if cty: out=BY.get((st,b,'1'),[]) or BY.get((st,nz(re.sub('borough','',n,flags=re.I)),'1'),[])
    elif tw: out=BY.get((st,b,'3'),[])
    else:
        for t in ('2','2x','3','3x'):
            for q in (b,b2):
                out=BY.get((st,q,t),[])
                if out: break
            if out: break
        if not out: out=BY.get((st,b,'1'),[]) if want!='m' else []
    if county and len(out)>1:
        c=nz(re.sub(r'\b(county|parish)\b','',county,flags=re.I)); z=[u for u in out if nz(u['cty'])==c]; out=z or out
    return out
