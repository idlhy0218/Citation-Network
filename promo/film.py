"""Citation Network Builder | standalone animated product demo."""
from pathlib import Path
from math import *
from functools import lru_cache
import os,sys,subprocess
import numpy as np
import cairo as s
import imageio_ffmpeg as ff
os.chdir(Path(__file__).resolve().parent)
W,H=1920,1080
buf=np.zeros((H,W,4),np.uint8)
surf=s.ImageSurface.create_for_data(buf,s.FORMAT_ARGB32,W,H)
c=s.Context(surf)
logo=s.ImageSurface.create_from_png('logo.png')
c.set_line_cap(s.LINE_CAP_ROUND)
ink='142939';green='106958';violet='7060AD';grey='526578';soft='DDEFEA';white='FFFFFF';border='D9E4E4'
def sat(x):return max(0,min(1,x))
def ease(x):
    x=sat(x); return x*x*(3-2*x)
def E(a,b):return ease((t-a)/(b-a))
def mix(a,b,u):return a+(b-a)*u
@lru_cache(None)
def rgb(col):return tuple(int(col[i:i+2],16)/255 for i in (0,2,4))
def paint(col,a=1):c.set_source_rgba(*rgb(col),sat(a))
def roundrect(x,y,w,h,r):
    if not r:c.rectangle(x,y,w,h);return
    r=min(r,w/2,h/2)
    c.new_sub_path()
    for i,(X,Y) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):
        c.arc(X,Y,r,(i-1)*pi/2,i*pi/2)
    c.close_path()
def box(x,y,w,h,r=0,col=white,a=1,edge=None):
    roundrect(x,y,w,h,r);paint(col,a)
    if edge:
        c.fill_preserve();paint(edge,a);c.set_line_width(1.5);c.stroke()
    else:c.fill()
def line(x,y,X,Y,col=border,w=2,a=1):
    c.move_to(x,y);c.line_to(X,Y);paint(col,a);c.set_line_width(w);c.stroke()
def dot(x,y,r,col,a=1):
    c.arc(x,y,r,0,tau);paint(col,a);c.fill()
def ring(x,y,r,col,w=2,a=1):
    c.arc(x,y,r,0,tau);paint(col,a);c.set_line_width(w);c.stroke()
def shadow(x,y,w,h,r=24):
    for i in range(1,12):
        k=i*2.9
        box(x-k,y-k+14,w+2*k,h+2*k,r+k,ink,.02*(1-i/13))
