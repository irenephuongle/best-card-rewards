import json, re, datetime, pathlib
import requests
from bs4 import BeautifulSoup
URLS={'flex':'https://creditcards.chase.com/cash-back-credit-cards/freedom/flex','discover':'https://www.discover.com/credit-cards/cash-back/cashback-calendar.html'}
ALIASES={'grocery stores':'groceries','dining':'dining','restaurants':'dining','american red cross':'american red cross','top streaming services':'streaming','select streaming services':'streaming','gas stations':'gas','public transit':'public transit','ev charging':'ev charging','select live entertainment':'live entertainment','live entertainment':'live entertainment','entertainment':'entertainment','utilities':'utilities','home improvement stores':'home improvement','department stores':'department stores','drug stores':'drugstores','drugstores':'drugstores','amazon':'amazon','chase travel':'chase travel'}
MONTHS=r'(JAN(?:UARY)?|APR(?:IL)?|JUL(?:Y)?|OCT(?:OBER)?)\s*(?:to|[-–—])\s*(?:MAR(?:CH)?|JUN(?:E)?|SEP(?:TEMBER)?|DEC(?:EMBER)?)\s*(20\d{2})'
Q={'jan':1,'apr':2,'jul':3,'oct':4}
def parse(html, issuer):
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','sup','noscript']): tag.decompose()
    text=soup.get_text(' ',strip=True)
    if issuer=='flex':
        start=re.search(r'Maximize your spend with\s*rotating',text,re.I)
        if not start: raise ValueError('Missing Chase calendar')
        text=text[start.end():].split('Cash Back Rewards & Benefits')[0]
    else:
        text=' '.join(h.get_text(' ',strip=True) for h in soup.find_all(['h2','h3']))
    dates=list(re.finditer(MONTHS,text,re.I)); out={}
    for i,m in enumerate(dates):
        key=f'{m[2]}-Q{Q[m[1][:3].lower()]}'
        chunk=text[m.end():dates[i+1].start() if i+1<len(dates) else len(text)]
        chunk=re.split(r'Activation period closed|Activate starting|Earn 5%|Cash Back Rewards',chunk,flags=re.I)[0]
        chunk=re.sub(r'\b(?:previous|current|next)\s+quarter\b','',chunk,flags=re.I)
        chunk=re.sub(r'\b(?:Jan|Apr|Jul|Oct)\s*\([^)]*\)\s*[-–]\s*(?:Mar|Jun|Sep|Dec)\s*\([^)]*\)','',chunk,flags=re.I)
        chunk=re.sub(r'\(excluding Walmart.*?Target[^)]*\)', '', chunk, flags=re.I|re.S)
        chunk=re.sub(r'[®™℠*]', '', chunk).strip().lower()
        chunk=re.sub(r'^(?:jan\s*[-–—]\s*mar|apr\s*[-–—]\s*jun|jul\s*[-–—]\s*sep|oct\s*[-–—]\s*dec)\b\s*', '', chunk)
        if 'coming soon' in chunk: continue
        pattern='|'.join(re.escape(a) for a in sorted(ALIASES,key=len,reverse=True))
        found=list(re.finditer(r'\b(?:'+pattern+r')\b',chunk))
        remainder=re.sub(r'\b(?:'+pattern+r')\b','',chunk)
        remainder=re.sub(r'\band\b|[\s,|&.:;–—-]','',remainder)
        if not found or remainder: raise ValueError(f'{key}: unrecognized category text {chunk!r}')
        values=sorted(set(ALIASES[x.group()] for x in found))
        if key in out and out[key]!=values: raise ValueError(f'Conflicting {key}')
        out[key]=values
    if not out: raise ValueError('No published categories parsed')
    return out

def extract(issuer,url):
    import time
    errors=[]
    for attempt in range(2):
        try:
            r=requests.get(url,timeout=30)
            r.raise_for_status()
            return parse(r.text,issuer)
        except Exception as e:
            errors.append(str(e))
            time.sleep(2)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch()
            page=browser.new_page()
            page.goto(url,wait_until='domcontentloaded',timeout=60000)
            page.wait_for_timeout(5000)
            result=parse(page.content(),issuer)
            browser.close()
            return result
    except Exception as e:
        errors.append(str(e))
    raise ValueError(' | '.join(errors))

def main():
    p=pathlib.Path(__file__).with_name('rewards.json')
    data=json.loads(p.read_text())
    today=datetime.date.today()
    current=today.year*4+(today.month-1)//3
    status=data.setdefault('status',{})
    failed=False
    for issuer,url in URLS.items():
        try:
            parsed=extract(issuer,url)
            if not any(int(k[:4])*4+int(k[-1])-1>=current for k in parsed):
                raise ValueError('No current or future quarter')
            data['rotations'][issuer].update(parsed)
            status[issuer]={'checked_on':today.isoformat(),'verified_on':today.isoformat(),'ok':True}
        except Exception as e:
            print(f'{issuer}: {e}',flush=True)
            status[issuer]={**status.get(issuer,{}),'checked_on':today.isoformat(),'ok':False}
            failed=True
    if not failed: data['verified_on']=today.isoformat()
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(p)
    if failed: raise SystemExit(1)
if __name__=='__main__': main()
