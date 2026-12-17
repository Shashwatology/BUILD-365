import os,sys,json,time,threading,subprocess,base64,webbrowser,secrets,queue
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
worker=r'''
import os,sys,time,json
def emit(**kw): print("@CHAT@"+json.dumps(kw),flush=True)
if __name__=="__main__":
    os.environ.update(VLLM_USE_FLASHINFER_SAMPLER="0",VLLM_WORKER_MULTIPROC_METHOD="spawn",OMP_NUM_THREADS="4")
    emit(state="Loading model",job=os.getenv("SLURM_JOB_ID"))
    from vllm import LLM,SamplingParams
    model=LLM(model=os.path.expanduser("~/AI/models/Qwen36-35B"),max_model_len=4096,gpu_memory_utilization=0.90,max_num_seqs=1,enforce_eager=True,language_model_only=True)
    tok=model.get_tokenizer()
    emit(state="Ready")
    for line in sys.stdin:
        try:
            m=json.loads(line)
            while True:
                ids=tok.apply_chat_template(m,tokenize=True,add_generation_prompt=True,enable_thinking=False)
                if hasattr(ids,"keys"): ids=ids["input_ids"]
                if len(ids)<=3056: break
                if len(m)<3: raise ValueError("Shorten the prompt to fit the context.")
                m=m[2:]
            t=time.monotonic()
            r=model.chat(m,sampling_params=SamplingParams(temperature=.45,max_tokens=1024),chat_template_kwargs={"enable_thinking":False},use_tqdm=False)[0].outputs[0]
            emit(reply=r.text,speed=round(len(r.token_ids)/max(.001,time.monotonic()-t),1),turns=len(m)//2,limit=r.finish_reason=="length")
        except Exception as e: emit(error=str(e)[:500])
'''
page=r"""<!doctype html><meta charset=utf-8><title>Shavak Chat</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101518;color:#edf3f4;font:16px/1.55 system-ui;display:flex;height:100vh}aside{width:230px;background:#161e22;padding:26px 17px;display:flex;flex-direction:column;border-right:1px solid #293338}b{font-size:21px}i{color:#72e2c0;font-style:normal}small,#status,.meta{color:#a3b7be;font-size:13px}button{cursor:pointer;border:1px solid #36444a;background:#1c282d;color:inherit;border-radius:11px;padding:10px 14px;font:14px system-ui}button:hover,.active{background:#2b4046}button:disabled{opacity:.5;cursor:default}#new,#send{background:#84e4c5;color:#09271e;font-weight:650}#new{margin:26px 0 16px}#list{flex:1;overflow:auto}#list button{width:100%;text-align:left;white-space:nowrap;text-overflow:ellipsis;overflow:hidden;margin:3px 0;border:none}main{flex:1;min-width:0;display:flex;flex-direction:column}header{padding:16px 4%;border-bottom:1px solid #263136;display:flex;align-items:center;justify-content:space-between}#feed{flex:1;overflow:auto;padding:20px max(5%,(100% - 800px)/2)}h1{font-size:38px;letter-spacing:-1.4px;line-height:1.2;margin:12px 0 28px}#welcome{margin:12vh auto 0}#welcome button{margin:5px 6px 5px 0}.msg{white-space:pre-wrap;overflow-wrap:anywhere;margin:10px 0 28px}.user{margin-left:auto;background:#243338;width:fit-content;max-width:88%;border-radius:17px 17px 3px 17px;padding:12px 18px}pre{overflow:auto;border:1px solid #354044;border-radius:12px;background:#090e11;padding:15px;font:14px/1.6 Consolas,monospace}footer{width:min(90%,800px);margin:0 auto 18px}.box{background:#1b252a;border:1px solid #405158;padding:12px;display:flex;align-items:end;border-radius:18px;gap:12px}textarea{resize:vertical;background:transparent;color:inherit;border:none;outline:none;flex:1;min-width:0;font:inherit;padding:5px}#info{padding:7px 0;min-height:34px}#stop{color:#ffbdaf}
</style>
<aside><b><i>◈</i> Shavak</b><small>Research workspace</small><button id="new">＋ New chat</button><div id="list"></div><small>Tab history only · 4,096 context<br>Text mode · 1,024 output tokens</small><br><button id="save">Save chat as text</button></aside>
<main><header><div><strong>Qwen3.6 · 35B</strong> <small>AWQ 4-bit</small><div id="status">Starting…</div></div><button id="stop">End session</button></header><div id="feed"></div><footer><div id="info" class="meta"></div><div class="box"><textarea id="q" rows="2" placeholder="Message Qwen…"></textarea><button id="send" disabled>Send ↑</button></div><small>Enter to send · Shift + Enter for a new line · Save before refreshing or closing</small></footer></main>
<script>
const $=id=>document.getElementById(id),api=async(path,data)=>{let r=await fetch(path,{method:'POST',headers:{'X-Session':location.hash.slice(1)},body:JSON.stringify(data)});return r.json()};
let chats=[[]],index=0,busy=false,ready=false,ended=false;
const add=(p,t,s,c)=>{let a=document.createElement(t);a.textContent=s;a.className=c||'';p.append(a);return a};
function draw(){
 let f=$('feed'),a=chats[index];f.replaceChildren();$('list').replaceChildren();
 chats.forEach((h,j)=>{add($('list'),'button',h[0]?.content.slice(0,36)||'New chat',j===index?'active':'').onclick=()=>{index=j;draw()}});
 if(!a.length){let w=add(f,'section','');w.id='welcome';add(w,'i','SHAVAK  /  AI LAB');add(w,'h1','What are we working on?');
 for(let [k,v] of [['Review Python','Review the following Python code for bugs and propose tests:\n'],['PhysioFM','Design a controlled test for lighting bias in camera-based pulse estimation.'],['CTRL+F','Design an experiment measuring visual instance retrieval recall with a 12-page review budget.']])add(w,'button',k).onclick=()=>{$('q').value=v;$('q').focus()}}
 for(let m of a){if(m.role==='user'){add(f,'div',m.content,'msg user');continue}
 add(f,'i','Qwen');let b=add(f,'div','','msg');
 m.content.split(String.fromCharCode(96).repeat(3)).forEach((x,i)=>{if(i%2){let src=x.replace(/^[\w+#.-]*\n/,'');add(b,'button','Copy code').onclick=()=>navigator.clipboard.writeText(src);add(b,'pre',src)}else add(b,'span',x)});
 add(b,'div',m.note,'meta');add(b,'button','Copy answer').onclick=()=>navigator.clipboard.writeText(m.content)}
 f.scrollTop=f.scrollHeight;
}
$('new').onclick=()=>{chats.unshift([]);index=0;$('q').value='';draw()};
$('save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([chats[index].map(m=>m.role+'\n'+m.content).join('\n\n')],{type:'text/plain'}));a.download='Shavak-chat.txt';a.click()};
$('q').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('send').click()}};
$('send').onclick=async()=>{
 let x=$('q').value.trim(),a=chats[index];if(!x||busy||!ready)return;
 busy=true;$('send').disabled=true;$('q').value='';a.push({role:'user',content:x});draw();$('info').textContent='Generating… The full reply will appear when complete.';
 try{let r=await api('/ask',a.slice(-15).map(({role,content})=>({role,content})));if(r.error)throw Error(r.error);
 a.push({role:'assistant',content:r.reply,note:r.speed+' tok/s · '+r.turns+' earlier turns used'+(r.limit?' · Output limit reached':'')});$('info').textContent=''}
 catch(e){a.pop();$('info').textContent=e.message;if(a===chats[index]&&!$('q').value)$('q').value=x}
 busy=false;$('send').disabled=!ready;draw()
};
$('stop').onclick=async()=>{if(confirm('End GPU session? Save any chats before closing this tab.')){ended=true;ready=false;$('send').disabled=true;$('status').textContent='Ending session';try{await api('/stop',{})}catch{}$('status').textContent='Session ended'}};
async function poll(){if(ended)return;try{let r=await api('/status',{});if(ended)return;ready=r.state==='Ready';$('status').textContent=r.state+(r.job?' · Job '+r.job:'')+(r.left?' · ~'+r.left+' min left':'');$('send').disabled=busy||!ready;if(r.done)ended=true}
catch{ready=false;$('send').disabled=true;$('status').textContent='Disconnected — check PowerShell';ended=true}if(!ended)setTimeout(poll,1800)}
draw();poll()
</script>"""

