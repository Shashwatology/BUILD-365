import json,networkx as nx,math
b,r,p,a,w=json.load(open('/tmp/map.json'))
g=nx.Graph()
for t,width,br,o,n,v in r:
 if t==2:
  for i in range(2,len(v),2):
   u=tuple(v[i-2:i]);q=tuple(v[i:i+2])
   g.add_edge(u,q,weight=math.dist(u,q))
root=(-1335,7261);comp=nx.node_connected_component(g,root)
print(len(comp))
stops=[(-1351,7142),(-1714,6004),(-2291,5331),(-2546,4057),(-2178,3367),(-1662,1935),(-1024,478),(-432,-827),(300,-2128),(23,-6086),(676,-13250),(1828,-25358)]
end=min(comp,key=lambda v:math.dist(v,stops[-1]))
path=nx.shortest_path(g,root,end,weight='weight')
for j in stops:
 q=min(path,key=lambda v:math.dist(v,j));print(j,q,round(math.dist(j,q)),round(sum(math.dist(u,v) for u,v in zip(path,path[1:path.index(q)+1]))))
print(path[:14]);json.dump(path,open('tools/route.json','w'))
