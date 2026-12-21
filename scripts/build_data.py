import openpyxl, json, re, csv
import os
wb_path='data/FY2025_Fiscal_Health_Scores.xlsx' if os.path.exists('data/FY2025_Fiscal_Health_Scores.xlsx') else 'out/FY2025_Fiscal_Health_Scores.xlsx'
wb=openpyxl.load_workbook(wb_path,data_only=True)
places={}
for r in csv.DictReader(open('geo/2024_Gaz_place_national.txt'),delimiter='\t'):
    r={k.strip():v.strip() for k,v in r.items()}
    places.setdefault(r['USPS'],[]).append((r['NAME'],float(r['INTPTLAT']),float(r['INTPTLONG'])))
cousubs={}
for r in csv.DictReader(open('geo/2024_Gaz_cousubs_national.txt'),delimiter='\t'):
    r={k.strip():v.strip() for k,v in r.items()}
    cousubs.setdefault(r['USPS'],[]).append((r['NAME'],float(r['INTPTLAT']),float(r['INTPTLONG'])))
counties={}
for r in csv.DictReader(open('geo/2024_Gaz_counties_national.txt'),delimiter='\t'):
    r={k.strip():v.strip() for k,v in r.items()}
    counties[(r['USPS'],r['NAME'].lower())]=(float(r['INTPTLAT']),float(r['INTPTLONG']))
SUF=r' (city|town|village|borough|municipality|CDP|urban county|city and borough|metropolitan government \(balance\)|city \(balance\)|consolidated government \(balance\)|unified government \(balance\)|metro government \(balance\))$'
ALIAS={('HI','City and County of Honolulu'):'Urban Honolulu',('KY','Lexington-Fayette Urban County'):'Lexington-Fayette',('CA','Paradise Of'):'Paradise',('CA','Cathedral'):'Cathedral City',('CA','Saint Helena'):'St. Helena',('IN','Indianapolis'):'Indianapolis',('NV','Carson City'):'Carson City',('TN','Mt. Juliet'):'Mount Juliet',('NY','Saint Lawrence County'):'St. Lawrence County',('IL','La Salle County'):'LaSalle County',('NY','DeWitt'):'De Witt',('IL','Saint Charles'):'St. Charles',('FL','Saint Cloud'):'St. Cloud',('MI','Grosse Pointe Shores'):'Village of Grosse Pointe Shores',('MI','Saint Ignace'):'St. Ignace',('MI','Saint Charles'):'St. Charles',('MI','Saint Clair Shores'):'St. Clair Shores',('MI','Saint Clair County'):'St. Clair County',('MI','Saint Joseph'):'St. Joseph',('MI','Mt. Pleasant'):'Mount Pleasant',('MI','Saint Johns'):'St. Johns',('MI','Saint Clair'):'St. Clair',('MN','Saint Louis County'):'St. Louis County',('WI','Saint Croix County'):'St. Croix County',('MI','Mt. Morris'):'Mount Morris',('MI','Saint Joseph County'):'St. Joseph County',('MN','South Saint Paul'):'South St. Paul',('MN','Saint Cloud'):'St. Cloud',('MN','West Saint Paul'):'West St. Paul',('MO','Saint Joseph'):'St. Joseph',('SC','Saint George'):'St. George',('MO','Saint Louis County'):'St. Louis County',('MO','Saint Charles County'):'St. Charles County',('VA','Saint Paul'):'St. Paul',('AL','Saint Clair County'):'St. Clair County',('MO','Saint Peters'):'St. Peters',('LA','Saint Martinville'):'St. Martinville',('MO','Saint Charles'):'St. Charles',('LA','Saint Francisville'):'St. Francisville',('LA','Saint Martin Parish'):'St. Martin Parish'}
def geo(st,name):
    if name.endswith(' County') or name.endswith(' Parish'):
        c=counties.get((st,ALIAS.get((st,name),name).lower()))
        if c: return c
    n=ALIAS.get((st,name),name)
    cands=[(p,la,lo) for p,la,lo in places.get(st,[]) if re.sub(SUF,'',p).lower()==n.lower()]
    if not cands: cands=[(p,la,lo) for p,la,lo in places.get(st,[]) if p.lower().startswith(n.lower()+' ') or p.lower().startswith(n.lower()+'-')]
    pri=['city','town','village','borough','urban county','balance','CDP']
    cands.sort(key=lambda c:next((i for i,s in enumerate(pri) if s in c[0]),9))
    if not cands:
        cands=[(p,la,lo) for p,la,lo in cousubs.get(st,[]) if re.sub(r' (town|city|township|plantation)$','',p).lower()==n.lower()]
    return (cands[0][1],cands[0][2]) if cands else None
