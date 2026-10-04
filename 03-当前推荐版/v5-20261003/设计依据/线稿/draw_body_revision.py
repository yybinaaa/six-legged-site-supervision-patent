from pathlib import Path
import math, json, hashlib

OUT=Path(__file__).resolve().parent

class SVG:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="white"/><g stroke="black" fill="none" stroke-linejoin="round" stroke-linecap="round">']
    def add(self,s): self.items.append(s)
    def line(self,a,b,w=3,dash=None):
        self.path([a,b],w,dash)
    def path(self,pts,w=3,dash=None,fill='none'):
        d='M '+' L '.join(f'{x:.2f} {y:.2f}' for x,y in pts)
        self.add(f'<path d="{d}" stroke-width="{w}" fill="{fill}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def poly(self,pts,w=3,fill='white'):
        self.add('<polygon points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+f'" stroke-width="{w}" fill="{fill}"/>')
    def rect(self,x,y,w,h,r=0,sw=3,fill='white',dash=None):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke-width="{sw}" fill="{fill}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def circle(self,x,y,r,sw=3,fill='white'):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" stroke-width="{sw}" fill="{fill}"/>')
    def ellipse(self,x,y,rx,ry,sw=3):
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" stroke-width="{sw}" fill="white"/>')
    def text(self,x,y,s,size=33,anchor='start'):
        self.add(f'<text x="{x}" y="{y}" fill="black" stroke="none" text-anchor="{anchor}" font-family="Arial,sans-serif" font-size="{size}">{s}</text>')
    def label(self,n,x,y,target,elbow=None,side='left',size=33):
        self.text(x,y,str(n),size, 'start' if side=='left' else 'end')
        a=(x+(len(str(n))*size*.62+10) if side=='left' else x-len(str(n))*size*.62-10,y-size*.32)
        pts=[a]+([elbow] if elbow else [])+[target]
        self.path(pts,1.9)
        self.circle(*target,2.6,0,'black')
    def finish(self,name):
        p=OUT/(name+'.svg')
        p.write_text('\n'.join(self.items)+ '</g></svg>\n',encoding='utf-8')
        return p

def iso(cx,cy,scale=1,rear=False):
    sg=-1 if rear else 1
    return lambda v:(cx+scale*sg*(.85*v[0]+.65*v[1]),cy+scale*(sg*(.30*v[0]-.40*v[1])-.88*v[2]))

def face(s,p,verts,w=3):s.poly([p(a) for a in verts],w)
def wire(s,p,verts,w=3,dash=None):s.path([p(a) for a in verts],w,dash)
def loop(s,p,c,r,plane='xy',w=3):
    q=[]
    for i in range(48):
        a=i*math.tau/48
        x,y,z=c
        if plane=='xy':x+=r*math.cos(a);y+=r*math.sin(a)
        elif plane=='xz':x+=r*math.cos(a);z+=r*math.sin(a)
        else:y+=r*math.cos(a);z+=r*math.sin(a)
        q.append(p((x,y,z)))
    s.poly(q,w)

def cylinder(s,p,x,y,z,r,h):
    a,b=p((x,y,z)),p((x,y,z+h))
    # Vertical walls and accurately projected circular top.
    aa=p((x-r,y,z));ab=p((x+r,y,z));ba=p((x-r,y,z+h));bb=p((x+r,y,z+h))
    s.poly([aa,ab,bb,ba],2.8)
    loop(s,p,(x,y,z),r,'xy',2)
    loop(s,p,(x,y,z+h),r,'xy',3)

def limb(s,a,b,width=16):
    dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy)
    nx,ny=-dy/l*width/2,dx/l*width/2
    s.poly([(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],3)
    s.line((a[0]+nx*.48,a[1]+ny*.48),(b[0]+nx*.48,b[1]+ny*.48),1.5)
    s.circle(*a,width*.58,3);s.circle(*a,width*.22,1.6)
    s.circle(*b,width*.58,3);s.circle(*b,width*.22,1.6)

def leg(s,p,side,y):
    dy=-55 if y<0 else 55 if y>0 else 0
    h=(side*157,y,116);c=(side*204,y+dy*.3,112)
    k=(side*256,y+dy,153);f=(side*319,y+dy*1.65,28)
    foot=[]
    for i in range(8):
        a=math.tau*i/8
        foot.append((f[0]+30*math.cos(a),f[1]+26*math.sin(a),7))
    top=[(x,y,23) for x,y,z in foot]
    for i in range(8):face(s,p,[foot[i],foot[(i+1)%8],top[(i+1)%8],top[i]],2)
    face(s,p,top,3)
    limb(s,p(h),p(c),19)
    limb(s,p(c),p(k),20)
    limb(s,p(k),p(f),20)
    # Narrow second plate visually distinguishes articulated links from sticks.
    for q in [c,k]:s.circle(*p(q),12,2.6);s.circle(*p(q),4.5,1.5)

def body(s,p,rear=False,base=True):
    # Box top, broad planar wall and recessed side grip follow the new reference.
    side=-150 if rear else 150
    end=125 if rear else -125
    face(s,p,[(side,-125,135),(side,125,135),(side,125,375),(side,-125,375)],3.6)
    face(s,p,[(-150,end,135),(150,end,135),(150,end,375),(-150,end,375)],3.6)
    face(s,p,[(-150,-125,375),(150,-125,375),(150,125,375),(-150,125,375)],3.6)
    # Bevel seams and screw heads.
    wire(s,p,[(-144,end,144),(144,end,144),(144,end,366),(-144,end,366),(-144,end,144)],1.8)
    for x in [-134,0,134]:
        for z in [151,358]:loop(s,p,(x,end*1.004,z),2.4,'xz',1.5)
    for z in [215,285]:
        for x in [-134,134]:loop(s,p,(x,end*1.004,z),2.4,'xz',1.5)
    face(s,p,[(side,-54,214),(side,54,214),(side,54,295),(side,-54,295)],2.8)
    face(s,p,[(side*1.001,-46,224),(side*1.001,46,224),(side*1.001,46,283),(side*1.001,-46,283)],2)
    wire(s,p,[(side*1.002,-40,276),(side*1.002,40,276),(side*1.002,40,265),(side*1.002,-40,265),(side*1.002,-40,276)],3)
    for yy in [-47,47]:
        for zz in [221,288]:loop(s,p,(side*1.003,yy,zz),2.0,'yz',1.2)
    if base:
        face(s,p,[(-165,end*1.08,111),(165,end*1.08,111),(165,end*1.08,135),(-165,end*1.08,135)],3.6)
        face(s,p,[(side*1.10,-135,111),(side*1.10,135,111),(side*1.10,135,135),(side*1.10,-135,135)],3.6)
    # Two circular covers and one short rod, with no old detection head.
    cylinder(s,p,-83,-9,375,18,10);cylinder(s,p,83,-9,375,18,10)
    cylinder(s,p,0,32,375,9,10);cylinder(s,p,0,32,385,4,52)
    if rear:
        face(s,p,[(-119,126,171),(119,126,171),(119,126,317),(-119,126,317)],3)
        face(s,p,[(-108,128,181),(108,128,181),(108,128,307),(-108,128,307)],2.4)
        for x in [-113,113]:
            for z in [177,244,312]:loop(s,p,(x,129,z),2.3,'xz',1.2)
        # Cover is hinged to the rear wall and raised over the display.
        face(s,p,[(-137,127,335),(137,127,335),(137,185,329),(-137,185,329)],3)
        face(s,p,[(-137,127,335),(-137,185,329),(-137,185,319),(-137,127,325)],2)
        face(s,p,[(137,127,335),(137,185,329),(137,185,319),(137,127,325)],2)
        for x in [-95,95]:face(s,p,[(x-16,126,325),(x+16,126,325),(x+16,142,341),(x-16,142,341)],2.6)
    else:
        face(s,p,[(-93,-127,225),(93,-127,225),(93,-127,291),(-93,-127,291)],3)
        for x in [-52,52]:
            loop(s,p,(x,-129,256),17,'xz',2.5)
            loop(s,p,(x,-130,256),11,'xz',2)
            loop(s,p,(x,-131,256),5.5,'xz',1.4)
        for x in [-85,85]:
            for z in [232,285]:loop(s,p,(x,-129,z),2,'xz',1.3)
        face(s,p,[(-114,-126,307),(114,-126,307),(114,-165,303),(-114,-165,303)],3)
        face(s,p,[(-114,-126,307),(-114,-165,303),(-114,-165,283),(-114,-126,290)],2)
        face(s,p,[(114,-126,307),(114,-165,303),(114,-165,283),(114,-126,290)],2)
        face(s,p,[(-140,-136,141),(140,-136,141),(140,-141,158),(-140,-141,158)],2.6)
        loop(s,p,(-120,-129,192),8,'xz',2.6)
        face(s,p,[(108,-129,260),(129,-129,260),(129,-129,286),(108,-129,286)],2)
        for z in [266,272,278]:wire(s,p,[(112,-130,z),(124,-130,z)],1.3)

def robot(s,p,rear=False):
    far=1 if rear else -1
    for y in [105,0,-105]:leg(s,p,far,y)
    body(s,p,rear)
    for y in [105,0,-105]:leg(s,p,-far,y)

def top_robot(s,cx,cy,k=.95):
    p=lambda v:(cx+k*v[0],cy+k*v[1])
    for side in [-1,1]:
        for y in [-105,0,105]:
            dy=-75 if y<0 else 75 if y>0 else 0
            h=(side*163,y,0);c=(side*204,y+dy*.3,0);n=(side*255,y+dy,0);f=(side*319,y+dy*1.65,0)
            s.circle(*p(f),27,3);s.circle(*p(f),19,1.6)
            limb(s,p(h),p(c),19);limb(s,p(c),p(n),21);limb(s,p(n),p(f),21)
    s.rect(cx-165*k,cy-135*k,330*k,270*k,5,3.6)
    s.rect(cx-150*k,cy-125*k,300*k,250*k,3,3.6)
    s.rect(cx-143*k,cy-118*k,286*k,236*k,1,1.8)
    s.rect(cx-114*k,cy-164*k,228*k,39*k,1,3)
    s.rect(cx-137*k,cy+125*k,274*k,49*k,1,3)
    for x in [-95,95]:s.rect(cx+(x-16)*k,cy+129*k,32*k,18*k,2,2)
    for x in [-83,83]:s.circle(cx+x*k,cy-9*k,18*k,3);s.circle(cx+x*k,cy-9*k,13*k,1.4)
    s.circle(cx,cy+32*k,9*k,3);s.circle(cx,cy+32*k,4*k,1.8)
    for x in [-136,136]:
        for y in [-111,0,111]:s.circle(cx+x*k,cy+y*k,2.5,1.3)

def fig1():
    s=SVG(1500,1530)
    p=iso(390,530,.75);r=iso(1110,530,.75,True)
    robot(s,p);robot(s,r,True)
    s.label(62,238,105,p((-83,-9,385)),(292,145))
    s.label(1,105,252,p((-136,-125,350)),(196,242))
    s.label(66,45,345,p((-105,-155,303)),(152,327))
    s.label(4,40,425,p((-52,-131,256)),(159,403))
    s.label(15,35,548,p((-120,-129,192)),(150,537))
    s.label(16,35,635,p((-110,-141,151)),(168,624))
    s.label(17,731,470,p((120,-130,275)),(624,459),'right')
    s.label(65,731,306,p((150,-30,271)),(635,305),'right')
    s.label(3,674,731,p((297,-168,76)),(609,711),'right')
    s.label(60,817,334,r((110,178,329)),(902,323))
    s.label(58,817,580,r((100,130,235)),(895,569))
    s.label(65,1445,350,r((-150,22,260)),(1345,339),'right')
    top_robot(s,750,1187,.93)
    s.label(3,1220,1235,(750+319*.93,1187),(1110,1224),'right')
    s.label(62,465,930,(750-83*.93,1187-9*.93),(583,978))
    s.label(2,1150,1040,(750+163*.93,1187-125*.93),(1050,1030),'right')
    s.label(60,720,1480,(750,1187+174*.93),(750,1437))
    return s.finish('figure1')

def fig4():
    s=SVG(1200,1440)
    p=iso(600,625,1.2,True);body(s,p,True,False)
    s.label(62,240,88,p((83,-9,385)),(400,130))
    s.label(61,60,250,p((95,134,335)),(255,239))
    s.label(60,60,350,p((110,178,329)),(260,339))
    s.label(59,60,443,p((118,129,250)),(260,432))
    s.label(58,60,550,p((80,130,230)),(270,539))
    s.label(65,1100,460,p((-150,5,266)),(1000,449),'right')
    s.label(1,60,640,p((130,126,155)),(250,625))
    # Rear screen edge and hinged cover, local side section; interior is right.
    s.rect(230,838,28,452,0,3.5)
    s.rect(228,952,33,259,0,0,'white')
    s.path([(230,952),(230,838),(258,838),(258,952)],3.5)
    s.path([(230,1211),(230,1290),(258,1290),(258,1211)],3.5)
    s.rect(242,952,81,259,5,3) # display module passes the rear-wall aperture
    s.rect(217,942,17,279,2,3) # rear exterior screen pressure frame
    s.line((238,958),(238,1205),2.1)
    s.rect(234,944,8,11,0,2.2)
    s.rect(234,1209,8,12,0,2.2)
    for yy in [958,1206]:s.path([(209,yy),(277,yy)],2);s.circle(209,yy,5,1.5)
    s.rect(220,853,68,22,2,2.6)
    s.circle(233,864,14,3);s.circle(233,864,6,1.5)
    s.poly([(231,850),(97,797),(90,812),(226,870)],3)
    s.path([(97,797),(91,787),(83,808),(90,812)],2)
    s.label(60,58,756,(107,801),(75,773))
    s.label(61,435,842,(239,864),(333,837),'right')
    s.label(1,435,911,(255,908),(333,900),'right')
    s.label(59,70,1045,(220,1020),(153,1034))
    s.label(58,435,1155,(298,1125),(354,1144),'right')
    s.label(44,435,1270,(238,1216),(354,1259),'right')
    # Sealed roof receiver installation: rigid seating, through-roof gland, cable.
    s.rect(699,1056,290,25,0,3.5)
    s.rect(726,1018,238,36,3,3)
    s.rect(767,923,157,74,9,3)
    s.ellipse(845,923,78,18,3)
    s.rect(819,998,53,59,1,3)
    s.rect(807,1011,77,13,1,2.5)
    s.rect(811,1054,69,17,1,2.5)
    s.rect(817,1082,57,16,1,2.5)
    for x in [746,944]:
        s.path([(x,1007),(x,1066)],2.1)
        s.rect(x-8,1007,16,8,1,2)
    s.path([(845,997),(845,1115),(856,1146),(862,1180),(843,1228),(843,1290)],3)
    s.path([(853,1098),(853,1114),(864,1144),(870,1180),(851,1228),(851,1290)],1.5)
    s.label(62,1100,911,(913,939),(1031,900),'right')
    s.label(63,1100,992,(956,1030),(1041,990),'right')
    s.label(64,1100,1148,(873,1089),(1020,1134),'right')
    s.label(57,1100,1266,(866,1198),(1030,1255),'right')
    s.label(1,623,1108,(709,1069),(669,1100))
    return s.finish('figure4')

def fig5():
    s=SVG(1200,1460)
    # Front elevation, with actual box seams, lens windows and sheltering eave.
    s.rect(303,148,594,445,7,3.8)
    s.rect(320,166,560,410,2,1.8)
    s.rect(286,593,628,32,3,3.6)
    s.poly([(374,255),(826,255),(856,285),(344,285)],3)
    s.poly([(344,285),(374,255),(374,313),(344,326)],2.6)
    s.poly([(826,255),(856,285),(856,326),(826,313)],2.6)
    s.rect(406,307,388,151,3,3.2)
    s.rect(418,319,364,127,1,2)
    for x in [502,698]:
        s.circle(x,380,40,3);s.circle(x,380,29,2.6);s.circle(x,380,14,1.7)
    for x in [426,774]:
        for y in [325,440]:s.circle(x,y,3.8,1.8)
    for x in [333,867]:
        for y in [180,315,558]:s.circle(x,y,3,1.6)
    for x in [460,740]:s.circle(x,180,3,1.6);s.circle(x,558,3,1.6)
    s.label(66,55,225,(376,270),(208,214))
    s.label(42,55,364,(414,343),(207,352))
    s.label(4,55,451,(500,389),(209,440))
    s.label(1,1100,215,(883,193),(993,204),'right')
    s.label(2,1100,615,(891,612),(988,604),'right')
    # Common rigid plate: two lenses at one height; locating pins mate to bracket.
    s.rect(125,916,364,186,3,3)
    for x in [209,393]:
        s.rect(x-44,941,88,114,4,2.6)
        s.circle(x,994,28,2.6);s.circle(x,994,16,1.5)
        for dx in [-37,37]:
            for yy in [950,1045]:s.circle(x+dx,yy,2.4,1.3)
    s.circle(148,943,6.5,2.2)
    s.poly([(465,1058),(472,1065),(465,1072),(458,1065)],2.2)
    s.rect(147,1102,319,17,1,2.6)
    s.path([(166,1119),(166,1258),(148,1258),(148,1119)],2.6)
    s.path([(447,1119),(447,1258),(465,1258),(465,1119)],2.6)
    s.rect(132,1258,350,23,1,3)
    s.label(40,30,850,(137,929),(105,871))
    s.label(41,30,975,(148,943),(110,964))
    s.label(41,580,1110,(465,1065),(520,1099),'right')
    s.label(22,30,1230,(160,1201),(105,1219))
    s.label(2,550,1350,(465,1270),(493,1339),'right')
    # Front wall optical-window side section. Interior is to the right.
    s.rect(793,825,26,470,0,3.5)
    # Front-wall opening at optical axis, not a wall obstructing the camera.
    s.rect(790,955,34,123,0,0,'white')
    s.path([(793,825),(793,955),(819,955)],3.5)
    s.path([(793,1078),(793,1295),(819,1295),(819,1078)],3.5)
    # Common mount and camera held behind the sealed front window.
    s.rect(907,935,18,174,0,3)
    s.rect(835,976,72,83,4,3)
    s.rect(816,989,19,57,2,2.6)
    s.rect(787,967,20,98,1,2.2) # gasket ring sectional lips
    s.rect(783,986,26,60,0,0,'white')
    s.path([(787,967),(807,967),(807,985),(787,985),(787,967)],2.2)
    s.path([(787,1046),(807,1046),(807,1065),(787,1065),(787,1046)],2.2)
    s.rect(762,953,25,124,1,3)
    s.rect(763,975,24,81,0,0,'white')
    s.path([(762,953),(787,953),(787,975),(762,975),(762,953)],3)
    s.path([(762,1056),(787,1056),(787,1077),(762,1077),(762,1056)],3)
    s.line((774,975),(774,1056),2.1) # protective window edge
    s.path([(925,1069),(992,1069),(992,1295)],3)
    s.path([(925,1087),(974,1087),(974,1295)],3)
    s.rect(746,1295,310,24,0,3.5)
    for yy in [952,1091]:
        s.line((906,yy),(947,yy),2.1)
        s.circle(946,yy,4,1.8)
    # Cable enters the box through an adjacent sealed wall penetration.
    s.rect(777,1160,54,22,1,2.6)
    s.rect(790,1153,28,36,1,2.6)
    s.path([(907,1016),(959,1016),(1028,1099),(1028,1210)],2.2)
    s.path([(706,1171),(777,1171),(831,1171),(870,1171),(905,1150)],2.2)
    s.path([(793,883),(706,861),(701,878),(792,903)],3)
    s.label(66,620,780,(724,868),(690,800))
    s.label(1,1103,841,(814,862),(1010,830),'right')
    s.label(40,1103,930,(916,944),(1010,919),'right')
    s.label(4,1103,1010,(889,1000),(1010,997),'right')
    s.label(44,633,929,(796,977),(723,918))
    s.label(42,633,1078,(772,1067),(722,1067))
    s.label(64,634,1201,(802,1171),(719,1190))
    s.label(57,1143,1213,(1028,1208),(1100,1203),'right')
    s.label(22,1103,1324,(984,1266),(1010,1310),'right')
    return s.finish('figure5')

def node(s,n,x,y,w=90,h=52):
    s.rect(x-w/2,y-h/2,w,h,5,2.7)
    s.text(x,y+11,str(n),34,'middle')

def elec(s,pts,power=False):s.path(pts,2.4,'12 7' if power else '5 7')

def fig6():
    s=SVG(1200,1730)
    s.rect(250,152,700,520,10,3.8)
    s.rect(270,174,660,478,4,2.1)
    s.rect(250,672,700,23,2,3.5)
    # Thermal wall remains vertical, in direct contact with the computing board.
    s.rect(277,202,28,245,0,3)
    for y in range(211,441,22):s.line((277,y),(305,y+16),1.3)
    s.rect(318,216,244,218,6,3)
    s.rect(351,253,125,113,3,2.5)
    for x in range(334,550,18):
        s.line((x,229),(x,244),1.4);s.line((x,406),(x,421),1.4)
    for y in range(262,368,18):s.line((336,y),(350,y),1.4);s.line((478,y),(495,y),1.4)
    for x in [330,550]:
        for y in [229,421]:s.circle(x,y,3.2,1.5)
    s.rect(652,229,231,164,6,3)
    s.rect(686,267,90,68,3,2.2)
    for x in [802,827,852]:s.rect(x,244,12,13,1,1.8);s.rect(x,365,12,13,1,1.8)
    s.rect(193,218,52,212,0,3)
    for y in range(221,427,20):s.rect(158,y,35,7,0,1.7)
    s.line((245,238),(277,238),5);s.line((245,412),(277,412),5)
    s.rect(305,231,13,22,0,2);s.rect(305,405,13,22,0,2)
    # Battery occupies the lower level on horizontal side-withdrawal rails.
    s.rect(345,489,509,19,2,3);s.rect(345,611,509,19,2,3)
    s.rect(367,516,469,84,6,3)
    for x in [485,602,719]:s.line((x,525),(x,590),1.8)
    s.rect(388,542,38,27,3,2);s.rect(824,542,24,34,2,2)
    s.path([(368,520),(352,509),(848,509),(835,520)],2)
    s.path([(368,594),(352,611),(848,611),(835,594)],2)
    s.rect(940,488,18,146,2,2.4)
    s.rect(734,655,41,16,2,2.2)
    # Front camera, rear display and receivers are separate from control layout.
    s.rect(905,200,58,230,2,3);s.rect(965,214,15,201,0,2)
    s.rect(513,137,104,15,2,2.5);s.ellipse(565,137,52,11,2.5)
    s.rect(727,137,104,15,2,2.5);s.ellipse(779,137,52,11,2.5)
    s.rect(666,73,8,67,2,2.5);s.rect(660,140,20,12,2,2.5)
    s.rect(180,459,73,63,3,2.7)
    for x in [200,232]:s.circle(x,490,10,2.1);s.circle(x,490,4,1.3)
    s.rect(253,550,38,43,3,2.8);s.circle(272,571,13,2.6)
    s.rect(300,702,600,21,5,3)
    s.label(1,70,191,(252,178),(155,180))
    s.label(13,70,266,(284,223),(163,255))
    s.label(10,70,347,(353,308),(166,336))
    s.label(14,70,452,(172,409),(124,440))
    s.label(4,70,528,(200,490),(134,515))
    s.label(15,70,598,(271,571),(169,587))
    s.label(2,70,688,(259,683),(155,677))
    s.label(62,1098,60,(780,137),(974,49),'right')
    s.label(58,1098,234,(971,260),(1020,223),'right')
    s.label(11,1098,357,(865,319),(991,346),'right')
    s.label(18,1098,490,(843,498),(1000,479),'right')
    s.label(12,1098,590,(828,564),(1000,579),'right')
    s.label(19,1098,666,(762,663),(987,655),'right')
    s.label(16,1098,739,(883,713),(1000,728),'right')
    # Electrical topology: dashed feed and signal interfaces, separate brake exits.
    # Positions are deliberately staggered to leave uncluttered wire corridors.
    node(s,10,550,870);node(s,11,550,1190)
    node(s,12,180,1450)
    for n,y in [(15,1060),(16,1155),(19,1250),(37,1345)]:node(s,n,170,y)
    for n,y in [(4,820),(58,920),(62,1020),(17,1120)]:node(s,n,950,y)
    node(s,35,950,1290);node(s,36,950,1400)
    node(s,38,550,1520);node(s,48,900,1520)
    # Compute unit gets its own supply branch from the battery.
    elec(s,[(135,1450),(60,1450),(60,778),(550,778),(550,844)],True)
    # Controller's retained logic supply branch.
    elec(s,[(225,1438),(310,1438),(310,1338),(520,1338),(520,1216)],True)
    # Actuator supply has its own route around the lower edge.
    elec(s,[(180,1476),(180,1620),(1100,1620),(1100,1290),(995,1290)],True)
    elec(s,[(1100,1400),(995,1400)],True)
    # Data/measurement/display branch.
    elec(s,[(595,870),(750,870),(750,820),(905,820)])
    elec(s,[(750,870),(750,1120),(905,1120)])
    elec(s,[(750,920),(905,920)]);elec(s,[(750,1020),(905,1020)])
    elec(s,[(550,896),(550,1164)])
    s.path([(544,909),(550,896),(556,909)],1.8)
    s.path([(544,1151),(550,1164),(556,1151)],1.8)
    # Discrete inputs enter different controller interfaces.
    elec(s,[(215,1060),(376,1060),(376,1170),(505,1170)])
    elec(s,[(215,1155),(346,1155),(346,1185),(505,1185)])
    elec(s,[(215,1250),(397,1250),(397,1198),(505,1198)])
    elec(s,[(215,1345),(278,1345),(278,1290),(430,1290),(430,1210),(505,1210)])
    # Drive interface and two electrically independent brake branches.
    elec(s,[(595,1190),(768,1190),(768,1290),(905,1290)])
    elec(s,[(768,1290),(768,1400),(905,1400)])
    elec(s,[(550,1216),(550,1494)])
    elec(s,[(580,1216),(580,1460),(900,1460),(900,1494)])
    return s.finish('figure6')

if __name__=='__main__':
    for fn in [fig1,fig4,fig5,fig6]:
        p=fn()
        dest=OUT/('图'+p.stem[-1]+'.svg')
        p.replace(dest)
        print(dest)
