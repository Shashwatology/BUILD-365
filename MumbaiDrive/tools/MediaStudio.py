"""Interactive media launcher for Slurm and Windows. Python 3.11 recommended."""
from pathlib import Path
import subprocess as sp, sys, os, shutil, time, json, wave, getpass
ROOT=Path(os.environ.get("MEDIA_HOME",Path.home()/"AI"/"MediaStudio")).expanduser().resolve()
HERE=Path(__file__).resolve()
OUT=ROOT/"outputs"
MODELS=ROOT/"models"
os.environ.update(HF_HOME=str(ROOT/"hub"),HF_HUB_DISABLE_IMPLICIT_TOKEN="1",PYTHONNOUSERSITE="1",HF_HUB_DISABLE_TELEMETRY="1")
os.environ.pop("HF_TOKEN",None)
os.environ.pop("HUGGING_FACE_HUB_TOKEN",None)
catalog={
"photo":"black-forest-labs/FLUX.2-klein-4B",
"video":"Wan-AI/Wan2.2-TI2V-5B-Diffusers",
"music":"ACE-Music/acestep-v15-xl-turbo-diffusers",
"hindi":"rhasspy/piper-voices",
"english":"rhasspy/piper-voices",
"captions":"openai/whisper-large-v3-turbo",
"sfx":"stabilityai/stable-audio-open-1.0",
"mesh":"openai/shap-e-img2img"}
voices={"hindi":"hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx","english":"en/en_US/lessac/medium/en_US-lessac-medium.onnx"}
def py(group):
    return ROOT/group/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def run(*cmd,**kw):
    return sp.run(list(map(str,cmd)),check=True,**kw)
def setup(group):
    p=py(group)
    if not p.exists(): run(sys.executable,"-m","venv",p.parent.parent)
    def pip(*args):run(p,"-m","pip","install","--no-cache-dir",*args)
    pip("-U","pip")
    if group=="speech":
        pip("piper-tts>=1.3,<2","huggingface_hub")
        run(p,"-c","from piper import PiperVoice")
    else:
        pip("torch==2.8.0","torchvision==0.23.0","torchaudio==2.8.0","--index-url","https://download.pytorch.org/whl/cu128")
        pip("git+https://github.com/huggingface/diffusers.git","transformers>=4.57,<6","accelerate","sentencepiece","protobuf","soundfile","scipy","ftfy","imageio","imageio-ffmpeg","trimesh","pillow","safetensors","einops")
    (p.parent.parent/"packages.txt").write_bytes(sp.check_output([str(p),"-m","pip","freeze"]))
    (p.parent.parent/"installed").touch()
def selected(k,n):
    if k in voices:return n in [voices[k],voices[k]+".json",str(Path(voices[k]).parent.as_posix())+"/MODEL_CARD"]
    if n.endswith((".ckpt",".pt",".pth",".onnx",".msgpack",".h5",".gguf",".bin",".py")):return False
    if "/" not in n and n.endswith(".safetensors") and k!="captions":return False
    if k=="mesh" and n.endswith(".safetensors") and ".fp16." not in n:return False
    return not n.startswith(("onnx/","coreml/","flax/","examples/","assets/"))
def fetch(k):
    from huggingface_hub import model_info,snapshot_download
    repo=catalog[k];dest=MODELS/k
    print("Review model terms at https://huggingface.co/"+repo)
    token=False
    if k=="sfx":
        print("Gated model. Accept terms first. Only use your own private account and machine.")
        token=getpass.getpass("Personal HF read token (hidden, not stored; blank cancels) ").strip()
        if not token:return
    info=model_info(repo,files_metadata=True,token=token)
    files=[f for f in info.siblings if selected(k,f.rfilename)]
    if not files or not any(f.rfilename.endswith((".safetensors",".onnx")) for f in files):raise RuntimeError("No matching weights. Check repository layout.")
    size=sum(f.size or 0 for f in files)
    free=shutil.disk_usage(ROOT).free
    print(f"{repo}  |  {size/1e9:.2f} GB selected  |  {free/1e9:.1f} GB filesystem free (not quota)")
    if free<size+2e9:raise RuntimeError("Insufficient free disk space for this conservative check.")
    if input("Confirm your quota and permission. Type YES to download > ").strip()!="YES":return
    snapshot_download(repo,revision=info.sha,local_dir=str(dest),allow_patterns=[f.rfilename for f in files],token=token,max_workers=3)
    for f in files:
        if f.size is not None and (dest/f.rfilename).stat().st_size!=f.size:raise IOError(f.rfilename)
    (dest/"READY").write_text(info.sha)
    print("Verified file sizes.",dest)
