"""The muscle pictures in LiftPlan's muscle list, from two old anatomy books whose drawings are in the public domain: Gray's Anatomy (1918, files Gray<n>.png on
Wikimedia Commons) and, for the glutes, Sobotta's atlas (1909, Sobo_1909_294.png at 960 wide, saved here as Sobo294.png). The books draw one part and one side at a time, so the parts are joined into a front and a back, and the other side is the mirror image.
The working muscle is inked red and the rest fades to gray. python3 muscle_art.py <folder with the plates> <out folder>: makes one sheet, 6 across and 3 down, in the order below, which MUS_AT in index.html follows.
Needs pillow, numpy and opencv."""
import functools,sys
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageOps
N=330 # one picture is a square this big
# name: plate, [left, top, right, bottom] of the half that is used, side the middle of the body is on, gap between the halves, outlines of the muscle
P={
'neck':(386,[295,40,560,470],'L',0,[[(415,112),(445,112),(427,205),(405,300),(388,350),(362,400),(300,440),(312,395),(340,320),(375,230)]]),
'chest':(410,[28,30,440,500],'L',0,[[(92,148),(130,120),(170,103),(202,98),(235,135),(262,185),(290,230),(312,262),(300,275),(298,310),(285,345),(265,385),(250,420),(243,482),(200,478),(165,465),(100,450),(95,410),(65,345),(45,290),(45,215),(60,175)]]),
'shoulders':(410,[28,20,430,470],'L',0,[[(203,97),(235,82),(300,85),(352,100),(385,145),(404,200),(415,265),(410,310),(402,336),(385,320),(365,290),(340,270),(315,262),(290,230),(262,185),(235,135)]]),
'biceps':(410,[28,60,531,650],'L',0,[[(300,268),(330,266),(362,285),(392,322),(415,365),(435,430),(445,495),(425,490),(405,520),(385,500),(365,440),(340,395),(315,330)]]),
'triceps':(412,[30,0,548,523],'R',24,[[(245,130),(258,125),(255,175),(275,170),(300,130),(322,140),(315,175),(295,225),(270,290),(245,325),(200,390),(165,430),(125,485),(100,475),(98,440),(115,395),(140,325),(180,260),(215,190)]]),
'forearms':(418,[110,130,365,740],'R',60,[[(190,170),(215,110),(250,165),(240,205),(255,215),(300,240),(325,330),(328,380),(322,470),(305,570),(285,680),(240,700),(200,705),(170,760),(155,740),(165,640),(155,560),(135,440),(125,350),(140,260)]]),
'lats':(409,[30,250,398,930],'R',0,[[(190,560),(240,568),(290,555),(300,560),(330,640),(362,705),(340,740),(300,770),(270,810),(262,850),(255,900),(235,885),(220,830),(210,770),(200,700),(190,640),(182,600)]]),
'middle back':(409,[399,190,700,600],'L',0,[[(425,265),(445,250),(500,335),(525,365),(540,400),(545,470),(565,555),(545,545),(500,495),(465,445),(425,405)]]),
'traps':(409,[30,45,398,740],'R',0,[[(350,65),(385,60),(388,200),(397,300),(397,500),(396,720),(375,712),(340,655),(310,590),(290,520),(262,455),(235,410),(190,355),(150,320),(145,298),(180,290),(260,258),(315,210),(345,150),(355,100)]]),
'lower back':(389,[358,560,610,1140],'L',0,[[(362,610),(385,620),(428,665),(462,725),(478,790),(480,860),(475,930),(440,1000),(395,1080),(362,1130)]]),
'abdominals':(392,[122,60,440,615],'L',0,[[(140,145),(195,150),(212,250),(212,350),(222,440),(220,520),(195,600),(170,612),(150,540),(134,440),(134,300),(140,200)],[(205,155),(285,160),(300,175),(330,235),(345,300),(352,370),(350,440),(310,470),(285,495),(260,495),(240,470),(228,400),(222,280)]]),
'quadriceps':(430,[40,520,312,1100],'R',0,[[(100,590),(130,610),(170,660),(205,735),(235,810),(258,880),(268,960),(262,1010),(235,1035),(225,1010),(205,990),(170,985),(145,970),(115,900),(90,820),(78,740),(85,680)]]),
'adductors':(433,[15,190,303,900],'R',0,[[(262,280),(285,300),(275,340),(255,400),(250,480),(245,560),(235,650),(215,735),(205,800),(195,870),(170,820),(135,690),(115,620),(105,480),(103,375),(150,365),(200,330),(240,290)]]),
'hamstrings':(434,[72,270,350,768],'L',0,[[(105,340),(150,340),(190,370),(215,420),(240,500),(262,600),(275,690),(278,800),(262,800),(225,760),(200,745),(155,790),(150,740),(125,700),(108,600),(97,480),(97,400)]]),
'abductors':(434,[68,0,350,400],'L',0,[[(205,45),(250,25),(300,28),(332,50),(340,100),(335,190),(320,205),(280,170),(240,150),(205,140),(198,110)]]),
'glutes':('S',[170,40,850,1340],'L',0,[[(515,162),(560,190),(620,240),(700,320),(760,400),(795,480),(800,560),(780,640),(745,700),(700,760),(660,860),(615,960),(560,1100),(510,1195),(440,1100),(360,1000),(290,900),(262,800),(240,680),(232,590),(260,480),(300,410),(380,345),(450,305),(470,240)]]),
'calves':(438,[60,110,235,640],'L',40,[[(108,150),(130,165),(147,205),(150,262),(135,262),(85,258),(85,225),(95,180)],[(165,155),(185,170),(205,210),(222,262),(205,270),(155,258),(152,210)],[(95,268),(145,270),(130,330),(108,400),(95,470),(88,430),(100,350)],[(160,285),(205,275),(212,340),(228,410),(225,480),(205,540),(180,580),(90,572),(90,500),(110,420),(140,340)]]),
'shins':(437,[20,60,208,610],'R',40,[[(55,170),(85,160),(105,210),(125,270),(128,340),(125,420),(118,480),(105,500),(85,480),(70,420),(60,340),(52,250)]]),
}
MID=[(0,156),(100,150),(150,130),(250,121),(300,118),(400,118),(450,122),(500,131),(550,142),(600,157),(650,166)] # the belly's middle line, which the plate draws from a little to the side
WORDS=[(395,560,580,680),(620,170,830,340),(200,240,420,430),(255,1080,400,1200),(600,1090,750,1190),(700,920,745,970)] # the glute plate's labels are big, so they are painted out
BLANK={409:[[(0,845),(172,845),(172,900),(0,900)],[(546,384),(664,322),(674,340),(552,404)]],434:[[(0,740),(102,740),(102,1000),(0,1000)],[(281,740),(368,740),(368,1000),(281,1000)]],438:[[(0,640),(62,640),(66,900),(0,900)],[(208,745),(280,745),(280,802),(200,802)]],437:[[(174,712),(260,712),(260,780),(174,780)]],433:[[(40,585),(66,585),(66,615),(40,615)],[(219,850),(313,850),(313,1000),(219,1000)]],418:[[(0,640),(146,640),(146,1241),(0,1241)]]} # labels and pointers that would read backwards on the mirrored side
def lut(a,b,c): return [round(a+(b-a)*v/150) if v<150 else round(b+(c-b)*(v-150)/105) for v in range(256)]
def plate(src,n):
    a=Image.open(f'{src}/Sobo294.png' if n=='S' else f'{src}/Gray{n}.png').convert('RGBA'); c=Image.new('RGBA',a.size,'white'); c.alpha_composite(a); c=c.convert('RGB')
    if n!='S':
        c=c.convert('L'); d=ImageDraw.Draw(c)
        for q in BLANK.get(n,[]): d.polygon(q,fill=252)
        return c
    p=np.array(c)[:,:,::-1].copy(); m=np.zeros(p.shape[:2],np.uint8)
    for x,y,u,v in WORDS:
        q=p[y:v,x:u].astype(int); dark=(q.max(2)<92).astype(np.uint8)*255; m[y:v,x:u]=cv2.dilate(dark,np.ones((5,5)))
    p=cv2.inpaint(p,m,5,cv2.INPAINT_TELEA); g=cv2.cvtColor(p,cv2.COLOR_BGR2GRAY)
    return Image.fromarray(g)