def txt(st,x,y,size=24,col=ink,b=0,mid=False,a=1):
    if not a:return
    c.select_font_face('Segoe UI Semibold' if b==1 else 'Segoe UI',s.FONT_SLANT_NORMAL,s.FONT_WEIGHT_BOLD if b==2 else s.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    if mid:x-=c.text_extents(st).x_advance/2
    paint(col,a);c.move_to(x,y);c.show_text(st);c.new_path()
def icon(x,y,d):
    c.save();roundrect(x,y,d,d,d*.24);c.clip()
    c.translate(x,y);c.scale(d/logo.get_width(),d/logo.get_height())
    c.set_source_surface(logo);c.get_source().set_filter(s.FILTER_BEST);c.paint();c.restore()
def transform(x,y,k,angle=0):
    c.save();c.translate(x,y);c.scale(k,k);c.rotate(radians(angle))
layers=[]
def layer(a):
    layers.append(a)
    if a!=1:c.push_group()
def unlayer():
    a=layers.pop()
    if a!=1:c.pop_group_to_source();c.paint_with_alpha(sat(a))
def path(points,col,a=1):
    c.move_to(*points[0])
    for q in points[1:]:c.line_to(*q)
    c.close_path();paint(col,a);c.fill()

def arrow(x,y,X,Y,r,R,col,w,a,u=1):
    h=atan2(Y-y,X-x);dx,dy=cos(h),sin(h)
    x+=dx*r;y+=dy*r;X=mix(x,X-R*dx,u);Y=mix(y,Y-R*dy,u)
    l=8+w*2
    if hypot(x-X,y-Y)<l:return
    line(x,y,X-l*dx*.78,Y-l*dy*.78,col,w,a)
    path([(X,Y),(X-l*(dx+.43*dy),Y-l*(dy-.43*dx)),(X-l*(dx-.43*dy),Y-l*(dy+.43*dx))],col,a)
def cursor(x,y,click):
    q=sat((t-click)/.58)
    rx,ry={8.21:(404,768),9.12:(1037,273),10.23:(1655,289),17.65:(975,646),23:(89,-2),25.14:(-117,269)}[click]
    ring(rx,ry,14+54*ease(q),green,4,1-q if q else 0)
    transform(x,y,1-.2*sin(pi*sat((t-click+.11)/.23)))
    pts=[(0,0),(2,38),(12,29),(21,46),(29,42),(20,25),(34,23)]
    for (a,b),(d,e) in zip(pts,pts[1:]+pts[:1]):line(a,b,d,e,white,6)
    path(pts,ink);c.restore()
def background():
    y,x=np.mgrid[:H,:W].astype('f')/1080
    arr=np.zeros_like(buf,dtype='f');arr[:]=[249,250,247,255]
    for X,Y,C in [(0,.15,[-44,-12,-18]),(1.73,.87,[-28,-34,5]),(1.5,0,[-14,-6,-4]),(.26,1,[-18,-6,-10])]:
        arr[:,:,:3]+=np.exp(-((x-X)**2+(y-Y)**2)/.23)[:,:,None]*C
    arr[:,:,:3]+=np.random.default_rng(4).normal(0,.95,(H,W,1))
    buf[:]=arr.clip(0,255)[:,:,[2,1,0,3]]
    for x in range(20,W,40):
        for y in range(20,H,40):dot(x,y,1.2,green,.11)
    return buf.copy()
bg=background()
names=['Park 2016','Choi 2008','Tran 2009','Lee 2020','Davis 2022','Kim 2018','Wong 2019','Li 2013','Silva 2012','Chen 2010','Lau 2021','Patel 2023','Moore 2017','Gomez 2014','Khan 2024','Nguyen 2015']
titles=['Social ties and migration','Migration across generations','Family networks','Moving to the city','Migration and identity','New urban communities','Crossing borders','The geography of work','Households in transition','Language and belonging','Cities in motion','Mapping mobility','Kinship and opportunity','Labor markets','Patterns of settlement','Networks of care']
cards=[(105,155,-9),(498,92,7),(924,150,-5),(1354,112,8),(1788,175,-9),(126,435,6),(1810,454,9),(76,690,-7),(1800,714,-7),(204,968,7),(602,885,-8),(1010,991,6),(1436,904,-5),(1840,1010,11),(-220,940,8),(2140,160,6)]
def intro():
    u=E(3.52,4.42)
    pts=[]
    for i,(x,y,h) in enumerate(cards):
        p=E(.05+(i*7%13)*.092,.92+(i*7%13)*.092)
        x=960+(x-960)*(1+.065*(1-p)+.035*u-.005*t)+8*sin(t+i)
        y+=90*(1-p)+10*cos(.85*t+i*3)
        pts.append((x,y,h+1.6*sin(i+t),p))
    for i,j in enumerate([1,2,3,4,6,0,8,5,12,7,9,10,11,12,9,4]):
        x,y,*_=pts[i];X,Y,*_=pts[j];q=E(3.24+i*.055,3.95+i*.055)
        line(x,y,mix(x,X,q),mix(y,Y,q),green,3,q*.64)
        if q:dot(mix(x,X,q),mix(y,Y,q),7,green)
    for i,(x,y,h,p) in enumerate(pts):
        if not p:continue
        transform(x,y,p*(1-.12*u),h);shadow(-165,-102,330,204,15)
        box(-165,-102,330,204,15,white,1,border)
        col=[green,violet,'BD733C'][i%3]
        box(-141,-78,10,21,3,col);txt(names[i],-119,-61,17,col,2)
        txt(titles[i],-141,-19,19,ink,2)
        for j,w in enumerate([274,247,264,157]):box(-141,5+j*16,w,5,2,'DEE6E9')
        c.restore()
    a=E(.18,.88)*(1-E(3.22,3.66))
    txt('So many papers',960,506+40*(1-a),101,ink,2,True,a)
    txt('in your Zotero library.',960,620+40*(1-a),89,green,2,True,a)
    a=E(3.57,4.22)
    txt('How are they',960,512+38*(1-a),99,ink,2,True,a)
    txt('connected?',960,625+48*(1-a),108,green,2,True,a)
def heading(st,enter):
    a=E(enter,enter+.52)
    txt(st,960,144+32*(1-a),70,ink,2,True,a)
def button(x,y,w,st,on=False):
    box(x,y,w,52,9,green if on else 'EBF2F0')
    txt(st,x+w/2,y+34,22,white if on else green,1,True)
def folder(x,y,col):
    path([(x,y),(x+9,y),(x+13,y+4),(x+26,y+4),(x+26,y+20),(x,y+20)],col)
    box(x,y+6,26,14,2,col)


# Coordinates are in graph space. Each directed edge goes from a paper to a reference.
pos=[(0,0),(-265,102),(-175,-126),(198,-147),(290,47),(72,166),(460,-51),(-418,-43),(-493,156),(-337,-202),(465,173),(635,52),(71,-219),(-643,23),(621,-183),(-610,-169)]
edges=[(0,1),(0,2),(3,0),(4,0),(5,0),(7,1),(7,2),(8,1),(7,9),(13,9),(13,8),(13,7),(15,7),(15,9),(12,2),(3,12),(5,1),(10,5),(4,6),(4,3),(10,6),(11,10),(11,6),(14,6),(14,11),(14,3),(11,4),(4,5)]
def graph(side):
    select=E(17.62,18.12)
    cx=960-247*side;cy=637
    coords=[]
    for i,(X,Y) in enumerate(pos):
        start=11.05+(i*11%16)*.145
        u=E(start,start+.55)
        d=E(start,start+1.76)
        x=cx+X*(.79+.21*d-.275*side)+sin(i*4+t)*((1-d)*47+4)
        y=cy+Y*(.8+.2*d)+cos(i+t)*((1-d)*50+4)
        r=[35,28,28,24,26,24,24,25,17,19,19,20,18,17,16,17][i]*u
        coords.append((x,y,r,start))
    for n,(i,j) in enumerate(edges):
        x,y,r,a=coords[i];X,Y,R,b=coords[j]
        z=max(a,b)+.34+n*.033
        q=E(z,z+.66)
        if q:
            hot=select if n<5 else 0
            arrow(x,y,X,Y,r+2,R+4,'799599',2.5,.73-.51*select,q)
            if hot:arrow(x,y,X,Y,r+2,R+4,green if i==0 else violet,4.2,hot)
    for i,(x,y,r,start) in enumerate(coords):
        if r<=0:continue
        col=green if i in [0,1,2,6,7] else violet if i in [3,4,5,9,11,13] else '7A90A2'
        a=1-(.73*select if i>5 else 0)
        dot(x,y,r+3,white);dot(x,y,r,col,a)
        if i==0:
            ring(x,y,r+8,green,2.5,.35+.2*sin(5*t))
            dot(x,y,r,'DE833A',select)
            ring(x,y,r+6,ink,3,select)
        h=a*E(start+.33,start+.8)
        if h:
            box(x-58,y+r+7,116,28,6,'F9FBFA',h*.94)
            txt(names[i],x,y+r+28,20,ink,2 if i==0 else 1,True,h)
    if 16.43<t<18.65:
        q=E(16.43,17.5)
        layer(E(16.43,16.72)*(1-E(18,18.65)))
        cursor(cx+15+280*(1-q),cy+9+175*(1-q),17.65);unlayer()
def index():
    x=1328
    box(1305,316,494,663,0,white)
    line(1305,316,1305,972)
    txt('Citation Index',x,365,27,ink,2)
    txt('Park 2016',x,419,22,green,2)
    txt(titles[0],x,462,29,ink,2)
    button(x,488,200,'Open in Zotero',True)
    button(x+214,488,151,'Open DOI')
    for j,(label,sub,items,col,y) in enumerate([('Cites','References',[1,2],green,570),('Cited By','Later papers',[3,4,5],violet,742)]):
        u=E(18.65+j,19+j)
        box(x-4,y,448,46,7,soft if not j else 'EEEAF9',u)
        txt(label+'  '+str(len(items)),x+10,y+32,24,col,2)
        txt(sub,x+232,y+31,21,col,1)
        for k,i in enumerate(items):
            Y=y+81+48*k
            txt(names[i],x+10,Y,19,col,1)
            txt(titles[i],x+127,Y,19,ink,1)
            line(x+11,Y+13,x+430,Y+13,border,1)
def demo():
    sidebar=1-E(10.51,11.10)
    side=E(17.89,18.73)
    if t<10.98:
        layer(1-E(10.42,10.98));heading('Select. Click. Connect.',6.78);unlayer()
    elif t<17.36:
        layer(1-E(16.92,17.36));heading('Visualize your citation network.',10.98);unlayer()
    else:heading('Explore citation relationships.',17.36)
    shadow(120,220,1680,756,30)
    c.save();roundrect(120,220,1680,756,28);c.clip()
    box(120,220,1680,756,0,'F9FBFA')
    box(120,220,1680,96)
    icon(151,241,54);txt('Citation Network Builder',224,279,32,ink,2)
    if sidebar:
        check=t>=9.12
        box(1021,256,26,26,5,green if check else white,1,green)
        if check:
            line(1027,268,1032,274,white,3);line(1032,274,1042,263,white,3)
        txt('Create Obsidian notes',1060,277,22,violet if check else ink,2 if check else 1)
        button(1309,242,167,'Open vault')
        button(1492,242,277,'Build network',True)
    else:
        button(1200,242,144,'Library')
        button(1360,242,127,'Graph',True)
        button(1503,242,266,'Citation index',t>17.65)
    line(120,316,1800,316)
    if sidebar:
        c.save();c.translate(-402*(1-sidebar),0)
        box(120,318,402,665)
        line(522,317,522,976)
        txt('Collections',156,370,26,green,2)
        txt('Settings',355,369,23,grey,1)
        line(155,386,292,386,green,4)
        box(151,416,335,53,8,white,1,border)
        txt('Filter collections',170,451,21,grey)
        path([(158,512),(175,512),(166,522)],ink);txt('My Library',188,526,25,ink,1)
        for i,st in enumerate(['Demography','Field Notes','Labor Markets','Migration Studies','Social Policy','Urban Studies']):
            y=586+i*61
            on=i==3 and t>=8.21
            if on:box(143,y-40,355,56,8,soft)
            folder(185,y-20,green if on else 'A1B2BD');txt(st,230,y,24,green if on else ink,2 if on else 0)
        c.restore()
    left=155+402*sidebar;right=1768-494*side
    txt('Citations',left,374,27,ink,2)
    if t>=11:
        u=E(11,14.9)
        txt(f'{sum(t>11.05+i*.145 for i in range(16))} nodes   ·   {sum(t>11.39+max(i*11%16,j*11%16)*.145+n*.033 for n,(i,j) in enumerate(edges))} links',left+150,373,22,green,1)
    for offset,width,st in [(380,65,'+'),(301,65,'−'),(222,86,'Fit'),(122,122,'Layout')]:
        button(right-offset,339,width,st)
    if t<11:
        layer(1-E(10.37,10.88))
        for i in range(6):
            x=1161+cos(i*pi/3)*84;y=595+sin(i*pi/3)*66
            line(1161,595,x,y,'C0D6D1',3)
            dot(x,y,13,green,.38)
        dot(1161,595,21,green)
        txt('Migration Studies' if t>=8.21 else 'Select a Zotero collection',1161,748,37,ink,2,True)
        txt('16 papers selected' if t>=8.21 else 'Choose a folder from your library',1161,796,25,grey,0,True)
        unlayer()
    else:graph(side)
    if side:
        c.save();c.translate(495*(1-side),0);index();c.restore()
    if t<10.91:
        a=E(7.17,8.08);b=E(8.38,9.05);d=E(9.31,10.12)
        x=655-251*a+633*b+618*d;y=602+166*a-495*b+16*d-64*sin(pi*b)-25*sin(pi*d)
        layer(E(7.11,7.38)*(1-E(10.49,10.91)))
        cursor(x,y,8.21 if t<9 else 9.12 if t<10 else 10.23);unlayer()
    c.restore()
    if 10.23<t<11.32:box(180,963,1560*E(10.23,11.23),6,3,green,1-E(11.1,11.32))

def workflow():
    # The exported note uses wiki links for Cites, plain text for Cited by.
    slide=E(23.15,23.63)
    shift=E(25.34,25.91)
    if t<22.08:
        layer(1-E(21.8,22.08))
        txt('Automatically create one Obsidian note per paper.',960,144+32*(1-E(19.36,19.88)),64,ink,2,True,E(19.36,19.88))
        unlayer()
    elif t<24.94:
        layer(1-E(24.65,24.94))
        heading('Follow citations between notes.',22.08)
        unlayer()
    else:heading('Jump back to Zotero.',24.94)
    a=E(19.39,20)
    transform(960-285*shift,595+50*(1-a),(1.01+.05*a)*(1-.16*shift))
    shadow(-664,-363,1328,726)
    box(-664,-363,1328,726,24,white)
    box(-664,-363,378,726,24,'F3F1F9')
    box(-320,-363,34,726,0,'F3F1F9')
    txt('Obsidian',-617,-286,36,violet,2)
    folder(-616,-232,violet);txt('Migration Studies',-570,-211,24,ink,2)
    for j,i in enumerate([1,4,5,3,0,2]):
        y=-135+j*70
        b=E(19.55+j*.14,19.9+j*.14)
        layer(b)
        if i in (0,2):box(-637,y-42,324,60,10,'E1DBF4',slide if i==2 else 1-slide)
        box(-598,y-21,16,21,2,white,1,violet)
        line(-595,y-14,-585,y-14,violet,1)
        line(-595,y-9,-587,y-9,violet,1)
        active=i==(2 if slide>.5 else 0)
        txt(names[i],-562+19*(1-b),y,25,violet if active else grey,2 if active else 1)
        unlayer()
    for paper,alpha in [(0,1-slide),(2,slide)]:
        if not alpha:continue
        layer(alpha*E(20.18,20.69))
        c.save();c.translate((1-alpha)*(50 if paper else -50),0)
        txt(names[paper],-226,-286,24,violet,2)
        txt(titles[paper],-226,-219,47,ink,2)
        line(-226,-185,603,-185)
        txt('Citation Network',-226,-123,33,ink,2)
        txt('Cites (within collection)',-226,-61,26,ink,1)
        if not paper:
            for k,st in enumerate(['Choi (2008)','Tran (2009)']):
                x=-226+k*209
                b=E(22.52,22.91) if k else 0
                box(x,-39,186,54,9,'EDE9FA')
                box(x,-39,186,54,9,violet,b)
                txt(st,x+93,-4,26,white if b>.5 else violet,1,True)
        else:txt('None',-226,-4,25,grey)
        txt('Cited by (within collection)',-226,82,26,ink,1)
        ids=[0,7,12] if paper else [3,4,5]
        for k,i in enumerate(ids):
            x=-226+k*217
            st=names[i].split()
            txt(st[0]+' ('+st[1]+')',x,138,24,grey,1)
        line(-226,199,603,199)
        txt('Open in Zotero',-226,277,28,violet,1)
        line(-226,285,-35,285,violet,1.5)
        c.restore();unlayer()
    if 21.86<t<25.7:
        u=E(21.86,22.82);v=E(24.14,25)
        layer(E(21.86,22.16)*(1-E(25.33,25.7)))
        cursor(410-321*u-206*v,146-148*u+271*v,23 if t<24 else 25.14);unlayer()
    c.restore()
    if shift:
        transform(1494+550*(1-shift),602,1)
        shadow(-308,-272,616,544)
        box(-308,-272,616,544,22,white)
        txt('Zotero',-269,-209,34,'AE3137',2)
        line(-308,-175,308,-175)
        box(-289,-150,578,85,10,'E7F1FB')
        txt(titles[2],-266,-98,32,ink,2)
        for j,(k,v) in enumerate([('Item Type','Journal Article'),('Author','Tran, Linh'),('Date','2009'),('Collection','Migration Studies')]):
            txt(k,-265,4+j*69,23,grey,1)
            txt(v,-75,4+j*69,24,ink,1)
        c.restore()

def end():
    u=E(26,27.38)
    for i in range(30):
        h=i*pi/15+.04*(t-26)
        pts=[]
        for k in [0,1,2]:
            j=(i+k)%30;v=h+k*pi/15
            d=1+.113*sin(28*j)+.3*E(26.45,29.85)
            pts.append((960+894*d*cos(v),540+464*d*sin(v)))
        for p in pts[1:]:line(*pts[0],*p,green,2,.18)
        dot(*pts[0],7+i%4*4,violet if i%2 else green,.32)
    transform(960,403+27*(1-u),.7+.3*u)
    icon(-104,-104,208);c.restore()
    z=E(26.52,27.36)
    txt('Citation Network Builder',960,653+36*(1-z),90,ink,2,True,z)
    z=E(27.08,27.82)
    txt('See how your papers connect.',960,740+28*(1-z),42,green,1,True,z)
def render(time):
    global t
    # Preserve the first title, condense the question and network layout.
    t=time+.8*ease((time-3.58)/2.56)+1.6*ease((time-10.3)/4.78)
    buf[:]=bg;surf.mark_dirty()
    if t<6.94:
        transform(960,540,1+.17*E(6.26,6.94));c.translate(-960,-540);intro();c.restore()
        if t>6.26:box(0,0,W,H,0,'F5F9F7',E(6.26,6.94))
    elif t<21.8:
        transform(960,540+65*(1-E(6.94,7.6)),1);c.translate(-960,-540);demo();c.restore()
        if t<7.44:box(0,0,W,H,0,'F5F9F7',1-E(6.94,7.44))
        if t>21.36:box(0,0,W,H,0,'F5F9F7',E(21.36,21.8))
    elif time<27.18:
        t=time
        workflow()
        if t<19.82:box(0,0,W,H,0,'F5F9F7',1-E(19.4,19.82))
        if t>26.85:box(0,0,W,H,0,'F5F9F7',E(26.85,27.18))
    else:
        t=26.13+(time-27.18)*3.87/2.82
        end()
        if t<26.55:box(0,0,W,H,0,'F5F9F7',1-E(26.13,26.55))
    surf.flush();return buf
def preview():
    from PIL import Image
    out=Image.new('RGB',(1440,2025))
    for i,time in enumerate([2.7,4.92,8.44,13.88,17.8,21.24,22.94,24.08,26.45,29.12]):
        frame=Image.fromarray(render(time)[:,:,[2,1,0]]).resize((720,405),Image.Resampling.LANCZOS)
        out.paste(frame,(i%2*720,i//2*405))
    out.save('preview.jpg',quality=91)
def movie():
    from music import score
    score()
    cmd=[ff.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r','30','-i','-','-i','score.wav','-c:v','libx264','-preset','veryfast','-crf','16','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart','Citation-Network-Builder-v2.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(900):proc.stdin.write(render(i/30))
    if proc.returncode:raise RuntimeError('Encoding failed')
if __name__=='__main__':
    if '--preview' in sys.argv:preview()
    else:movie()
