"""Recolector de cine del servidor Vmedia. Sin credenciales ni dependencias externas."""
import concurrent.futures as cf
import json, re, time, unicodedata
from urllib.parse import urljoin, urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

HOSTS = ('pony.tube','videos.testimonia.org','tube-langues-vivantes.apps.education.fr',
         'makertube.net','fediverse.tv','video.tkz.es')
TERMS = ('español latino','cine mexicano','película argentina','película colombiana',
         'cine paraguayo','película chilena','cine peruano','doblaje latino')
REVIEWED = {'d9b18233-e6b9-47df-befa-f680bbdbf180': ('Sobreviviendo mis XV','MX',2023)}
INTERVAL = 6*3600


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def fetch(url, limit=3000000, sample=None):
    p=urlsplit(url)
    if p.scheme!='https' or p.netloc not in HOSTS+('sepiasearch.org','rtvcplay.co','streaming.rtvc.gov.co'):
        raise ValueError('Origen desconocido')
    headers={'User-Agent':'Vmedia/6.6 catalog'}
    if sample is not None:
        headers['Range']=f'bytes={sample}-{sample+1023}'
    with build_opener(NoRedirect).open(Request(url,headers=headers),timeout=12) as response:
        if sample is not None:
            return response.read(1024)
        data=response.read(limit+1)
        if len(data)>limit:
            raise ValueError('Respuesta demasiado grande')
        return data.decode('utf8')

def normalize(text):
    plain=unicodedata.normalize('NFKD',text.casefold()).encode('ascii','ignore').decode()
    return re.sub('[^a-z0-9]+',' ',plain).strip()

def eligible(d):
    name=normalize(d.get('name',''))
    if d.get('duration',0)<3600 or d.get('nsfw',True) or d.get('isLive') or d.get('blacklisted'):
        return False
    if d.get('uuid') in REVIEWED:
        return name==normalize(REVIEWED[d['uuid']][0])
    language=(d.get('language') or {}).get('id') or ''
    return ((d.get('category') or {}).get('id')==2 and
            (re.fullmatch('es-(419|MX|AR|PY|CO|CL|PE|UY|VE|BO|EC)',language,re.I) or 'latino' in name)
            and not re.search(r'\b(trailer|critica|podcast|concierto|documental|subtitulado|castellano|parte \d|memorias de la promocion)\b',name))

def movie(pair, get=fetch):
    host,uid=pair
    if host not in HOSTS or not re.fullmatch('[0-9a-f-]{36}',uid):
        return
    root='https://'+host
    d=json.loads(get(root+'/api/v1/videos/'+uid))
    if (d['uuid']!=uid or d['privacy']['id']!=1 or not d['downloadEnabled'] or not eligible(d)):
        return
    master=d['streamingPlaylists'][0]['playlistUrl']
    if not master.startswith(root+'/') or not master.endswith('.m3u8'):
        return
    manifest=get(master)
    variants=re.findall(r'(?m)^#EXT-X-STREAM-INF:.*?RESOLUTION=\d+x(\d+)[^\n]*\n([^#\r\n]+)',manifest)
    if not variants:
        return
    height,path=max((int(h),p.strip()) for h,p in variants)
    if height<720:
        return
    link=urljoin(master,path)
    if not link.startswith(root+'/'):
        return
    playlist=get(link)
    segments=[s.strip() for s in playlist.splitlines() if s.strip() and not s.startswith('#')]
    seconds=sum(float(n) for n in re.findall(r'#EXTINF:([\d.]+)',playlist))
    if '#EXT-X-ENDLIST' not in playlist or seconds<3599 or '#EXT-X-KEY:' in playlist:
        return
    ranges=re.findall(r'#EXT-X-BYTERANGE:[0-9]+@([0-9]+)',playlist)
    for i in (0,-1):
        part=segments[i]
        target=urljoin(link,part)
        if not target.startswith(root+'/'):
            return
        sample=get(target,sample=int(ranges[i]) if len(ranges)==len(segments) else 0)
        if len(sample)<188 or sample.lstrip().startswith(b'<'):
            return
    row=dict(id='pt_'+uid,name=d['name'].strip()[:125],provider='peertube',group='Películas',
             url=master,lang='Latino',quality=f'{height}p',duration=int(seconds),added=int(time.time()*1000),
             credit='PeerTube · '+root+'/videos/watch/'+uid,meta=f'{int(seconds//60)} min · Latino')
    if uid in REVIEWED:
        row['name'],row['country'],row['year']=REVIEWED[uid]
    image=d.get('previewPath','')
    if image.startswith('/') and not re.search(r'\s',image):
        row['poster']=root+image
    return row

def indexes(slot):
    for host in HOSTS:
        query={'count':100,'nsfw':'false','sort':'-duration','start':0}
        if host==HOSTS[2]:
            query['languageOneOf']='es'
        else:
            query.update(categoryOneOf=2,isLocal='true')
        yield 'https://'+host+'/api/v1/videos?'+urlencode(query)
    terms=TERMS+('cine latinoamericano','largometraje mexicano','película uruguaya','película venezolana','ficción latina','cine boliviano','películas completas latino')
    for q in (terms[0],*(terms[1+(slot+i)%(len(terms)-1)] for i in range(5))):
        yield 'https://sepiasearch.org/api/v1/search/videos?'+urlencode(dict(search=q,count=100,nsfw='false',durationMin=3600))

