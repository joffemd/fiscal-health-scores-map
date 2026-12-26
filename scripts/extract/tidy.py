"""Clean the text of a report before it is read: hidden characters, dot leaders, figures with cents and figures broken by spaces.
Columns keep their positions."""
import re
CENTS=re.compile(r'\d{1,3}(?:,\d{3})+\.\d\d(?!\d)')
def tidy(x):
    x=re.sub(r'[\x00-\x08\x0b\x0e-\x1f]',' ',x)
    x=re.sub(r'(?:\. ?){6,}|…+|-{6,}|_{4,}',lambda m:' '*len(m.group()),x)
    if len(re.findall(r'\d, \d{3}(?!\d)',x))>=150: x=re.sub(r'(?<![\d,])\d{1,3}(?:, ?\d{3})+(?!\d)',lambda m:re.sub(r'\s','',m.group()).rjust(len(m.group())),x)
    if len(CENTS.findall(x))>=60:
        x=CENTS.sub(lambda m:f"{round(float(m.group().replace(',',''))+1e-6):,}".rjust(len(m.group())),x)
        x=re.sub(r'(?<![\d.,])\d{1,3}\.\d\d(?!\d)',lambda m:str(round(float(m.group()))).rjust(len(m.group())),x)
    x='\n'.join(l if len(l)<500 else re.sub(r'\s{40,}',' '*40,l)[:900] for l in x.split('\n'))   # very long lines make the patterns crawl
    if len(re.findall(r'(?<!\d)\d{1,3}(?: ,|, | ?\. ?)\d{3}(?!\d)',x))>=15 and len(re.findall(r'\d\.\d{3}(?!\d)',x))<len(re.findall(r'\d,\d{3}',x))*.5: x=spaced(x)   # figures damaged by text recognition
    return x
def spaced(x):
    """figures broken by spaces in text recognition: '1 ,234 ,567' and '1, 234' become one figure, and so do '27 023 855' and '77 ooo'"""
    x=re.sub(r'(?<=\d[ ,])[oO]{3}(?!\w)','000',x)
    x=re.sub(r'(?:(?<=\s\s)|(?<=[($]))\d{1,3}(?: \d{3})+(?![\d,.])',lambda m:m.group().replace(' ',','),x)
    return re.sub(r'(?<![\d,.])\d{1,3}(?: ?[,.] ?\d{3})+(?![\d,])',lambda m:re.sub(r'\s','',m.group()).replace('.',',').rjust(len(m.group())),x)
