(
set -eu
umask 077
mkdir -p "$HOME/AI"
D=$(mktemp -d "$HOME/AI/mumbai-XXXXXX")
cd "$D"
cat > train.py <<'PY'
import torch as t,json,time,os
from torch import nn
t.manual_seed(73)
assert t.cuda.is_available()
print("GPU",t.cuda.get_device_name(0))
t.set_float32_matmul_precision("high")
# Relative position in px, relative velocity in px/sec. Closest approach over 1 s.
def batch(n):
    v=(t.rand(n,2,device="cuda")*2-1)*320
    p=(t.rand(n,2,device="cuda")*2-1)*320
    p[:n//2]=-v[:n//2]*t.rand(n//2,1,device="cuda")+t.randn(n//2,2,device="cuda")*24
    tau=(-(p*v).sum(1)/(v.square().sum(1)+1e-6)).clamp(0,1)
    y=(p+tau[:,None]*v).square().sum(1)<22**2
    return t.cat([p,v],1)/320,y
model=nn.Sequential(nn.Linear(4,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1)).cuda()
opt=t.optim.AdamW(model.parameters(),lr=.003)
def score(pred,y):
    tp=(pred&y).sum().item()
    return round(2*tp/max(1,pred.sum().item()+y.sum().item()),5)
val,truth=batch(65536)
best=-1
start=time.monotonic()
for i in range(4000):
    x,y=batch(4096)
    loss=nn.functional.binary_cross_entropy_with_logits(model(x).flatten(),y.float())
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
    if (i+1)%400==0:
        with t.no_grad():
            f=score(model(val).flatten()>0,truth)
        print(i+1,"validation F1",f,flush=True)
        if f>best:
            best=f
            t.save(model.state_dict(),"best.pt")
model.load_state_dict(t.load("best.pt",weights_only=True))
x,y=batch(131072)
with t.no_grad():
    result=score(model(x).flatten()>0,y)
base=score(x[:,:2].square().sum(1)<(55/320)**2,y)
data=dict(format="mumbai-pilot-1",layers=[w.detach().cpu().tolist() for w in model.parameters()],testF1=result,proximityF1=base,seconds=round(time.monotonic()-start,2))
with open("pilot.json.tmp","w") as out:json.dump(data,out,allow_nan=False)
os.replace("pilot.json.tmp","pilot.json")
print("DONE | Test F1",result,"| 55px proximity F1",base,"| download",os.path.abspath("pilot.json"))
PY
P=/home/apps/miniconda3/envs/transformers/bin/python
"$P" -m py_compile train.py
echo "Save this directory: $D"
sbatch --partition=Standard --gres=gpu:rtx5000ada:1 --cpus-per-task=2 --mem=8G --time=00:10:00 --job-name=MumbaiPilot --output="$D/train.log" --wrap="$P -u train.py"
)
