import osmium as o, json, time,sys
start=time.time()
f=open('raw','w')
def put(a,b,c):f.write(json.dumps([a,b,c],ensure_ascii=False,separators=(',',':'))+'\n')
def xy(p):return (int(round((p.lon-72.84)*1053000)),int(round((19-p.lat)*1107000)))
def near(p):return 72.744<p.lon<73.006 and 18.86<p.lat<19.318
layers='highway railway building natural landuse leisure waterway aeroway'.split()
key=layers+' name name:en name:mr place tourism shop amenity historic man_made bridge tunnel layer height building:levels lanes oneway station public_transport construction route water width'.split()
proc=o.FileProcessor('mumbai.osm.pbf',o.osm.NODE|o.osm.WAY).with_locations().with_filter(o.filter.KeyFilter(*layers,'name','name:en'))
i=0
for a in proc:
 if a.is_node():
  if not near(a.location) or not ('name' in a.tags or 'name:en' in a.tags):continue
  put('n',xy(a.location),{k:v for k,v in a.tags if k in key})
 elif a.is_way() and len(a.nodes)>1:
  ps=a.nodes
  if not ps[0].location.valid():continue
  if not near(ps[0].location) and not (len(ps)>15 and any(near(n.location) for n in ps if n.location.valid())):continue
  tags={k:v for k,v in a.tags if k in key}
  put('w',[xy(n.location) for n in ps if n.location.valid()],tags)
 else:continue
 i+=1
 if i%100000==0:print(i,time.time()-start,flush=True)
print(i,time.time()-start)
