"""Original procedural 16 second music and coastal drive. No model or network needed."""
import numpy as np, math, random, subprocess, shutil, wave, os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
pi=math.pi
def audio():
    sr=44100
    mix=np.zeros((16*sr,2))
    def play(at,f,length,amp,pan,kind):
        i=int(at*sr);n=min(int(length*sr),len(mix)-i)
        t=np.arange(n)/sr
        a=2*pi*f*t
        if kind==0:y=np.sin(2*pi*(48*t+2.8*(1-np.exp(-42*t))))*np.exp(-10*t)
        if kind==1:y=(np.sin(a)+.24*np.sin(2*a))*np.exp(-4*t)
        if kind==2:y=(np.sin(a+.85*np.exp(-10*t)*np.sin(2*a))+.3*np.sin(a*1.003))*np.exp(-4.5*t)
        if kind==3:y=(np.sin(a)+np.sin(a*.996))/2*np.minimum(1,t*4)*np.minimum(1,(length-t)*3)
        if kind==4:y=np.diff(np.random.default_rng(i).normal(size=n+1))*np.exp(-48*t)
        y*=amp*np.minimum(1,t*450)*np.minimum(1,(length-t)*90)
        mix[i:i+n]+=y[:,None]*np.array([1-pan,1+pan])
    freq=lambda m:440*2**((m-69)/12)
    for k in range(8):
        chord=[[38,57,60,65,69],[34,53,57,62,65],[41,57,60,64,69],[36,55,60,62,64]][k%4]
        for j,m in enumerate(chord[1:]):play(2*k,freq(m),2.2,.054,(-1)**j*.42,3)
        for j in range(4):
            at=k*2+j*.5
            play(at,0,.43,.32,0,0)
            play(at+.25,0,.12,.048,.25,4)
            play(at,freq(chord[0]+(12 if j==3 else 0)),.43,.20,0,1)
            if j%2:play(at,0,.2,.10,-.22,4)
        for j,m in enumerate([1,3,2,4,3,2,4,1]):
            if j in (3,6) and k<4:continue
            play(2*k+j*.25,freq(chord[m]+(12 if j in (4,7) else 0)),.94,.12,(-1)**j*.34,2)
    mix[16538:]+=mix[:-16538,::-1]*.27
    mix[-44100:]*=np.linspace(1,0,44100)[:,None]
    with wave.open('coast.wav','wb') as w:
        w.setparams((2,2,sr,0,'NONE','NONE'));w.writeframes((np.tanh(mix*1.5)*31000).astype('<i2').tobytes())
def ff():
    if shutil.which('ffmpeg'):return 'ffmpeg'
    try:import imageio_ffmpeg
    except ImportError:
        for py in [Path("media/bin/python"),Path.home()/"AI/MediaStudio/gpu/bin/python"]:
            if py.is_file():
                r=subprocess.run([str(py),"-c","import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())"],capture_output=True,text=True)
                if not r.returncode:return r.stdout.strip()
        raise
    return imageio_ffmpeg.get_ffmpeg_exe()
def render():
    W,H=960,540
    sky=Image.new('RGB',(W,H));d=ImageDraw.Draw(sky)
    for y in range(H):
        a=min(1,y/300)
        d.line((0,y,W,y),tuple(int(j+(k-j)*a) for j,k in zip((40,23,75),(255,111,79))))
    for y in range(-85,86):
        w=math.sqrt(85**2-y*y)
        if y<10 or y%10>2:d.line((308-w,197+y,308+w,197+y),(255,236-int((85+y)*.42),114),2)
    d.rectangle((0,289,W,H),'#342752')
    rng=random.Random(123)
    for i in range(460):
        x=rng.randrange(W);y=rng.randrange(291,H)
        d.line((x,y,x+rng.randrange(22),y),'#f48672' if abs(x-309)<60 else '#634271')
    for layer,col in enumerate(['#994b66','#583257','#2b214b']):
        for i in range(36):
            x=rng.randrange(370,980);y=288-int((x-330)*rng.uniform(.13,.38)/(1+.3*layer))
            w=rng.randrange(14,48);d.rectangle((x,y,x+w,289),col)
            for yy in range(y+6,283,8):
                for xx in range(x+4,x+w-4,7):
                    if rng.random()<.24:d.rectangle((xx,yy,xx+2,yy+2),'#ffab75')
    try:
        big=ImageFont.truetype("DejaVuSans-Bold.ttf",47);sm=ImageFont.truetype("DejaVuSans.ttf",15)
    except OSError:big=sm=ImageFont.load_default()
    def frame(t):
        im=sky.copy();d=ImageDraw.Draw(im)
        c=480+38*math.sin(t*.75)
        def x(z,s):return c+(480-c)*z+s*z
        def y(z):return 289+251*z
        d.polygon([(c,289),(-240,H),(1200,H)],'#211c36')
        for s in [-1,1]:
            for edge in [660,685]:d.line((c,289,480+s*edge,H),'#fe9e66',3)
            for j in range(19,0,-1):
                z=1/(1+(j-1-t*4%1)*.56);b=z/(1+.24*z)
                d.polygon([(x(z,s*165),y(z)),(x(b,s*165),y(b)),(x(b,s*180),y(b)),(x(z,s*180),y(z))],'#ffe4a7')
            for j in range(9,0,-1):
                z=1/(1+(j-1-t*.95%1)*.89);a=x(z,s*630);v=y(z)
                d.line((a,v,a,v-z*452,a-s*88*z,v-z*452),fill='#211732',width=max(1,int(z*10)))
                d.line((a-s*90*z,v-z*448,a-s*43*z,v-z*448),fill='#ffedb8',width=max(1,int(z*8)))
        X=round(473+91*math.sin(.82*t));Y=396+int(math.sin(t*13))
        d.ellipse((X-97,Y+59,X+97,Y+86),'#100c22')
        def rect(a,b,c,e,col,r=3):d.rounded_rectangle((X+a,Y+b,X+c,Y+e),r,col)
        for s in [-70,48]:rect(s,40,s+22,76,'#090919')
        rect(-80,0,80,62,'#131526',10);rect(-66,-39,66,16,'#ffbf32',17)
        rect(-60,-29,60,3,'#41314c',9);rect(-83,7,83,61,'#111426',9)
        rect(-83,49,83,55,'#9ea1bb');rect(-18,28,18,43,'#fec343')
        for a in [-76,44]:rect(a,19,a+32,31,'#ff3e52');rect(a+4,22,a+28,26,'#ff9d84')
        rect(-21,-50,21,-38,'#ffce49');d.text((32,22),'KAALI PEELI',font=big,fill='#fff3cf');d.text((36,83),'M U M B A I    /    A F T E R G L O W',font=sm,fill='#ffc051')
        return im
    frame(1).save('coast.png')
    cmd=[ff(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','24','-i','-','-i','coast.wav','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','coast.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n in range(384):proc.stdin.write(frame(n/24).tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("FFmpeg failed")
if __name__=='__main__':audio();render()
