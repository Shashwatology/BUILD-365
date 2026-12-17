import json,re,math,collections,shapely as s,shapely.ops as ops
from itertools import chain
from pathlib import Path
B=[];R=[];P=[];A=[];coast=[];C=collections.Counter()
def num(n):
 try:return float(re.match(r'^(\d+(?:\.\d+)?)',str(n))[1])
 except:return 0
def inside(x,y):return -8850<x<16400 and -34400<y<14000
def flat(p):return [round(j) for pt in p for j in pt]
for line in open('raw'):
 typ,v,t=json.loads(line)
 if typ=='n':x,y=v;x=round(x/10);y=round(y/10)
 else:
  if len(v)<2:continue
  x=round(sum(z[0] for z in v)/(10*len(v)));y=round(sum(z[1] for z in v)/(10*len(v)))
  if t.get('natural')=='coastline':coast.append(s.LineString([(a/10,b/10) for a,b in v]));continue
 if not inside(x,y):continue
 g=t.get
 nm=g('name:en') or g('name','')
 if nm and len(nm)<105:
  kind='Shop' if g('shop') else 'Metro' if g('station')=='subway' else 'Station' if g('railway') in ('station','halt') else 'Landmark' if g('historic') or g('tourism') or g('man_made')=='tower' else 'Food' if g('amenity') in ('restaurant','cafe','fast_food','bar','ice_cream','pub') else 'Place' if g('place') else 'Venue' if g('amenity') or g('leisure') else 'Building' if g('building') else ''
  if kind and g('amenity') not in ['bench','toilets','waste_basket','parking_space','drinking_water']:
   P.append([x,y,kind,nm,g('name:mr','')]);C[kind]+=1
 if typ=='n':continue
 vv=[(round(a/10),round(b/10)) for a,b in v]
 closed=vv[0]==vv[-1] and len(vv)>3
 if g('building') and g('building') not in ['no','roof','construction','ruins'] and closed:
  h=num(g('height'));levels=num(g('building:levels'));src=2 if 2<h<420 else 1 if 0<levels<115 else 0
  C['source'+str(src)]+=1
  h=round(h if src==2 else levels*3.2 if src==1 else 6 if g('building') in ['hut','garage','house','shed','bungalow'] else 12)
  B.append([h,src,flat(vv[:-1])]);continue
 hi=g('highway','');rail=g('railway','')
 widths={'motorway':12,'trunk':11,'primary':10,'secondary':9,'tertiary':8,'residential':6,'unclassified':6,'living_street':5,'service':4,'road':5}
 if hi.removesuffix('_link') in widths or rail in ['rail','light_rail','subway','monorail','narrow_gauge']:
  k=hi.removesuffix('_link');w=widths.get(k,4);lanes=num(g('lanes'));one=g('oneway') in ['yes','1','-1','true'] or k=='motorway'
  w=round(max(4,min(24,3.35*lanes))) if lanes and not rail else max(4,w-2) if '_link' in hi else w
  if g('oneway')=='-1':vv.reverse()
  b=1 if g('bridge','no')!='no' else -1 if g('tunnel','no')!='no' else 0
  typ=3 if rail in ['subway','monorail','light_rail'] else 2 if rail else 1 if k in ('motorway','trunk','primary','secondary','tertiary') else 0
  R.append([typ,w,b,int(one),nm,flat(vv)]);C['r'+str(typ)]+=1;C['bridge']+=b==1;continue
 if closed:
  k=1 if g('natural') in ('water','bay') or g('waterway')=='riverbank' else 2 if g('leisure') in ['park','garden','golf_course','pitch','nature_reserve'] or g('natural') in ('wetland','wood','scrub','grassland') or g('landuse') in ('forest','grass','recreation_ground','meadow') else 3 if g('natural') in ['sand','beach'] else 0
  if k:A.append([k,flat(vv[:-1])])
print(C,len(B),len(A),len(R),len(P),len(coast),flush=True)
box=s.box(-8800,-34300,16300,13900)
parts=list(ops.polygonize(ops.unary_union([box.boundary]+[l.intersection(box) for l in coast])))
print('parts',len(parts),[(int(p.area/1e6),p.contains(s.Point(0,0)),p.contains(s.Point(-7000,0))) for p in parts if p.area>1e6])
sea=[]
for p in parts:
 if p.contains(s.Point(-7000,0)):
  sea.append([flat(p.exterior.coords)]+[flat(i.coords) for i in p.interiors if s.Polygon(i).area>350])
for name,arr in zip('brpaw',[B,R,P,A,sea]):
 Path(name+'.json').write_text(json.dumps(arr,ensure_ascii=False,separators=(',',':')))
