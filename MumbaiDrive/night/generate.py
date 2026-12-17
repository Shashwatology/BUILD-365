import os,sys,time,shutil,subprocess,traceback,json,importlib.util as u
from pathlib import Path as P
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1",
    VLLM_USE_FLASHINFER_SAMPLER="0",VLLM_WORKER_MULTIPROC_METHOD="spawn",OMP_NUM_THREADS="4",PYTHONNOUSERSITE="1")
A=P.home()/"AI"; B=P("/home/apps/miniconda3/envs"); D=P.cwd()
V=B/"vllm/bin/python"; T=B/"transformers/bin/python"
def locate(k):
    names={"story":["Qwen36-35B","Qwen36-27B"],"art":["FLUX-Klein-4B"],"score":["ACE-Step-Music"],"film":["Wan22-5B"]}[k]
    paths=[A/"models"/n for n in names]+[A/"MediaStudio/models"/dict(art="photo",score="music",film="video",story="llm")[k]]
    for p in paths:
        if not (p/("config.json" if k=="story" else "model_index.json")).is_file():continue
        if not any(p.rglob("*.safetensors")):continue
        try:
            for f in p.rglob("*.safetensors.index.json"):
                if any(not (f.parent/n).is_file() for n in set(json.loads(f.read_text())["weight_map"].values())): raise ValueError
            return p
        except (ValueError,KeyError,OSError):continue
def log(s):
    print(s,flush=True)
    with open("REPORT.txt","a") as f:print(time.strftime("%H:%M:%S"),s,file=f)
