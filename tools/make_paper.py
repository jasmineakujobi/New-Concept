import numpy as np
from PIL import Image, ImageFilter
rng=np.random.default_rng(7)
W,H=1080,1920
def blur(a,r):
    im=Image.fromarray(((a-a.min())/(np.ptp(a)+1e-9)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    b=np.asarray(im).astype(np.float32)/255; return (b-b.mean())/(b.std()+1e-9)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def smooth(n):
    a=Image.fromarray((rng.random((n*16//9,n))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)
    b=np.asarray(a).astype(np.float32); return (b-b.mean())/b.std()
shade=smooth(9)*0.030+smooth(40)*0.016+blur(rng.random((H,W)),1.0)*0.012+(rng.random((H,W))-0.5)*0.03
def line(x0,y0,x1,y1,dark,light,w=2.0,seg=False):
    dx,dy=x1-x0,y1-y0; L=np.hypot(dx,dy); d=((xx-x0)*dy-(yy-y0)*dx)/L
    v=-dark*np.exp(-(d/w)**2)+light*np.exp(-((d-w*2)/(w*2))**2)
    if seg:
        t=((xx-x0)*dx+(yy-y0)*dy)/L**2; v=v*((t>0)&(t<1))*np.sin(np.clip(t,0,1)*np.pi)
    return v
s=shade
for a in [(0,H*0.33,W,H*0.345),(0,H*0.675,W,H*0.665),(W*0.5,0,W*0.505,H)]:
    s+=line(*a,0.07,0.035,2.4)
for _ in range(40):
    x0,y0=rng.random()*W,rng.random()*H; a=rng.random()*np.pi; l=60+rng.random()*300
    s+=line(x0,y0,x0+np.cos(a)*l,y0+np.sin(a)*l,0.04,0.0,1.2,True)
for name,rgb in [("paper-green",(36,66,52)),("paper-rust",(194,80,34)),("paper-cream",(247,241,230)),("paper-sage",(180,195,168))]:
    base=np.array(rgb,np.float32)/255
    img=np.clip(base[None,None,:]+s[...,None]*{"paper-green":1.1,"paper-sage":0.3,"paper-cream":0.3}.get(name,0.9),0,1)
    Image.fromarray((img*255).astype(np.uint8)).save(f"overlay/assets/{name}.jpg",quality=90)
a=Image.open('overlay/assets/paper-sage.jpg').crop((300,400,840,1100));b=Image.open('overlay/assets/paper-rust.jpg').crop((300,400,840,1100))
Wd=Image.new('RGB',(1080,700));Wd.paste(a,(0,0));Wd.paste(b,(540,0));Wd.save('/tmp/claude-0/s/278895968914/scratchpad/paper.png')
