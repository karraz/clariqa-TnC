import sys,subprocess,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from timing import *
F=lambda s,w=700:ImageFont.truetype(f'../audio/Fredoka{w}.ttf',s)
WD="""Di .08 .16|kota .24 .48|ini, .56 1.16|ada 1.36 1.6|berjuta 1.72 2.32|orang. 2.4 3.12|Tapi 3.44 3.84|tak 4.16 4.32|seorang 4.4 4.8|pun 4.88 4.96|tahu 5.04 5.2|nama 5.32 5.44|aku. 5.64 6.04|Aku 6.32 6.48|datang 6.56 6.88|dengan 6.92 7.12|satu 7.16 7.44|beg... 7.52 8.24|dan 8.32 8.4|satu 8.48 8.72|janji 8.8 9.28|pada 9.36 9.52|mak. 9.64 9.92|“NAMA 10.4 10.72|okey 10.8 11.12|je, 11.2 11.387|mak.” 11.493 11.68|Hari-hari, 12.16 12.96|tren 13.12 13.44|yang 13.52 13.6|sama. 13.68 14.32|Bahu 14.56 15.04|berlaga 15.12 15.52|bahu. 15.56 16.08|Tapi 16.48 16.88|tak 17.12 17.28|ada 17.36 17.44|siapa 17.48 17.84|pun 17.92 18|yang 18.08 18.16|pandang. 18.2 18.72|Sampai 19.2 19.44|satu 19.52 19.68|malam, 19.76 20.32|hujan 20.64 20.96|lebat. 21.04 21.68|Aku 21.92 22.08|singgah 22.16 22.56|di 22.6 22.64|sebuah 22.72 22.96|warung. 23.08 23.44|Pakcik 23.747 24|tu 24.08 24.16|letak 24.28 24.48|teh 24.52 24.64|tarik 24.76 24.96|depan 25.04 25.2|aku, 25.28 25.76|lalu 25.8 26|tanya... 26.04 26.8|“Nama 26.84 27.12|siapa, 27.2 27.56|dik?” 27.6 27.92|“NAMA. 28.528 28.96|NAMA 29.36 29.6|PENUH.” 29.68 30.36|Esoknya, 30.56 31.36|aku 31.44 31.6|datang 31.68 32|lagi. 32.08 32.4|Belum 32.72 32.96|sempat 33.04 33.28|duduk, 33.36 33.84|dia 33.92 34|dah 34.04 34.16|senyum. 34.24 34.64|“NAMA! 35.017 35.84|Teh 36.08 36.16|tarik 36.24 36.44|kurang 36.48 36.64|manis, 36.72 37.04|kan?” 37.16 37.36|Malam 37.747 38|tu, 38.08 38.4|aku 38.72 38.88|telefon 39 39.28|mak. 39.36 39.68|Dan 40.08 40.16|kali 40.24 40.48|ni, 40.56 40.8|aku 41.12 41.28|tak 41.32 41.44|tipu. 41.52 41.92|“NAMA 42.32 42.64|okey, 42.72 43|mak.” 43.04 43.36|Di 43.827 43.84|kota 43.92 44.16|ini, 44.24 44.88|kadang-kadang 44.96 45.6|kita 45.84 46|cuma 46.08 46.32|perlukan 46.4 46.72|seorang... 46.8 47.68|yang 47.76 47.84|ingat 48 48.32|nama 48.4 48.56|kita. 48.64 49.28"""
W=[(a.split()[0],T(float(a.split()[1])),T(float(a.split()[2]))) for a in WD.split('|')]
PH="3 3 4 3|3 2 3 2|4|1 3 3 3 2 2|3 2 2 3|3 2 2 2 3|1 2|1 3 3 3|1 2 3|2 3 3 3|3|3 1 3 1 2 2"
G=[];g=0
for c in PH.replace('|',' ').split():G.append(W[g:g+int(c)]);g+=int(c)
assert g==len(W),(g,len(W))
G=[(max(0,x[0][1]-.06),min(x[-1][2]+.35,G[i+1][0][1]-.06 if i+1<len(G) else 99),x) for i,x in enumerate(G)]
YY=dict(crowd=905,final=700);YEL=(255,205,48);DK=(24,20,28)
def shot(t):
    for n,a,b in SHOTS:
        if a<=t<b:return n
    return 'final'