def rows(sheet,hdr=4):
    ws=wb[sheet]; H=[c.value for c in ws[hdr]]
    for r in ws.iter_rows(min_row=hdr+1,values_only=True):
        if r[0] is None or r[H.index('SCORE')] is None: continue
        yield dict(zip(H,r))
ST={}
POP={}
for r in csv.DictReader(open('geo/sub-est2024.csv',encoding='latin-1')):
    if r['SUMLEV'] not in ('162','061','050','170','172'): continue
    POP.setdefault((r['STNAME'],r['SUMLEV'][:2]),{})[r['NAME'].lower()]=int(r['POPESTIMATE2024'])
STN={r['USPS']:None for r in []}
import us_states
def cpop(st,name,etype):
    sn=us_states.NAME[st]
    if etype=='County':
        d=POP.get((sn,'05'),{}); return d.get(name.lower()) or d.get(name.lower().replace(' county',' parish'))
    n=ALIAS.get((st,name),name).lower()
    best=None
    for lev in ('16','17','06'):
        d=POP.get((sn,lev),{})
        for k,v in d.items():
            base=re.sub(r' (city|town|village|borough|municipality|township|plantation|urban county|metropolitan government \(balance\)|city \(balance\)|consolidated government \(balance\)|unified government \(balance\)|metro government \(balance\)|city and borough|charter township)$','',k)
            base=re.sub(r' \(balance\)$','',base)
            if base==n or k==n: best=max(best or 0,v)
        if best: return best
    return None
popmiss=[]
# December 21, 2026 recheck: status per entity from the Audit sheet
AUD={}
if 'Audit' in wb.sheetnames:
    for r in wb['Audit'].iter_rows(min_row=5,values_only=True):
        if r[0]: AUD[(r[0],r[1],r[2])]=(r[4],r[5] or '',r[6] or '')
SMP={'California':['California'],'Large cities':['National Sample'],'Smaller cities':['Smaller Cities Sample'],'CSV additions':['Additional Entities','LTL Extracted'],'FY2025 ACFR additions':['FY2025 New Entities']}
def recheck(sample,st,name):
    for s in SMP.get(sample,[]):
        if (st,name,s) in AUD:
            stt,f,det=AUD[(st,name,s)]
            return {'Confirmed':'Rechecked Dec. 21, 2026: all figures matched a second, independent automated reading of the ACFR.','Corrected':f'Rechecked Dec. 21, 2026 against the ACFR; corrected: {f}.','Corrected in part':f'Rechecked Dec. 21, 2026 against the ACFR; corrected: {f}. {det}.','Partly confirmed':f'Rechecked Dec. 21, 2026 against the ACFR; other figures matched. {det}.','Not rechecked':'Not covered by the Dec. 21, 2026 recheck.'}.get(stt,'')
    return ''
out=[]; miss=[]
def add(d,sample,st,name,etype,notes,pages):
    g=geo(st,name)
    if not g: miss.append((sample,st,name)); return
    notes=((notes or '')+' '+recheck(sample,st,name)).strip()
    num=lambda k:(float(d[k]) if d.get(k) is not None else None)
    pop=d.get('Population') or cpop(st,name,etype)
    if not pop: popmiss.append((sample,st,name))
    cat='County' if etype=='County' else ('Big City' if (pop or 0)>=100000 or (not pop and sample=='Large cities') else 'Small City')
    out.append({'id':len(out),'sample':sample,'cat':cat,'pop':int(pop) if pop else None,'st':st,'name':name,'type':etype,'region':d.get('Employment region') or d.get('County (employment region)'),
      'fye':d['Fiscal year end'],'months':d['Change months'],'lat':round(g[0],4),'lon':round(g[1],4),
      'inp':{k:num(k) for k in ['Unrestricted net position','Gov-wide expenses','Gov-wide revenues','Total long-term liabilities','GF expenditures','GF assigned','GF unassigned','ZHVI start','ZHVI end','Employment start','Employment end']},
      'ratio':[num('UNP / expenses'),num('LT liabilities / revenues'),num('GF (assigned+unassigned) / GF exp.'),num('Home value change'),num('Employment change')],
      'pts':[num('UNP pts (20)'),num('Debt pts (30)'),num('GF pts (30)'),num('Home value pts (10)'),num('Employment pts (10)')],
      'score':round(float(d['SCORE']),1),'notes':notes,'pages':pages})
