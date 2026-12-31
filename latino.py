"""Largometrajes de Chile y selección argentina. Sin cuentas ni sesiones."""
import concurrent.futures
import html
import json
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

CHILE = 'https://cinetecanacional.gob.cl'
ARCHIVE = 'peliculas-argentinas_202508'
ARGENTINA = {
    "Los bañeros mas locos del mundo HD remasterizadas(1080P_HD).mp4": [
        "Los bañeros más locos del mundo",
        1987,
        1080
    ]
}
PLAYER = 'https://mdstrm.com'
OMIT = ('accesibilidad-audiovisual','el-husar-de-la-muerte','musica-campesina','morir-un-poco','una-actriz-espanola-para-el-ministro-ruso')

def allowed(link):
    u = urlsplit(link)
    host = u.hostname or ''
    return (u.scheme == 'https' and u.netloc == host and
            (host in ('cinetecanacional.gob.cl','mdstrm.com','archive.org')
             or host.endswith(('.cdn.mdstrm.com','.archive.org'))))

class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            return None
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def get(link, sample=None):
    if not allowed(link):
        raise ValueError('Origen no admitido')
    headers={'User-Agent':'Vmedia/6.7 public catalog'}
    if sample:
        headers['Range']='bytes='+sample
    with build_opener(Redirect).open(Request(link,headers=headers),timeout=12) as response:
        if sample:
            return response.read(1024)
        b=response.read(2500001)
        if len(b)>2500000:
            raise ValueError('Respuesta extensa')
        return b.decode('utf8')

def extract(pattern,text):
    m=re.search(pattern,text,re.I)
    return html.unescape(m[1]).strip() if m else ''

def entries(page):
    for slug,block in re.findall(r'/pelicula/([a-z0-9-]+)/">(.*?)</a>',page,re.S):
        if 'Ficción' in block and 'Chile' in block and not any(s in slug for s in OMIT):
            yield slug,block

def ficha(slug,block,page,uid,height,duration):
    title=extract(r'peli-titulo">([^<]+)',block)
    year=extract(r'Año: *</strong>\s*([0-9]{4})',block)
    if not title or not year or int(year)<1935 or height<720 or duration<3600:
        return
    lang=extract(r'Idioma: *</strong>\s*([^<\r\n]+)',page)
    if not re.match('español|castellano',lang,re.I):
        return
    director=extract(r'peli-direccion">([^<]+)',block)
    row=dict(id='cl_'+uid,name=title[:125],year=int(year),country='CL',genre='Ficción',group='Películas',
             provider='cinetecacl',lang='Latino',quality=str(height)+'p',duration=duration,
             url=PLAYER+'/video/'+uid+'.m3u8',credit='Cineteca Nacional de Chile · '+CHILE+'/pelicula/'+slug+'/',
             description=(director+' · '+lang+' · '+extract(r'peli-sinopsis">([^<]+)',block))[:290],
             meta=f'Chile · {year} · {duration//60} min')
    poster=extract(r'background:url\((https://cinetecanacional.gob.cl/wp-content/uploads/[^)]+)\)',block)
    if poster and not re.search(r'[\s?#]',poster):
        row['poster']=poster
    return row

def chile(pair):
    slug,block=pair
    page=get(CHILE+'/pelicula/'+slug+'/')
    minutes=extract(r'Duración: *</strong>\s*(\d+)',page)
    uid=extract(r'mdstrm.com/embed/([a-f0-9]{24})',page)
    if not uid or int(minutes or 0)<60 or re.search('s[oó]lo en chile|territorio chileno|disponible solo',page,re.I):
        return
    master=PLAYER+'/video/'+uid+'.m3u8'
    if master not in get(PLAYER+'/embed/'+uid):
        return
    variants=re.findall(r'RESOLUTION=\d+x(\d+)[^\n]*\n([^\n]+)',get(master))
    if not variants:
        return
    height,link=max((int(h),v.strip()) for h,v in variants)
    if height<720 or not (urlsplit(link).hostname or '').endswith('.cdn.mdstrm.com'):
        return
    body=get(link)
    seconds=int(sum(float(s) for s in re.findall(r'#EXTINF:([\d.]+)',body)))
    if '#EXT-X-ENDLIST' not in body or '#EXT-X-KEY:' in body or seconds<int(minutes)*51:
        return
    parts=[s for s in body.splitlines() if s.startswith('https://')]
    for part in (parts[0],parts[-1]):
        if not (urlsplit(part).hostname or '').endswith('.cdn.mdstrm.com') or get(part,'0-1023')[:1]!=b'G':
            return
    return ficha(slug,block,page,uid,height,seconds)

def argentina(files):
    for f in files:
        name=f.get('name','')
        if name not in ARGENTINA or f.get('private') or int(f.get('height',0))<720:
            continue
        title,year,height=ARGENTINA[name]
        seconds=int(float(f.get('length',0)))
        if seconds<3600 or int(f['height'])!=height:
            continue
        yield dict(id='ar_'+re.sub('[^a-z0-9]','',title.lower())+str(year),name=title,year=year,
                   url='https://archive.org/download/'+ARCHIVE+'/'+quote(name,safe=''),
                   group='Películas',genre='Ficción',lang='Latino',country='AR',duration=seconds,
                   quality=str(height)+'p',provider='cinear_publico',meta=f'Argentina · {year} · {seconds//60} min',
                   credit='Internet Archive · https://archive.org/details/'+ARCHIVE)

def discover(rows,slot):
    known={r['url'] for r in rows}
    seen={r.get('credit','') for r in rows}
    candidates={}
    output=[]
    stats={'indexes':0,'errors':0,'checked':0}
    try:
        files=json.loads(get('https://archive.org/metadata/'+ARCHIVE))['files']
        stats['indexes']+=1
        for row in argentina(files):
            url=row['url']
            if url not in known:
                stats['checked']+=1
                if get(url,'0-1023')[4:8]==b'ftyp' and len(get(url,'-1024'))==1024:
                    output.append(row)
    except Exception:
        stats['errors']+=1
    for i in range(3):
        n=1+(slot*3+i)%42
        try:
            page=get(CHILE+'/cineteca-online/?wpv_view_count=8537&wpv_paged='+str(n))
            for slug,block in entries(page):
                if 'Cineteca Nacional de Chile · '+CHILE+'/pelicula/'+slug+'/' not in seen:
                    candidates[slug]=block
            stats['indexes']+=1
        except Exception:
            stats['errors']+=1
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(chile,x) for x in candidates.items()]:
            stats['checked']+=1
            try:
                row=job.result()
                if row:
                    output.append(row)
            except Exception:
                stats['errors']+=1
    return output,stats
