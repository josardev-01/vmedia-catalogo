"""Largometrajes latinoamericanos con archivos MP4 públicos en Internet Archive."""
import concurrent.futures
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

from latino import get

SERIES = 'argentina-de-pelicula-2025-1080p'
CATALOG = json.loads(Path(__file__).with_name('seleccion.json').read_text('utf8'))

def media_url(item, name):
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{3,180}', item) or '..' in item:
        raise ValueError('Identificador incorrecto')
    if '/' in name or '\\' in name or not name.endswith('.mp4') or len(name)>250:
        raise ValueError('Archivo incorrecto')
    return 'https://archive.org/download/'+item+'/'+quote(name,safe='')

def build(item, spec):
    url=media_url(item,spec['file'])
    title=spec['title']
    seconds=int(spec['duration'])
    height=int(spec['height'])
    if not title.strip() or height<720 or seconds<3600 or spec['year']<2019:
        raise ValueError('Ficha incompleta')
    row=dict(id='cine68_'+hashlib.sha256(url.encode()).hexdigest()[:24],name=title,
             year=spec['year'],group='Películas',provider='cine68',country=spec['country'],
             genre='Ficción',lang='Latino',quality=str(height)+'p',duration=seconds,url=url,
             credit='Internet Archive · https://archive.org/details/'+item,
             meta=f"{spec['country']} · {spec['year']} · {seconds//60} min · Latino")
    if item==SERIES:
        row['description']='Emisión de Argentina de película. Puede incluir presentación y entrevistas. La duración incluye el programa completo.'
    return row

def approved():
    for item, specs in CATALOG.items():
        for spec in specs:
            yield build(item,spec)

def verify(item):
    data=json.loads(get('https://archive.org/metadata/'+item))
    if data['metadata'].get('access-restricted-item') or data['metadata']['identifier']!=item:
        raise ValueError('Ficha no pública')
    files={f['name']:f for f in data['files'] if not f.get('private')}
    result=[]
    for spec in CATALOG[item]:
        f=files.get(spec['file'])
        if not f or int(f.get('height') or 0)<spec['height']:
            continue
        if abs(float(f.get('length') or 0)-spec['duration'])>3:
            continue
        result.append(build(item,spec))
    return result

def accessible(row):
    try:
        head=get(row['url'],'0-1023')
        tail=get(row['url'],'-1024')
        return len(head)==1024 and head[4:8]==b'ftyp' and len(tail)==1024
    except Exception:
        return False

def discover(existing,slot):
    seen={x['url'] for x in existing}
    stats={'indexes':0,'checked':0,'errors':0}
    rows=[]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(verify,item) for item in CATALOG]:
            try:
                rows.extend(job.result())
                stats['indexes']+=1
            except Exception:
                stats['errors']+=1
        missing=[r for r in rows if r['url'] not in seen]
        prior=[r for r in rows if r['url'] in seen]
        offset=(slot*4)%max(1,len(prior))
        checks=missing+(prior[offset:]+prior[:offset])[:4]
        stats['checked']=len(checks)
        result=[]
        for row,ok in zip(checks,pool.map(accessible,checks)):
            if not ok:
                stats['errors']+=1
            elif row['url'] not in seen:
                result.append(row)
    return result,stats

