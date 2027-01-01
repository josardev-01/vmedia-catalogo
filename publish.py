import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import cinema
import latino
import recientes
import re

path = Path(__file__).with_name('movies.json')
fields = set('id name year genre group country lang quality duration url poster description credit provider slug meta sources added'.split())

def validate(data):
    ids = set()
    registered={x['url']:x for x in recientes.approved()}
    for row in data['items']:
        if set(row) - fields or row['group'] != 'Películas' or not row['name'].strip():
            raise ValueError('Ficha incompatible')
        if row['id'] in ids:
            raise ValueError('Identificador repetido')
        ids.add(row['id'])
        for url in [row['url'], *row.get('sources', [])]:
            p = urlsplit(url)
            if p.netloc == 'mdstrm.com':
                if (url != 'https://mdstrm.com'+p.path or not re.fullmatch('/video/[0-9a-f]{24}[.]m3u8',p.path)
                    or row.get('country')!='CL' or row.get('provider')!='cinetecacl'):
                    raise ValueError('Video chileno no reconocido')
                continue
            if p.netloc == 'archive.org' and url in registered:
                if any(row.get(k)!=v for k,v in registered[url].items()):
                    raise ValueError('Ficha de cine alterada')
                continue
            if p.netloc == 'archive.org':
                if url not in {'https://archive.org/download/'+latino.ARCHIVE+'/'+latino.quote(name,safe='') for name in latino.ARGENTINA}:
                    raise ValueError('Archivo no seleccionado')
                continue
            if (p.scheme != 'https' or p.netloc not in cinema.HOSTS + ('streaming.rtvc.gov.co',)
                    or p.query or p.fragment or not p.path.endswith(('.mp4', '.m3u8'))):
                raise ValueError('Origen de video no permitido')
    if not 0 < len(ids) <= 500:
        raise ValueError('Cantidad fuera de límites')

if __name__ == '__main__':
    data = json.loads(path.read_bytes())
    validate(data)
    now = int(time.time())
    rows, stats = cinema.collect(data['items'], now // cinema.INTERVAL)
    extra, report = latino.discover(data['items'] + rows, now // cinema.INTERVAL)
    rows.extend(extra)
    print('Cine latinoamericano',report)
    for key in ('indexes','errors','checked'):
        stats[key]+=report[key]
    films, checks = recientes.discover(data['items'] + rows, now // cinema.INTERVAL)
    rows.extend(films)
    print('Selección reciente',checks)
    for key in ('indexes','errors','checked'):
        stats[key]+=checks[key]
    if not stats['indexes']:
        raise RuntimeError('Ningún índice respondió. Se conserva el catálogo anterior.')
    added = cinema.merge(data, rows[:500-len(data['items'])])
    validate(data)
    data.update(version=now, updated=now, release="6.8")
    print(dict(stats, added=added, films=len(data['items'])))
    body = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if len(body.encode()) > 1800000:
        raise ValueError('Excede el límite de la aplicación')
    path.write_text(body,encoding='utf8')


