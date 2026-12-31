import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import cinema

path = Path(__file__).with_name('movies.json')
fields = set('id name year genre group country lang quality duration url poster credit provider slug meta sources added'.split())

def validate(data):
    ids = set()
    for row in data['items']:
        if set(row) - fields or row['group'] != 'Películas' or not row['name'].strip():
            raise ValueError('Ficha incompatible')
        if row['id'] in ids:
            raise ValueError('Identificador repetido')
        ids.add(row['id'])
        for url in [row['url'], *row.get('sources', [])]:
            p = urlsplit(url)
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
    if not stats['indexes']:
        raise RuntimeError('Ningún índice respondió. Se conserva el catálogo anterior.')
    added = cinema.merge(data, rows[:500-len(data['items'])])
    validate(data)
    data.update(version=now, updated=now)
    print(dict(stats, added=added, films=len(data['items'])))
    body = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if len(body.encode()) > 1800000:
        raise ValueError('Excede el límite de la aplicación')
    path.write_text(body,encoding='utf8')

