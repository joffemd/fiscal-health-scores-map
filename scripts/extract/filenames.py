"""Read a government name out of an ACFR file name; BAD marks special-purpose units."""
from census import *
from fy import Y
BAD=re.compile(r'\b(health|district|psd|schools?|library|authority|airport|transit|housing|sanitary|sanitation|water|fire|council of|corporation for|board of ed|office of education|community college|college|association|cooperative|agency|sheriff|clerk|assessor|center|economic|partnership|foundation|emergency|trust|soil|regional|planning commission|mental|retirement|circuit|court|cemetery|academy|utilit|power|hospital|constable|mosquito|museum|drain|electric|sewer|port of|univers|head start|industrial|bridge|expressway|visitors|tourism|consortium|road commission|police jury association|communications|mhmr|disabilities|marshal|coroner|sewage|recreation|parks|wastewater|commission on|workforce|tax collector|medical|irrigation|levee|dispatch|911|e911|jail|landfill|solid waste|development|redevelopment|harbor|cra|fair|nursing|probation|zoo|board of health|water works|waterworks|gas|tribe|community unit|charter school)\b',re.I)
def clean(f):
    st=f[:2]; n=f[3:]; n=re.sub(r'\.pdf$','',n,flags=re.I); n=re.sub(r'\s*\([^)]*\)\s*$','',n); n=re.sub(r'\s*'+Y+r'\s*$','',n); 
    m=re.search(r'\(([^)]*)\)',n); cty='county' if m and 'county' in m.group(1).lower() else ''
    n=re.sub(r'\([^)]*\)','',n); n=re.sub(r'\s+'+Y+r'\b.*$','',n)
    s=STN[st] if st in STN else ''
    n=re.sub(r',\s*'+st+r'\s+(?=county\b)',' ',n,flags=re.I); n=re.sub(r',\s*'+st+r'\.?\s*$','',n,flags=re.I); n=re.sub(r'\bcounty\s+'+st+r'$','County',n,flags=re.I); n=re.sub(r'^state of new mexico\s+','',n,flags=re.I)
    n=re.sub(r',?\s+(state of\s+)?'+s+r'\b(?=\s*(county|$))',' ',n,flags=re.I) if s else n
    n=re.sub(r',?\s*'+s+r'\s*,?\s*(?=county\b)',' ',n,flags=re.I) if s else n
    n=re.sub(r'\b(board of (county )?commissioners?|commissioners? court|county commission|commission|city hall|town hall|municipal building|(?:county )?adminstration|auditor|secretary|courthouse|village hall|government|govt|county audit|fiscal court|police jury|board of supervisors|inc|incorporated|the)\b\.?$',lambda m:'county' if 'county commission' in m.group(0).lower() else '',n.strip(),flags=re.I)
    n=re.sub(r'\bcounty\s+county\b','county',n,flags=re.I)
    n=re.sub(r'^(incorporated )?(city|town|village|borough|township|charter township|county|parish|municipality) of (the )?(.+)$',lambda m:m.group(4)+(' '+m.group(2) if m.group(2).lower() in('county','parish','township','charter township') else ''),n.strip(),flags=re.I)
    n=re.sub(r'\s+(city|town|village|borough|township|charter township|county|parish)\s+of$',lambda m:' '+m.group(1) if m.group(1).lower() in('county','parish','township','charter township') else '',n.strip(),flags=re.I)
    n=re.sub(r'\s*,\s*$','',n)
    return st,(n+' '+cty).strip()
def special(f):
    """True if a file name belongs to a special-purpose unit. A name on the Census list is a real government, whatever words it has:
    Winthrop Harbor, State Center and Fair Lawn were skipped until January 1, 2027."""
    if not BAD.search(f[3:]): return False
    st,n=clean(f); return not find(st,n)
