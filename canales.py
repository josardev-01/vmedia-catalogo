"""RSS Atom + Media RSS. Solo se distribuyen identificadores públicos."""
import concurrent.futures as cf
import json,re,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from cinema import normalize

CHANNELS=['UCH6uKFPQcZLihwbnzxnw1dA','UCQJZ7iNyu1wBhwmkfB9lS5g',
 'UCLIPxE1nQC-mv3Mx3HusUoA','UCT8sz3CH4eJV43v9u93qXag',
 'UCNkmhE-0pWQN4Qe-ro4XuzQ','UCjxAHjQDfdtcD6AYOrQ6quQ',
 'UCa4IqGrq9TuFbUBdNpxHeKw','UCZ1SEglncZ8j3v7gygwH_gg','UCCncXpJXNt0rrR_mXNBhulQ']
def get(url):
    with urlopen(url,timeout=12) as r:
        b=r.read(1500001)
        if len(b)>1500000 or b'<!DOCTYPE' in b: raise ValueError()
        return b

def entries(ch):
    doc=ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?channel_id='+ch))
    author=doc.findtext('{*}title','')
    rows=[]
    for e in doc.findall('{*}entry'):
        vid=e.findtext('{*}videoId','')
        title=e.findtext('{*}title','')
        if e.findtext('{*}channelId')!=ch or not re.fullmatch('[a-zA-Z0-9_-]{11}',vid):continue
        norm=normalize(title)
        if re.search(r'\b(trailer|teaser|shorts?|escena|parte|episodio|capitulo|t\d+|documental|resumen|serie|castellano|subtitulad\w*|clip|avance|concierto|temporada)\b',norm):continue
        if not re.search(r'\b(pelicula completa|pelicula de|pelicula en|full movie|film completo)\b',norm):continue
        name=re.split(r'\s*[|•]|\s+[-–—]\s+',title)[0].strip()
        if not name or normalize(name).startswith('pelicula'):name=title
        rows.append(dict(video=vid,title=title,name=name,channel=author,latino='latino' in norm,published=e.findtext('{*}published','')))
    print(author,len(rows),flush=True)
    return rows

def check(x):
    try:
        obj=json.loads(get('https://www.youtube.com/oembed?'+urlencode(dict(url='https://www.youtube.com/watch?v='+x['video'],format='json'))))
        return obj['title']==x['title']
    except Exception:return False

if __name__=='__main__':
    p=Path('canales.json')
    old=json.loads(p.read_bytes()) if p.exists() else []
    known={x['video']:x for x in old}
    with cf.ThreadPoolExecutor(4) as pool:
        jobs=[pool.submit(entries,ch) for ch in CHANNELS]
        candidates={}
        for j in jobs:
            try:candidates.update({x['video']:x for x in j.result()})
            except Exception as exc:print('RSS',str(exc)[:80])
        fresh=[x for k,x in candidates.items() if k not in known]
        for x,ok in zip(fresh,pool.map(check,fresh)):
            if ok:known[x['video']]=x
    if not known:raise RuntimeError('Sin videos')
    rows=sorted(known.values(),key=lambda x:(x['latino'],x['published']),reverse=True)[:500]
    print('Candidatos',len(rows))
    p.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