def straight(im,fill): # moves every row so the middle line stands upright at x = 122
    a=np.array(im); o=np.full_like(a,fill)
    for y in range(a.shape[0]):
        d=round(np.interp(y,*zip(*MID)))-122; o[y]=np.roll(a[y],-d)
        if d>0: o[y,-d:]=fill
        elif d<0: o[y,:-d]=fill
    return Image.fromarray(o)

# One half of the body, pieced together. Every piece is moved by two points: where they are on the plate, and where they go, with the middle of the body at x = 0.
# plate, two points on the plate, the same two on the body, flip, outline that is kept (None = all of the drawing)
PART={
'chest':(410,(28,100),(28,600),(0,100),(0,600),0,[(0,0),(531,0),(531,612),(345,612),(300,480),(28,480),(0,440)]),
'belly':(392,(122,135),(122,615),(0,455),(0,845),0,None),
'thigh':(430,(308,550),(193,1059),(0,850),(115,1359),1,[(0,330),(200,440),(320,470),(340,1240),(0,1240)]),
'neck':(386,(295,420),(295,60),(0,150),(0,-156),0,[(294,0),(470,0),(470,300),(600,400),(600,425),(400,425),(294,440)]),
'inner':(433,(301,275),(150,900),(0,850),(120,1335),1,[(0,0),(313,0),(313,300),(235,860),(235,1000),(0,1000)]),
'shin':(437,(115,50),(110,680),(112,1345),(108,1835),1,[(0,55),(260,55),(260,1000),(0,1000)]),
'fore':(414,(128,90),(128,640),(412,560),(510,1030),0,[(0,60),(227,60),(227,640),(0,640)]),
'back':(409,(398,240),(398,900),(0,240),(0,900),1,[(0,0),(400,0),(400,1156),(0,1156)]),
'deep':(409,(399,240),(399,900),(0,240),(0,900),0,[(398,0),(733,0),(733,1156),(398,1156)]),
'spine':(389,(358,285),(358,940),(0,240),(0,895),0,[(357,0),(625,0),(625,1179),(357,1179)]),
'arm':(412,(270,130),(125,490),(312,372),(422,800),1,[(236,122),(322,120),(326,170),(262,330),(150,500),(80,500),(80,440),(120,330),(190,215)]),
'elbow':(418,(270,200),(240,860),(425,775),(475,1190),1,[(100,170),(350,190),(380,860),(100,860)]),
'hip':(434,(68,290),(190,800),(0,1140),(116,1620),0,[(0,0),(368,0),(368,800),(60,800)]),
'seat':('S',(170,100),(170,1195),(0,855),(0,1285),0,None),
'calf':(438,(150,120),(140,780),(116,1610),(122,2160),0,[(0,95),(280,95),(280,900),(0,900)]),
}
FRONT=['thigh','shin','belly','fore','chest','neck']; BACK=['calf','hip','elbow','arm','back','seat']
X0,Y0,CW,CH=-20,-220,680,2540
@functools.cache
def piece(src,name,mark=None):
    n,p,q,u,v,flip,keep=PART[name]; g=plate(src,n); d=lambda L:ImageDraw.Draw(L)
    b=ImageOps.expand(g.filter(ImageFilter.MinFilter(3)).point(lambda v:255 if v>225 else 0),2,255); ImageDraw.floodfill(b,(0,0),128); a=b.crop((2,2,g.width+2,g.height+2)).point(lambda v:0 if v==128 else 255)
    if keep: k=Image.new('L',g.size,0); d(k).polygon(keep,fill=255); a=ImageChops.multiply(a,k.filter(ImageFilter.GaussianBlur(5)))
    if n=='S': k=Image.new('L',g.size,0); d(k).polygon(P['glutes'][4][0],fill=255); a=ImageChops.multiply(a,k.filter(ImageFilter.GaussianBlur(3)))
    m=Image.new('L',g.size,0)
    if mark:
        for L in P[mark][4]: d(m).polygon(L,fill=255)
        m=m.filter(ImageFilter.GaussianBlur(4 if n=='S' else 2.5)).point(lambda v:max(0,min(255,(v-96)*4)))
    if n==392: g,a,m=straight(g,255),straight(a,0),straight(m,0)
    f=(lambda z:complex(-z[0],z[1])) if flip else (lambda z:complex(*z)); p,q=f(p),f(q); u,v=complex(*u),complex(*v); r=(v-u)/(q-p); t=u-r*p; s=-1 if flip else 1
    M=np.array([[r.real*s,-r.imag,t.real-X0],[r.imag*s,r.real,t.imag-Y0]]); w=lambda im,fill:cv2.warpAffine(np.array(im),M,(CW,CH),flags=cv2.INTER_AREA if abs(r)<1 else cv2.INTER_LINEAR,borderValue=fill).astype(float)
    return w(g,255),w(a,0)/255,w(m,0)/255
