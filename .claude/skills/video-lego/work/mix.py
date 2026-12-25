import subprocess,numpy as np
from timing import *
SR=48000;A='../audio/'
def load(f):
    r=subprocess.run(['ffmpeg','-loglevel','error','-i',A+f+'.mp3','-f','f32le','-ar',str(SR),'-ac','2','-'],capture_output=True,check=True).stdout
    return np.frombuffer(r,'f4').reshape(-1,2).copy()
N=int(END*SR);out=np.zeros((N,2),'f4')
def fade(x,i,o):
    x=x.copy();a=int(i*SR);b=int(o*SR)
    if a:x[:a]*=np.linspace(0,1,a)[:,None]
    if b:x[-b:]*=np.linspace(1,0,b)[:,None]
    return x
def put(x,t,g=1):
    s=int(t*SR);
    if s<0:x=x[-s:];s=0
    e=min(N,s+len(x));out[s:e]+=x[:e-s]*g
vo=load('vo');edges=[0]+[c for c,_ in CUTS]+[len(vo)/SR]
for a,b in zip(edges,edges[1:]):put(fade(vo[int(a*SR):int(b*SR)],.02,.02),T(a+.001)-.001,1.9)
sh={n:(a,b) for n,a,b in SHOTS}
def bed(f,a,b,g,i=.25,o=.35):
    x=load(f);n=int((b-a)*SR)
    while len(x)<n:x=np.concatenate([x,x])
    put(fade(x[:n],i,o),a,g)
bed('street',0,sh['call1'][1]+.1,1.5);bed('train',sh['train'][0]-.1,sh['trainclose'][1]+.15,2.2)
bed('rain',sh['rain'][0]-.15,sh['name'][1]+.1,2.4);bed('street',sh['nextday'][0]-.1,sh['remember'][1],.9);bed('street',sh['final'][0],END,.8,.5,1.5)
m=load('music')[:N];t=np.arange(len(m))/SR
env=np.interp(t,[0,.05,sh['name'][0]-.6,sh['name'][0],T(28.3),T(28.6),T(49.0),T(49.6),END-2,END],[.34,.34,.30,.42,.42,.28,.30,.62,.62,0])
put(m*env[:,None].astype('f4'),0)
H=[('hus0',.36,2.2),('hus3',.36,2.0),('hus1',.70,2.8)];k=0
for n,a,_ in SHOTS[1:]:
    if n in('name','mak'):continue
    f,pk,g=H[k%3];k+=1;put(load(f),a-pk,g*(.7 if n in('roof','final') else 1))
put(load('glass'),sh['warung'][0]+1.0-.74,4)
out.tofile('mix.f32')
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','2','-i','mix.f32','-af','alimiter=limit=0.8:level=0,loudnorm=I=-14.5:TP=-2:LRA=11','-ar','48000','mix.wav'],check=True)
