"""Bake two map layers from the OSM snapshot for the native renderer."""
import json,sys,cairocffi as c
obj=json.load(open(sys.argv[1]))
B,R,P,A,W=obj if isinstance(obj,list) else [obj[k] for k in ['buildings','ways','points','areas','sea']]
s=c.ImageSurface(c.FORMAT_RGB24,3072,5898)
g=c.Context(s);g.scale(3072/25100,5898/48200);g.translate(8800,34300)
def colour(hex):
 g.set_source_rgb(*(x/255 for x in bytes.fromhex(hex)))
def path(v):
 g.move_to(*v[:2])
 for i in range(2,len(v),2):g.line_to(v[i],v[i+1])
colour('554f49');g.paint()
g.set_fill_rule(c.FILL_RULE_EVEN_ODD)
colour('183956')
for part in W:
 for v in part:path(v)
 g.fill()
for k,v in A:
 colour(['','183956','254535','b19c78'][k]);path(v);g.fill()
s.write_to_png('game/terrain.png')
for t,w,b,o,n,v in sorted(R,key=lambda a:a[0]):
 if b<0:continue
 path(v);colour(['807979','c1b6a4','dc9563','59c7d5'][t]);g.set_line_width([5,10,8,15][t]);g.stroke()
s.write_to_png('game/atlas.png')
