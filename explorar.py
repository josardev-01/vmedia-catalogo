"""Descubre largometrajes declarados de licencia abierta para revisión editorial."""
import json,re
from urllib.parse import urlencode
from latino import get
from recientes import accessible,media_url
from cinema import normalize

def discover():
    query='mediatype:movies AND (language:spa OR language:Spanish OR language:es OR title:latino) AND (subject:fiction OR subject:ficcion OR subject:largometraje OR subject:pelicula OR collection:feature_films) AND licenseurl:*'
    url='https://archive.org/advancedsearch.php?'+urlencode({'q':query,'fl[]':'identifier','sort[]':'addeddate desc','rows':30,'output':'json'})
    docs=json.loads(get(url))['response']['docs']
    print('Archivo abierto · índices',len(docs))
    for item in docs:
        ident=item['identifier']
        if not re.fullmatch('[a-zA-Z0-9_.-]{3,180}',ident):continue
        try:
            obj=json.loads(get('https://archive.org/metadata/'+ident))
            meta=obj['metadata']
            text=normalize(str(meta.get('title',''))+' '+str(meta.get('subject','')))
            if meta.get('access-restricted-item') or not re.match('https?://creativecommons[.]org/(licenses/by(-sa)?/|publicdomain/)',str(meta.get('licenseurl'))):continue
            if re.search(r'\b(trailer|documental|podcast|castellano|corto|serie|curso|resena)\b',text):continue
            for f in obj['files']:
                if f.get('private') or not f['name'].endswith('.mp4'):continue
                if int(f.get('height') or 0)>=720 and float(f.get('length') or 0)>=3600 and accessible({'url':media_url(ident,f['name'])}):
                    print('Revisar idioma y licencia https://archive.org/details/'+ident)
                    break
        except Exception:continue
if __name__=='__main__':discover()
