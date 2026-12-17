"""Reassemble a single portable file or create a lightweight HTML entry point."""
import re, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
def read(file):return (root/file).read_text(encoding='utf8')
s=read('src/index').replace('@game',read('src/play'))
def write(name,data):(root/name).write_text(data,encoding='utf8')
items=['assets/three.js','assets/sky.js','assets/music.js']+sorted(str(p.relative_to(root)) for p in (root/'assets').glob('map*.js'))
def val(k):return read(k).split('"')[1]
single=s.replace('@lib',read(items[0])).replace('@sky',val(items[1])).replace('@music',val(items[2])).replace('@pack',''.join(map(val,items[3:])))
write('MumbaiDrive.html',single)
s=s.replace('<script>@lib\n</script>',''.join('<script src="'+k+'"></script>' for k in items)).replace("'@pack'","mapParts.join('')").replace("@sky'","'+skyImage").replace('src="data:audio/mpeg;base64,@music"','').replace('async function main(){',"""$('song').src='data:audio/mpeg;base64,'+musicTrack;
async function main(){""")
write('index.html',s)