RTVC='https://rtvcplay.co'
VIDEO='https://streaming.rtvc.gov.co/RTVCPlay-vod/smil:'

def rtvc_page(path,get=fetch):
    page=get(RTVC+path)
    content=json.JSONDecoder().raw_decode(page.split('"currentContent":',1)[1])[0]
    if 'videoPlayer__geoBlocked' in page or content.get('geoblocking') or content.get('isCommingSoon'):
        return {}
    return content

def colombia(entry,get=fetch):
    slug=entry['slug']
    if not re.fullmatch('/peliculas-ficcion/[a-z0-9-]+',slug):
        return
    d=rtvc_page(slug,get)
    if d.get('slug')!=slug or not d.get('video'):
        return
    uid=d['video']['assetid']
    if not re.fullmatch('[a-zA-Z0-9_-]{1,64}',uid):
        return
    root=VIDEO+uid+'.smil/'
    if d['base_url_hls'].replace('[node:field_asset_id]',uid)!=root+'playlist.m3u8':
        return
    master=get(root+'playlist.m3u8')
    for rate in (5000000,1500000):
        file=f'chunklist_b{rate}.m3u8'
        if file not in master.splitlines():
            continue
        body=get(root+file)
        duration=int(sum(float(n) for n in re.findall(r'#EXTINF:([\d.]+)',body)))
        if duration<3000 or '#EXT-X-ENDLIST' not in body or '#EXT-X-KEY:' in body:
            continue
        parts=[s for s in body.splitlines() if s and not s.startswith('#')]
        for seg in (parts[0],parts[-1]):
            link=urljoin(root,seg)
            if not link.startswith(root) or get(link,sample=0)[:1]!=b'G':
                return
        row=dict(id='co_movie_'+uid,name=d['title'],slug=slug,group='Películas',url=root+file,
                 provider='rtvccine',country='CO',genre='Ficción',lang='Latino',duration=duration,
                 quality='Auto',added=int(time.time()*1000),credit='RTVCPlay · '+RTVC+slug,
                 description=(entry.get('micro_synopsis') or '')[:600],meta='Colombia · Latino')
        image=((entry.get('image') or {}).get('poster') or {}).get('path','').replace(' ','%20')
        if image.startswith('https://rtvcplay-v2.s3-accelerate.amazonaws.com/'):
            row['poster']=image
        return row

def collect(rows,slot,full=False):
    seen={x['id'] for x in rows}
    candidates=set()
    stats=dict(indexes=0,errors=0)
    def read(url):
        return json.loads(fetch(url))['data']
    with cf.ThreadPoolExecutor(3) as pool:
        for task in [pool.submit(read,url) for url in indexes(slot)]:
            try:
                for item in task.result():
                    host=item['account']['host']
                    if host=='www.pony.tube':
                        host='pony.tube'
                    uid=item['uuid']
                    if host in HOSTS and 'pt_'+uid not in seen and eligible(item):
                        candidates.add((host,uid))
                stats['indexes']+=1
            except Exception:
                stats['errors']+=1
        selected=sorted(candidates)
        if selected:
            start=slot*40%len(selected)
            selected=(selected[start:]+selected[:start])[:40]
        stats['checked']=len(selected)
        result=[]
        for task in [pool.submit(movie,item) for item in selected]:
            try:
                x=task.result()
                if x:
                    result.append(x)
            except Exception:
                stats['errors']+=1
        try:
            known={r.get('slug') for r in rows}
            entries=[x for x in rtvc_page('/peliculas-ficcion')['contents'] if x.get('slug') not in known]
            stats['indexes']+=1
            if entries:
                start=slot*15%len(entries)
                batch=entries if full else (entries[start:]+entries[:start])[:15]
                stats['checked']+=len(batch)
                for job in [pool.submit(colombia,x) for x in batch]:
                    try:
                        row=job.result()
                        if row:
                            result.append(row)
                    except Exception:
                        stats['errors']+=1
        except Exception:
            stats['errors']+=1
    return result,stats

def merge(data,new):
    rows=data['items']
    ids={r['id'] for r in rows}
    urls={r['url'] for r in rows}
    names={normalize(r['name']) for r in rows if r['group']=='Películas'}
    before=len(rows)
    for x in new:
        key=normalize(x['name'])
        if x['id'] in ids or x['url'] in urls or key in names:
            continue
        if len(rows)>=1500:
            break
        rows.append(x)
        if len(json.dumps(data,ensure_ascii=False).encode())>1750000:
            rows.pop()
            break
        ids.add(x['id']);urls.add(x['url']);names.add(key)
    if len(rows)>before:
        data['revision']=data.get('revision',0)+1
    return len(rows)-before