for d in rows('California'):
    add(d,'California',"CA",d['Entity'],'County' if d['Type']=='County' else 'City',d.get('Data status') and f"Data status: {d['Data status']}. Source: {d['Financial data source']}.",None)
for sheet,lab in [('National Sample','Large cities'),('Smaller Cities Sample','Smaller cities')]:
    for d in rows(sheet):
        add(d,lab,d['State'],d['Entity'],'County' if 'County' in d['Entity'] else 'City',d['Extraction notes'],d['ACFR pages used'])
for d in rows('Additional Entities'):
    nt='Financial inputs from fiscal-health-inputs.csv'+(f" (listed there as {d['Entity name in CSV']})" if d.get('Entity name in CSV') else '')+'. '+(d.get('CSV notes') or '')
    add(d,'CSV additions',d['State'],d['Entity'],d['Type'],nt.strip(),('Source document: '+d['Revenue source document']) if d.get('Revenue source document') else None)
for d in rows('LTL Extracted'):
    nt=('Financial inputs from fiscal-health-inputs.csv'+(f" (listed there as {d['Entity name in CSV']})" if d.get('Entity name in CSV') else '')+
        f". The CSV lacked long-term liabilities, so they were extracted by script from the ACFR: total liabilities of {d['Total liabilities (SNP)']:,.0f} less short-term payables of {d['Short-term payables subtracted']:,.0f}. Not individually reviewed.")
    add(d,'CSV additions',d['State'],d['Entity'],d['Type'],nt,f"ACFR: {d['ACFR (archive copy)']} (Statement of Net Position on PDF page {d['SNP page in PDF']})")
if 'FY2025 New Entities' in wb.sheetnames:
    for d in rows('FY2025 New Entities'):
        ltl_m=d.get('LTL method') or ''
        if ltl_m=='rule6_components':
            ltl_desc=(f"Long-term liabilities summed from primary government components (incl. current portions): "
                      f"bonds ${d['LTL: Bonds']:,.0f}, loans/notes ${d['LTL: Loans & notes']:,.0f}, "
                      f"leases/SBITAs ${d['LTL: Leases & SBITAs']:,.0f}, comp. absences ${d['LTL: Comp. absences']:,.0f}, "
                      f"net pension ${d['LTL: Net pension']:,.0f}, OPEB ${d['LTL: OPEB']:,.0f}.")
        elif ltl_m=='snp_line_items_recheck':
            ltl_desc="Long-term liabilities taken from the long-term lines of the Statement of Net Position."
        elif ltl_m=='manual_review':
            ltl_desc="Long-term liabilities (bonds, loans/notes, leases/SBITAs, net/total pension liability, OPEB and compensated absences, including current portions; primary government total) read from the Statement of Net Position and/or the long-term liabilities note during review."
        else:
            ltl_desc=f"Long-term liabilities extracted from Statement of Net Position unsplit long-term liabilities plus SNP-reported pension/OPEB/debt lines ({ltl_m})."
        nt=f"Extracted by script from FY2025 ACFR ({d['Source ACFR file']}). {ltl_desc} Not individually reviewed."
        hv=(d.get('Home value source') or '').strip()
        if hv.startswith('Own ZHVI series'):
            rest=hv[len('Own ZHVI series'):].lstrip('. ').strip()
            if rest: nt+=f" {rest}"
        elif hv:
            nt+=f" Home value source: {hv}."
        add(d,'FY2025 ACFR additions',d['State'],d['Entity'],d['Type'],nt,d.get('ACFR pages used'))
p=wb['Parameters']
params=[{'metric':p.cell(r,1).value,'w':p.cell(r,2).value,'min':p.cell(r,3).value,'max':p.cell(r,4).value} for r in range(4,9)]
with open('entities.json','w') as f:
    f.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in out)+'\n]\n')
print(len(out),'miss',miss,'popmiss',popmiss)
import collections;print(collections.Counter(e['cat'] for e in out))
