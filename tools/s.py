import json,re,time,urllib.request,urllib.parse,urllib.error,io,os
from PIL import Image, ImageStat
UA={'User-Agent':'photo-search-script/1.0'}
T=['marathon runners 1985', 'marathon 1983', 'road race runners 1986', 'jogging 1984', 'jogger 1980s', 'running track athletes 1984', '1984 Summer Olympics athletics', '1984 Olympics Los Angeles', '1988 Summer Olympics Seoul athletes', 'weightlifting 1980s', 'weightlifter 1980', 'bodybuilding 1982', 'bodybuilder 1985', 'gymnast 1984', 'gym interior 1980s', 'fitness 1980s', 'aerobics 1980s', 'exercise class 1985', 'sailors exercise 1987', 'Marines physical training 1985', 'airman exercise 1986', 'soldiers push-ups 1985', 'cadets running 1984', 'basketball game 1985', 'boxer training 1985', 'triathlon 1986', 'swimming race 1984', 'cycling race 1985', 'high jump 1984', 'finish line 1985 race', 'office worker computer 1985', 'secretary desk 1984', 'personal computer 1984 user', 'IBM PC 1983', 'wall planner 1980s', 'digital watch 1980s', 'stopwatch 1980', 'stadium scoreboard 1980s', 'volleyball 1986', 'rowing 1984 Olympics']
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
        if p['title'] in seen or k>=8: continue
        ii=p['imageinfo'][0]; m=ii.get('extmetadata',{}); g=lambda x:re.sub('<[^>]+>','',str(m.get(x,{}).get('value',''))).strip()
        lic=g('LicenseShortName'); date=g('DateTimeOriginal')
        y=re.search(r'\b(19(?:7[89]|8\d|9[012]))\b',date)
        if not y or not re.match(r'(Public domain|CC0|CC BY \d)',lic) or ii['width']<900: continue
        try: im=Image.open(io.BytesIO(get(ii['thumburl']))).convert('RGB')
        except Exception as e: print('img',e); time.sleep(3); continue
        time.sleep(1.2); seen.add(p['title'])
        if ImageStat.Stat(im.convert('HSV')).mean[1]<30: continue
        i=len(man); im.thumbnail((420,420)); im.save(f'out/{i:03d}.jpg',quality=80); k+=1
        man.append(dict(i=i,term=t,title=p['title'],page=ii['descriptionurl'],url=ii['url'],lic=lic,date=date[:60],artist=g('Artist')[:160],credit=g('Credit')[:200],desc=g('ImageDescription')[:500],w=ii['width'],h=ii['height']))
    print(t,k,len(man),flush=True)
json.dump(man,open('out/man.json','w'),indent=1)
