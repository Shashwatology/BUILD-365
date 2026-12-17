"""Collect finished outputs only. No remote publication."""
from pathlib import Path as P
from html import escape
import subprocess as sp, os, json, hashlib
from city import ff
def trailer():
    shots=sorted(p for p in P('.').glob('shot-?.mp4') if p.stat().st_size>2048)
    music=next((p for p in map(P,['theme-1.wav','theme-2.wav','coast.wav']) if p.is_file() and p.stat().st_size>2048),None)
    if not shots or not music:return
    P('cuts.txt').write_text(''.join("file '%s'\n"%p for p in shots))
    sp.run([ff(),'-loglevel','error','-y','-f','concat','-safe','1','-i','cuts.txt','-stream_loop','-1','-i',music,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-shortest','-movflags','+faststart','trailer.mp4'],check=True,timeout=75)
def report():
    items=[]
    html="""<!doctype html><meta charset=utf-8><title>Mumbai / Night shoot</title><style>body{background:#111522;color:#eee;font:16px system-ui;max-width:1000px;margin:auto;padding:32px}h1,a{color:#ffbf4b}video,img,audio{width:100%;max-height:65vh;object-fit:contain}pre{white-space:pre-wrap}article{margin:25px 0;border-top:1px solid #445;padding-top:16px}</style><h1>Kaali Peeli / Night shoot</h1><p>Fictional concept material. Coast is the procedural fallback. Generated scenes are independent of the game map.</p>"""
    for f in sorted(P('.').iterdir(),key=lambda f:(f.name!='trailer.mp4',f.name)):
        if ".partial." in f.name or f.suffix not in ['.png','.wav','.mp4','.md'] or not f.stat().st_size:continue
        h=hashlib.sha256()
        with f.open('rb') as stream:
            for b in iter(lambda:stream.read(1048576),b''):h.update(b)
        items.append(dict(file=f.name,bytes=f.stat().st_size,sha256=h.hexdigest()))
        n=escape(f.name)
        tag={'.wav':'audio','.mp4':'video','.png':'img'}.get(f.suffix)
        html+=f'<article><a href="{n}">{n}</a><p>'
        html+=f'<{tag} controls preload="metadata" src="{n}"></{tag}>' if tag else '<pre>'+escape(f.read_text())+'</pre>'
        html+='</p></article>'
    P('index.html').write_text(html)
    P('manifest.json').write_text(json.dumps(items,indent=2))
if __name__=='__main__':
    try:trailer()
    finally:report()