def half(src,names,mark=None,on=None):
    G=np.full((CH,CW),255.); M=np.zeros((CH,CW))
    for k in names:
        g,a,m=piece(src,k,mark if k==on else None); G=G*(1-a)+g*a; M=M*(1-a)+m*a
    return G,M
def body(src,names,mark=None,on=None):
    out=[]
    for z in half(src,names,mark,on): r=z[:,-X0:]; out.append(np.concatenate([r[:,::-1],r],1))
    return out # middle at x = CW+X0

TORSO=['thigh','shin','belly','fore','neck','chest']; LEGS=['thigh','shin','belly']; REAR=['calf','hip','back','seat']
# muscle: pieces from the bottom one up, the piece it is on, [top, size] of the square that is shown
VIEW={'neck':(FRONT,'neck',[-215,640]),'chest':(TORSO,'chest',[-90,1000]),'shoulders':(TORSO,'chest',[-90,1000]),'biceps':(TORSO,'chest',[-60,1000]),'triceps':(BACK,'arm',[90,1000]),'forearms':(BACK,'elbow',[170,1080]),
'lats':(BACK,'back',[80,1000]),'middle back':(['calf','hip','elbow','arm','deep','seat'],'deep',[80,1000]),'traps':(BACK,'back',[30,1000]),'lower back':(['calf','hip','seat','spine'],'spine',[370,880]),
'abdominals':(FRONT,'belly',[160,1000]),'quadriceps':(LEGS,'thigh',[640,860]),'adductors':(['inner','shin','belly'],'inner',[660,820]),'hamstrings':(REAR,'hip',[840,880]),'abductors':(['calf','back','hip'],'hip',[600,900]),
'glutes':(REAR,'seat',[640,860]),'calves':(REAR,'calf',[1360,840]),'shins':(FRONT,'shin',[1180,800])}
if __name__=='__main__':
    src,out=sys.argv[1:3]; sheet=Image.new('RGB',(6*N,3*N),'white')
    for i,k in enumerate(P):
        names,on,(top,size)=VIEW[k]; G,M=body(src,names,k,on); mid=CW+X0; y,x=top-Y0,mid-size//2
        G,M=[Image.fromarray(z.clip(0,255).astype(np.uint8)).crop((x,y,x+size,y+size)) for z in(G,M*255)] # a crop past the edge comes out black, so it stays inside
        g,m=G.resize((N,N),Image.LANCZOS),M.resize((N,N),Image.LANCZOS); g2=g.point(lambda v:round(255*(v/255)**.8))
        red=Image.merge('RGB',[g2.point(lut(*t)) for t in((74,218,250),(12,62,158),(14,46,136))]); gray=g.point(lut(118,206,255)).convert('RGB'); sheet.paste(Image.composite(red,gray,m),(i%6*N,i//6*N))
    sheet.save(f'{out}/muscles.webp',quality=80,method=6); print(','.join(P))