def text(im,s,x,y,f,col,st,anchor='lm',ex=0):
    d=ImageDraw.Draw(im)
    for k in range(ex,0,-1):d.text((x,y+k),s,font=f,fill=DK,anchor=anchor,stroke_width=st,stroke_fill=DK)
    d.text((x,y),s,font=f,fill=col,anchor=anchor,stroke_width=st,stroke_fill=DK)
def ease(x):x=max(0,min(1,x));return 1-(1-x)**3
def back(x):
    x=max(0,min(1,x));c=1.9;return 1+(c+1)*(x-1)**3+c*(x-1)**2
def layer(im,fn,sc=1,al=1,cy=0):
    L=Image.new('RGBA',im.size,(0,0,0,0));fn(L)
    if sc!=1:
        w,h=im.size;L=L.transform(L.size,Image.AFFINE,(1/sc,0,w/2*(1-1/sc),0,1/sc,cy*(1-1/sc)),Image.BICUBIC)
    if al<1:L.putalpha(L.getchannel('A').point(lambda v:int(v*al)))
    im.paste(L,(0,0),L)
STARTS=[(n,math.ceil(a*12-1e-3)/12) for n,a,_ in SHOTS]
WH={n:(1 if i%2 else -1) for i,(n,_) in enumerate(STARTS) if n not in('name','mak','crowd')}
def whip(im,t):
    for i,(n,a) in enumerate(STARTS):
        if n not in WH:continue
        d=t-a
        if -4/24-.001<=d<4/24-.001:
            k=round(d*24);p={-4:.05,-3:.16,-2:.42,-1:.85,0:.85,1:.42,2:.16,3:.05}[k]*WH[n]
            sh=int(p*520)*(1 if k<0 else -1);b=int(abs(p)*330)
            x=np.asarray(im).astype('f4');x=np.concatenate([x[:,::-1],x,x[:,::-1]],1)
            if b>2:
                c=np.cumsum(x,1);y=(c[:,b:]-c[:,:-b])/b;o=b//2
            else:y=x;o=0
            s=1080-sh-o;return Image.fromarray(y[:,s:s+1080].clip(0,255).astype('u1'))
    return im
def frame(n):
    t=n/24;p=f'fr/{n//2:04d}.png'
    im=Image.open(p).convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,45,2))
    im=whip(im,t);s=shot(t)
    if t<3.5:
        def ti(L):
            text(L,'DI KOTA',540,330,F(214),YEL,12,'mm',14);text(L,'INI',540,535,F(214),(255,255,255),12,'mm',14)
            text(L,'sebuah kisah NAMA PENUH',540,690,F(52,600),(255,255,255),6,'mm',3)
        layer(im,ti,1+.05*math.exp(-t*9),1-ease((t-3.2)/.25),450)
    for a,b,ws in G:
        if a<=t<b:
            big=any('PENUH' in w[0] for w in ws);f=F(112 if big else 78);y=YY.get(s,1390)
            def cp(L):
                sp=f.getlength(' ');ww=[f.getlength(w[0]) for w in ws];x=540-(sum(ww)+sp*(len(ws)-1))/2
                for w,l in zip(ws,ww):
                    on=w[1]-.04<=t and (t<w[2]+.08 or w is ws[-1] or t<ws[ws.index(w)+1][1]-.04)
                    text(L,w[0],x,y,f,YEL if on or big else (255,255,255),9,'lm',6);x+=l+sp
            layer(im,cp,.86+.14*back((t-a)/.16),1,y);break
    te=T(49.28)+.35
    if t>te:
        def en(L):
            text(L,'Siapa yang ingat',540,330,F(108),(255,255,255),10,'mm',9);text(L,'nama kau?',540,465,F(150),YEL,11,'mm',11)
        layer(im,en,.8+.2*back((t-te)/.3),ease((t-te)/.15),400)
        if t>te+.8:layer(im,lambda L:text(L,'Di Kota Ini  •  NAMA PENUH',540,625,F(54,600),(255,255,255),6,'mm',3),1,ease((t-te-.8)/.25))
    return im
if __name__=='__main__':
    if sys.argv[1]=='still':
        ims=[frame(int(x)).resize((360,640)) for x in sys.argv[2].split(',')];o=Image.new('RGB',(360*len(ims),640))
        for i,x in enumerate(ims):o.paste(x,(i*360,0))
        o.save('still.png')
    else:
        a,b,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
        q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for n in range(a,b):q.stdin.write(frame(n).tobytes())
        q.stdin.close();q.wait()