def child(label,cmd,seconds):
    import signal
    with open(label+".log","w") as f:
        p=subprocess.Popen([str(c) for c in cmd],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:return p.wait(timeout=seconds)==0
        except subprocess.TimeoutExpired:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait();log(label+" timed out");return False
def studio():
    start=time.monotonic()
    def left():return int(os.environ["BUDGET"])*60-160-int(time.monotonic()-start)
    completed=[]
    log("SLURM "+os.environ["SLURM_JOB_ID"]+"  "+str(D))
    def task(label,cmd,sec):
        if left()<45:log("SKIP time "+label);return False
        log("START "+label)
        success=child(label,cmd,min(left(),sec))
        log(("OK " if success else "FAILED see "+label+".log : ")+label)
        return success
    media=[D/"media/bin/python",A/"MediaStudio/gpu/bin/python",B/"diffusers/bin/python",T,V,B/"pytorch/bin/python"]
    # A short local soundtrack and cover survive even when video weights are absent.
    task("coast",[T,"-u","city.py"],100)
    for k,cls,cap in [("story","",780),("art","Flux2KleinPipeline",2400),("score","AceStepPipeline",1500),("film","WanPipeline",13800)]:
        if left()<100:log("SKIP budget "+k);continue
        path=locate(k)
        if not path:log("SKIP missing or incomplete checkpoint "+k);continue
        exe=V if k=="story" else None
        if cls:
            for py in media:
                if not py.exists() or left()<100:continue
                test="from diffusers import "+cls+"; import accelerate,torch,transformers"
                if k=="score":test+=";import soundfile"
                if k=="film":test+=";import imageio,imageio_ffmpeg"
                if child("probe-"+k+"-"+py.parents[1].name,[py,"-c",test],40):
                    exe=py;break
        if not exe or not exe.is_file():log("SKIP missing runtime "+k+" "+cls);continue
        log("Using "+str(exe)+" with "+str(path))
        if task(k,[exe,"-u","generate.py",k,path],cap):completed.append(k)
        from finish import report
        report()
    log("AI stages completed: "+(", ".join(completed) or "NONE"))
    log("Full stage logs are in this directory.")
    if not completed:sys.exit(1)
def make(k,path):
    import torch
    if not torch.cuda.is_available():raise RuntimeError("No GPU in allocation")
    print(torch.cuda.get_device_name(),flush=True)
    torch.manual_seed(81)
    if k=="story":
        from vllm import LLM,SamplingParams
        llm=LLM(model=path,max_model_len=4096,gpu_memory_utilization=.90,max_num_seqs=1,enforce_eager=True,language_model_only=True)
        tasks={
        "01-missions":"Design five connected taxi missions. Locations in order: Sea Link, Worli, Dadar, Fort, Marine Drive. Each gets a memorable passenger, branching choice, deadline, payout, fail state and one line of natural Hinglish.",
        "02-dialogue":"Write original short driver/passenger dialogues in colloquial Mumbai Hinglish, Latin script, plus English translations. Five fares in order: Sea Link, Worli, Dadar, Fort, Marine Drive. One recurring object links all the stories.",
        "03-trailer":"Write a cut-by-cut 16 second trailer edit plan for a golden sunset coastal drive, synth groove at 120 bpm. Include 4 sound cues, voiceover and caption text, end card and a vertical crop plan.",
        "04-design":"Design three testable upgrades for an arcade taxi game with grid roads, free drive, five timed fares and AI collision alerts. Include state transitions, quantitative balance and playtest cases. No generic advice."}
        for i,(name,prompt) in enumerate(tasks.items()):
            out=llm.chat([{"role":"user","content":"Create original content for Kaali Peeli, a fictional Mumbai taxi game at sunset. Under 430 words. "+prompt}],sampling_params=SamplingParams(temperature=.65,seed=88+i,max_tokens=1050),chat_template_kwargs={"enable_thinking":False},use_tqdm=False)[0].outputs[0]
            if not out.text.strip():raise RuntimeError("Empty answer")
            P(name+".md").write_text(out.text+("\n[output limit]" if out.finish_reason=="length" else ""),encoding="utf8")
            print(name,flush=True)
        return
    from diffusers import DiffusionPipeline
    dt=torch.bfloat16
    def save_audio(i,a,sr):
        import soundfile as sf
        sf.write(f"theme-{i}.wav",a.T.cpu().float().numpy(),sr)
    if k=="score":
        from diffusers import AceStepPipeline
        p=AceStepPipeline.from_pretrained(path,torch_dtype=dt,local_files_only=True).to("cuda")
        p.vae.enable_tiling()
        for i,style in enumerate(["120 BPM, luminous analog synthwave, melodic tabla percussion, warm bass, sea breeze","90 BPM, moody electric piano, delicate sitar accents, dusty trip hop drums, monsoon night"],1):
            save_audio(i,p(prompt="Original instrumental driving game theme, no vocals, "+style,lyrics="[Instrumental]",audio_duration=30.).audios[0],p.sample_rate)
    if k=="art":
        from diffusers import Flux2KleinPipeline
        p=Flux2KleinPipeline.from_pretrained(path,torch_dtype=dt,local_files_only=True)
        p.enable_model_cpu_offload()
        for i,view in enumerate(["wide rear chase shot on a cable stayed bridge","close up reflected in a rain puddle by a neon tea stall","aerial view of a sweeping coastal boulevard","portrait poster with a glowing orange sun framed by high rises","low angle shot beside an elevated metro at blue hour","sea spray and headlights on Marine Drive","driver dashboard view of a red bus in Fort","quiet railway station pickup at dawn","tea steam through taxi window in Dadar","old art deco blocks with curved balconies","fishing boats against the Worli skyline","a passenger umbrella crossing the foreground in rain"],1):
            p(prompt="Cinematic key art for an original Mumbai driving game, vintage black taxi with yellow roof, Arabian Sea at sunset, "+view+", deep violet shadows, warm cinematic light, no writing or logos",height=768 if i!=4 else 1280,width=1280 if i!=4 else 768,num_inference_steps=4,guidance_scale=1.).images[0].save(f"cover-{i}.png")
    if k=="film":
        from diffusers import WanPipeline,AutoencoderKLWan
        from diffusers.utils import export_to_video
        vae=AutoencoderKLWan.from_pretrained(path,subfolder="vae",torch_dtype=torch.float32,local_files_only=True)
        vae.enable_tiling()
        p=WanPipeline.from_pretrained(path,vae=vae,torch_dtype=dt,local_files_only=True)
        p.enable_model_cpu_offload()
        for i,view in enumerate(["steady rear tracking shot across a cable stayed bridge at sunset, ocean glints, strong parallax","low smooth side tracking shot passing neon storefronts in monsoon rain, reflections slide along doors","slow crane shot rising above an elevated metro viaduct, taxi below, warm evening haze","steady low following shot at the curve of Marine Drive, glowing streetlights reflected in wet asphalt"],1):
            a=p(prompt="Mumbai, a single vintage black taxi with bright yellow roof drives forward, "+view+", cinematic original arcade game trailer, realistic motion",negative_prompt="flicker, typography, distortion, watermark",height=512,width=896,num_frames=97,num_inference_steps=40,guidance_scale=5.).frames[0]
            export_to_video(a,f"temp-{i}.partial.mp4",fps=24)
            os.replace(f"temp-{i}.partial.mp4",f"shot-{i}.mp4")
            print("Saved shot",i,flush=True)
if __name__=="__main__":
    if len(sys.argv)==1:studio()
    else:make(*sys.argv[1:])