def make(k,d):
    root=MODELS/k; path=str(root)
    base=OUT/(time.strftime("%Y%m%d-%H%M%S")+"-"+k+"-"+str(os.getpid()))
    def file(ext):return str(base)+"."+ext
    if k in voices:
        from piper import PiperVoice
        v=PiperVoice.load(str(root/voices[k]))
        with wave.open(file("wav"),"wb") as w:v.synthesize_wav(d["text"],w)
        print(file("wav"));return
    import torch
    if not torch.cuda.is_available():raise RuntimeError("No CUDA device in this allocation.")
    print(torch.cuda.get_device_name(0),flush=True)
    import soundfile as sf
    from PIL import Image,ImageOps
    bf=torch.bfloat16
    torch.manual_seed(d["seed"])
    def pipe(cls,dt=bf,**extra):
        p=cls.from_pretrained(path,local_files_only=True,torch_dtype=dt,**extra)
        p.enable_model_cpu_offload()
        return p
    im=ImageOps.exif_transpose(Image.open(d["image"])).convert("RGB") if d.get("image") else None
    if k=="photo":
        from diffusers import Flux2KleinPipeline
        p=pipe(Flux2KleinPipeline)
        result=p(prompt=d["text"],height=1024,width=1024,num_inference_steps=4,guidance_scale=1.0,**({"image":im} if im else {}))
        result.images[0].save(file("png"))
    elif k=="video":
        from diffusers import WanPipeline,WanImageToVideoPipeline,AutoencoderKLWan
        from diffusers.utils import export_to_video
        vae=AutoencoderKLWan.from_pretrained(path,subfolder="vae",torch_dtype=torch.float32,local_files_only=True)
        vae.enable_tiling()
        p=pipe(WanImageToVideoPipeline if im else WanPipeline,vae=vae)
        hd=d["hd"];w,h=(1280,704) if hd else (768,448)
        if d["vertical"]:w,h=h,w
        kw={"image":ImageOps.fit(im,(w,h))} if im else {}
        frames=p(prompt=d["text"],negative_prompt="flicker, distortion, text, watermark, blurry",height=h,width=w,num_frames=121 if hd else 49,num_inference_steps=50 if hd else 24,guidance_scale=5.,**kw).frames[0]
        export_to_video(frames,file("mp4"),fps=24)
    elif k=="music":
        from diffusers import AceStepPipeline
        p=AceStepPipeline.from_pretrained(path,torch_dtype=bf,local_files_only=True).to("cuda")
        p.vae.enable_tiling()
        a=p(prompt=d["text"],lyrics=d["lyrics"] or "[Instrumental]",audio_duration=30.).audios[0]
        sf.write(file("wav"),a.T.cpu().float().numpy(),p.sample_rate)
    elif k=="sfx":
        from diffusers import StableAudioPipeline
        p=pipe(StableAudioPipeline,torch.float16)
        a=p(d["text"],audio_end_in_s=10.,num_inference_steps=100).audios[0]
        sf.write(file("wav"),a.T.float().cpu().numpy(),p.vae.sampling_rate)
    elif k=="mesh":
        from diffusers import ShapEImg2ImgPipeline
        from diffusers.utils import export_to_ply
        p=ShapEImg2ImgPipeline.from_pretrained(path,variant="fp16",torch_dtype=torch.float16,local_files_only=True).to("cuda")
        export_to_ply(p(image=im,num_inference_steps=64,guidance_scale=3.,output_type="mesh").images[0],file("ply"))
    elif k=="captions":
        from transformers import pipeline
        import imageio_ffmpeg as ff, numpy as np
        a=sp.check_output([ff.get_ffmpeg_exe(),"-v","error","-i",d["source"],"-ac","1","-ar","16000","-f","f32le","-"])
        asr=pipeline("automatic-speech-recognition",model=path,device=0,dtype=torch.float16)
        r=asr(np.frombuffer(a,dtype="<f4").copy(),return_timestamps=True,chunk_length_s=30)
        Path(file("txt")).write_text(r["text"],encoding="utf8")
        def stamp(t):
            ms=round(t*1000);return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
        with open(file("srt"),"w",encoding="utf8") as f:
            for i,c in enumerate(r["chunks"],1):
                b,e=c["timestamp"];f.write(f"{i}\n{stamp(b or 0)} --> {stamp(e or len(a)/64000)}\n{c['text'].strip()}\n\n")
    print("Saved",*base.parent.glob(base.name+".*"))
