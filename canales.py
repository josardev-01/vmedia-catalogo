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
FILMELIER='UCgb9jxqqbAIeQ2XJa7L2JsA'
ADRENALINA='UCzmWjMOI7_ycJ3JFAXSrM7A'
MEXICO='UCVfDJV9G7Rbfo7dJRIKKanw'
PELICULAT='UCJY7JmHLBUe5Ky9D1y1oDuw'
TODO='UCNaBqvbgUDVSP3TLLolknwg'
CHANNELS.extend([FILMELIER,ADRENALINA,MEXICO,PELICULAT,TODO,'UCBAUv-QdqJBgDRVLdQljxlg'])
CHANNELS.extend(["UCL8GTtYrEmGpBc2W3P-w4Ig","UC4kR3HCF98GPTQmH60CXwDA","UCJB6rdSAggdYuiUENrAzvAQ","UCc4YMVGu3MygxfS74Jo9hhw"])
EXTRA72=('UCxdD-ckuUp3VieB7UgGuw6w','UCzuNwoTQ-JO6mvjR2HruIxA')
CHANNELS.extend(EXTRA72)
# Año de la película, nunca fecha de publicación del canal.
YEARS={'TiPbWrTWX28':2022,'i26CpF7Cxek':2021,'ziNRJJf9Shk':2023,
       'osdGQmwA4sA':2023,'9Qy0q75zUfI':2022,'suA5f310ivk':2021,
       'qu3UDbJqHCI':2022,'0Oxsep43j4s':2023,'62SkNoxHqpI':2024,
       'bWP4Mo6rWWA':2023,'cJUN6vtF0Jw':2024,'JC4ETlTpXKw':2020,'4ZvNTMomDZM':2023}
YEARS.update({'xBX44Gx5-qg':2023,'ePE6DdMK5ek':2022,'ipLAWd0cmO8':2022,
              'yitVEn3ohus':2020,'04T9upDkAmA':2022})

# El reproductor integrado rechazó estas versiones en Android.
EXCLUDED=['2mIbdsS4zhc']
YEARS.update({'7ajmQl1ShFA':2023,'ZqZJnV3znrQ':2021,'wWZMoV7ochQ':2021,
              'e4QCpQWpJsE':2021,'xpmgDJ9wL_A':2021,'xwKe7eI646Q':2018,
              'rPOc5Q4ZlHI':2013,'d93JDigyhYw':2023,'V8jHepBPfGM':2020,
              'ZLO7TxlvLzE':2015,'1kGZUHwdtUg':2018})

YEARS.update({'96tgd33_cGU':2019,'_fOYtmgMw7o':2024})

def enrich(x):
    if x['video']=='96tgd33_cGU':x['name']='El fanático'
    if x['video'] in YEARS:x['year']=YEARS[x['video']]
    if re.search(r'\blatino\b',normalize(x['title'])):
        x['audioBasis']='Latino anunciado en el título del canal. Pista sin verificar.'
    elif x['latino']:
        x['audioBasis']='Latino estimado por procedencia. Pista sin verificar.'
    else:
        x['audioBasis']='Español sin variante regional confirmada.'
    return x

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
        if vid in EXCLUDED:continue
        if ch in EXTRA72 and vid in ('dVkwhK1dqi0','mDiYW6R_Mz4'):continue
        norm=normalize(title)
        if re.search(r'\b(trailer|teaser|shorts?|escena|parte|episodio|capitulo|t\d+|documental|resumen|serie|castellano|subtitulad\w*|clip|avance|concierto|temporada)\b',norm):continue
        if re.search(r'\b(en vivo|24 horas|directo|maraton|spot|teaser|escenas|avance|short|series)\b',norm):continue
        if not re.search(r'\b(pelicula ranchera completa|pelicula completa|pelicula de|pelicula en|full movie|film completo)\b',norm):continue
        clean=re.sub(r'^Estreno 20[0-9]{2} - ','',title,flags=re.I)
        name=re.split(r'\s*[|•]|\s+[-–—]\s+',clean)[0].strip()
        if not name or normalize(name).startswith('pelicula'):name=title
        desc=e.findtext('{*}group/{*}description','')
        if ch==PELICULAT:
            actual=re.search(r'\n🎬\s*([^\n]{2,85})',desc)
            if not actual:continue
            name=actual[1].strip()
        if ch in (FILMELIER,ADRENALINA):
            name=re.split(r' con [A-ZÁÉÍÓÚ]{3}',name)[0].strip()
        if ch in CHANNELS[15:]:
            name=re.sub(r'\s*\((?:19|20)\d\d\)$','',name).strip()
            name=re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27ff\ufe0f\u200d]+','',name).strip()
            if not name or 'pelicula completa' in normalize(name):continue
        lang=bool(re.search(r'\blatino\b',norm)) or ch==MEXICO or vid in ('4ZvNTMomDZM','JC4ETlTpXKw')
        row=dict(video=vid,title=title,name=name,channel=author,latino=lang,published=e.findtext('{*}published',''))
        if vid in YEARS:row['year']=YEARS[vid]
        rows.append(row)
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
    known={x['video']:x for x in old if x['video'] not in EXCLUDED}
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
    rows=sorted(map(enrich,known.values()),key=lambda x:(x.get('year',0)>=2020,x['latino'],x.get('year',0),x['published']),reverse=True)[:500]
    print('Candidatos',len(rows))
    p.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