token=secrets.token_urlsafe(32)
status=dict(state="Waiting for SSH login or Slurm")
answers=queue.Queue()
mutex=threading.Lock()
started=None
def read():
    global started
    for raw in proc.stdout:
        line=raw.decode("utf8","replace")
        if "@CHAT@" in line:
            try: d=json.loads(line.split("@CHAT@",1)[1])
            except ValueError: continue
            if "state" in d:
                if "job" in d: started=time.monotonic()
                status.update(d)
                print(d,flush=True)
                if "job" in d: launch()
            else: answers.put(d)
        else: print(line.rstrip(),flush=True)
    status.update(state="Job ended. Check PowerShell.",done=True)
    answers.put(dict(error="SSH or job ended. Check PowerShell."))
    time.sleep(3)
    server.shutdown()

def launch():
    print("Open this private link locally if needed (do not share):",url+"#"+token,flush=True)
    threading.Thread(target=webbrowser.open,args=(url+"#"+token,),daemon=True).start()

class UI(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def sendbody(self,d):
        html=isinstance(d,str)
        b=(d if html else json.dumps(d)).encode()
        self.send_response(200)
        self.send_header("Content-Type",("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path=="/" and self.headers.get("Host")==host: self.sendbody(page)
        else: self.send_error(404)
    def do_POST(self):
        if self.headers.get("Host")!=host or self.headers.get("Origin")!=url or self.headers.get("X-Session")!=token: return self.send_error(403)
        if self.path=="/status":
            self.sendbody(dict(status,left=max(0,20-int((time.monotonic()-started)/60)) if started else None))
        elif self.path=="/stop":
            self.sendbody({})
            server.shutdown()
        elif self.path=="/ask":
            if status["state"]!="Ready" or not mutex.acquire(False): return self.sendbody(dict(error="Please wait for Ready."))
            try:
                n=int(self.headers["Content-Length"])
                if not 0<n<=500000: return self.sendbody(dict(error="Shorten this message."))
                data=json.loads(self.rfile.read(n))
                if demo: return self.sendbody(dict(reply="Demo "+data[-1]["content"],speed=0,turns=len(data)//2))
                proc.stdin.write((json.dumps(data)+"\n").encode())
                proc.stdin.flush()
                self.sendbody(answers.get(timeout=1210))
            except (OSError,ValueError,queue.Empty): self.sendbody(dict(error="Connection error. Check PowerShell."))
            finally: mutex.release()
        else: self.send_error(404)

if __name__=="__main__":
    demo="--demo" in sys.argv
    server=ThreadingHTTPServer(("127.0.0.1",0),UI)
    host="127.0.0.1:"+str(server.server_port)
    url="http://"+host
    proc=None
    try:
        if demo:
            status.update(state="Ready",job="DEMO")
            launch()
        else:
            remote=input("SSH hostname: ").strip()
            if not remote.replace(".","").replace("-","").isalnum() or remote.startswith("-"): sys.exit("Invalid host")
            user=input("Authorized SSH username: ").strip()
            if not user or not user.replace("_","").replace("-","").replace(".","").isalnum(): sys.exit("Invalid username")
            enc=base64.b64encode(worker.encode()).decode()
            cmd="srun --partition=Standard --gres=gpu:rtx5000ada:1 --cpus-per-task=8 --mem=48G --time=00:20:00 /home/apps/miniconda3/envs/vllm/bin/python -u -c \"import base64;exec(base64.b64decode('"+enc+"'))\""
            print("Authenticate in this console. Browser opens after Slurm assigns the GPU. Ctrl+C to stop.")
            proc=subprocess.Popen(["ssh","-T","-o","ClearAllForwardings=yes","-o","ServerAliveInterval=45","-l",user,remote,cmd],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            threading.Thread(target=read,daemon=True).start()
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        server.server_close()
        if proc:
            try:
                proc.stdin.close()
                proc.wait(timeout=12)
            except (OSError,subprocess.TimeoutExpired): proc.terminate()
        print("Local app stopped. Check squeue if the connection was interrupted.")

