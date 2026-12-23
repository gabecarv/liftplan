import json,re,time,urllib.request,urllib.parse,urllib.error,io,os
from PIL import Image, ImageStat
UA={'User-Agent':'photo-search-script/1.0'}
T=['weight room DPLA','lifts weights DPLA','weight lifting DPLA','bench press DPLA','barbell DPLA','weight machine exercise DPLA','exercise bicycle DPLA','sit-ups DPLA','push-ups DPLA','pull-ups DPLA','physical fitness test DPLA','physical training run DPLA','joggers DPLA','marathon runners DPLA','10-kilometer race DPLA','gymnasium DPLA','fitness center DPLA','aerobics DPLA','powerlifting competition DPLA','arm wrestling DPLA','track and field hurdles DPLA','finish line race DPLA','scoreboard DPLA','desk computer terminal DPLA 1986','works at a computer DPLA 1985','reviews schedule chart DPLA','chalkboard briefing DPLA 1984','plotting board DPLA 1985','bodybuilder 1980s','weightlifting 1984 Olympics','weightlifter 1988','gym 1985 fitness','stopwatch DPLA','boxing training DPLA','rope climb DPLA','triathlon DPLA']
os.makedirs('out',exist_ok=True); seen=set(); man=[]
def get(u,n=0):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
    except urllib.error.HTTPError as e:
        if e.code in(429,503) and n<4: time.sleep(20*(n+1)); return get(u,n+1)
        raise
for t in T:
    q=urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrsearch=t+' filetype:bitmap',gsrnamespace=6,gsrlimit=40,prop='imageinfo',iiprop='url|size|extmetadata',iiurlwidth=500))
    try: d=json.loads(get('https://commons.wikimedia.org/w/api.php?'+q))
    except Exception as e: print('ERR',t,e); continue
    time.sleep(2); k=0
    for p in sorted(d.get('query',{}).get('pages',{}).values(),key=lambda p:p.get('index',0)):
        if p['title'] in seen or k>=14: continue
        ii=p['imageinfo'][0]; m=ii.get('extmetadata',{}); g=lambda x:re.sub('<[^>]+>','',str(m.get(x,{}).get('value',''))).strip()
        lic=g('LicenseShortName'); date=g('DateTimeOriginal')
        y=re.search(r'\b(19(?:7[89]|8\d|9[012]))\b',date)
        if not y or not re.match(r'(Public domain|CC0|CC BY \d)',lic) or ii['width']<900: continue
        try: im=Image.open(io.BytesIO(get(ii['thumburl']))).convert('RGB')
        except Exception as e: print('img',e); time.sleep(3); continue
        time.sleep(1.2); seen.add(p['title'])
        if ImageStat.Stat(im.convert('HSV')).mean[1]<38: continue
        i=len(man); im.thumbnail((420,420)); im.save(f'out/{i:03d}.jpg',quality=80); k+=1
        man.append(dict(i=i,term=t,title=p['title'],page=ii['descriptionurl'],url=ii['url'],lic=lic,date=date[:60],artist=g('Artist')[:160],credit=g('Credit')[:200],desc=g('ImageDescription')[:500],w=ii['width'],h=ii['height']))
    print(t,k,len(man),flush=True)
json.dump(man,open('out/man.json','w'),indent=1)