def choose(k):
    d={"seed":int(time.time())%2147483647}
    def local(msg,optional=False):
        s=input(msg+" > ").strip().strip('"')
        if not s and optional:return ""
        p=Path(s).expanduser().resolve()
        if not p.is_file():raise ValueError("Input must be an existing file on this machine.")
        return str(p)
    if k in ("photo","video","mesh"):d["image"]=local("Input image path"+(" (Enter for text only)" if k!="mesh" else ""),k!="mesh")
    if k=="captions":d["source"]=local("Audio or video file")
    if k not in ("mesh","captions"):
        d["text"]=input("Narration text > " if k in voices else "Describe the output in English > ").strip()
        if not d["text"]:raise ValueError("Empty prompt")
    if k=="video":
        d["vertical"]=input("Vertical Short? [y/N] ").lower()=="y"
        d["hd"]=input("5 s HD? [y/N, default 2 s preview] ").lower()=="y"
    if k=="music":d["lyrics"]=input("Original lyrics (Enter for instrumental) > ")
    return d
def combine(video,audio,out):
    exe=shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    run(exe,"-loglevel","error","-n","-i",video,"-i",audio,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-af","apad","-shortest","-movflags","+faststart",out)
    print("Saved",out)

def main():
    print("MEDIA STUDIO   /   One model per run\n",ROOT)
    for i,k in enumerate(catalog,1):print(i,k.ljust(11),catalog[k],"[downloaded]" if (MODELS/k/"READY").exists() else "")
    print("9 Attach audio to MP4 (replaces existing soundtrack)    0 Quit")
    s=input("Select number > ").strip()
    if s in ("0",""):return
    if s=="9":
        v=Path(input("MP4 path > ").strip().strip('"')).expanduser().resolve()
        a=Path(input("Soundtrack path > ").strip().strip('"')).expanduser().resolve()
        if not v.is_file() or not a.is_file():raise ValueError("Missing local input")
        cmd=[py("gpu") if py("gpu").exists() else sys.executable,HERE,"combine",v,a]
        if os.name!="nt" and not os.getenv("SLURM_JOB_ID"):
            cmd=["srun","--partition=Standard","--cpus-per-task=2","--mem=2G","--time=00:05:00"]+cmd
        run(*cmd)
        return
    if s not in map(str,range(1,len(catalog)+1)):raise ValueError("Unknown selection")
    k=list(catalog)[int(s)-1];group="speech" if k in voices else "gpu";p=py(group)
    if os.name=="nt" and group=="gpu":raise ValueError("Use the Linux Slurm server for GPU modes. Voices work on Windows.")
    print("1 Prepare dependencies and download   2 Generate   3 Download or repair model")
    op=input("Action > ").strip()
    if op not in ("1","2","3"):return
    if not (p.parent.parent/"installed").exists():
        if op=="2":raise RuntimeError("Prepare this category first.")
        print("Creates private venv. GPU setup requires Git, PyPI, GitHub and PyTorch downloads. Budget ~12 GB extra for GPU packages.")
        if input("Install packages? type YES > ")!="YES":return
        setup(group)
    if op!="2":run(p,HERE,"fetch",k);return
    if not (MODELS/k/"READY").exists():raise RuntimeError("Download first.")
    d=choose(k)
    cmd=[p,HERE,"render",k]
    if os.name!="nt" and not os.getenv("SLURM_JOB_ID"):
        cmd=["srun","--partition=Standard","--cpus-per-task=4","--mem="+("4G" if k in voices else "48G"),"--time=00:20:00"]+([] if k in voices else ["--gres=gpu:rtx5000ada:1"])+cmd
    run(*cmd,input=json.dumps(d).encode()+b"\n")
if __name__=="__main__":
    if sys.version_info<(3,10):sys.exit("Use Python 3.11")
    os.umask(0o077)
    os.environ.pop("PYTHONPATH",None)
    os.environ.pop("PYTHONHOME",None)
    OUT.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)==1:main()
    elif sys.argv[1]=="combine":combine(sys.argv[2],sys.argv[3],OUT/("mix-"+str(time.time_ns())+".mp4"))
    elif sys.argv[1]=="fetch":fetch(sys.argv[2])
    elif sys.argv[1]=="render":
        os.environ["HF_HUB_OFFLINE"]="1"
        make(sys.argv[2],json.loads(sys.stdin.buffer.readline()))
