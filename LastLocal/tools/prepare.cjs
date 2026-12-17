// Offline geometry compiler. Input is the exported ODbL database.
const T=require('./three.cjs'),fs=require('fs'),z=require('zlib')
let data=JSON.parse(fs.readFileSync(process.argv[2]))
const [B,R,P,A,W]=Array.isArray(data)?data:[data.buildings,data.ways,data.points,data.areas,data.sea]
let tiles={},nodes=0
function tile(x,y){return tiles[Math.floor(x/240)+','+Math.floor(y/240)]??=[[],[],[]]}
for(const [h,s,v] of B){
 const pts=[]
 for(let j=0;j<v.length;j+=2){let p=new T.Vector2(v[j],v[j+1]);if(!p.equals(pts.at(-1)||{}))pts.push(p)}
 if(pts.length<3)continue
 let tris=T.ShapeUtils.triangulateShape(pts,[]).flat()
 if(!tris.length)continue
 tile(...v.slice(0,2))[0].push([h,pts.flatMap(p=>p.toArray()),tris,s])
 nodes++
}
for(let [k,w,b,o,name,v] of R){
 if(b<0)continue
 for(let j=2;j<v.length;j+=2){
 let a=new T.Vector2(v[j-2],v[j-1]),d=new T.Vector2(v[j],v[j+1]),n=Math.ceil(a.distanceTo(d)/80)
 for(let i=0;i<n;i++){
 let p=a.clone().lerp(d,i/n),q=a.clone().lerp(d,(i+1)/n)
 tile(p.x,p.y)[1].push([Math.round(p.x),Math.round(p.y),Math.round(q.x),Math.round(q.y),k,w,b,name])
 }}}
for(let p of P)if(['Shop','Food','Landmark','Station','Metro'].includes(p[2]))tile(p[0],p[1])[2].push(p.slice(0,4))
const stations=['Churchgate','Marine Lines','Charni Road','Grant Road','Mumbai Central','Mahalaxmi','Lower Parel','Prabhadevi','Dadar','Matunga Road','Mahim Junction','Bandra','Khar Road','Santa Cruz','Vile Parle','Andheri','Jogeshwari (Western Line)','Ram Mandir','Goregaon','Malad','Kandivali','Borivali']
const path=require('./route.json').map(([x,z])=>new T.Vector3(x,0,z))
let route=[0]
for(let j=1;j<path.length;j++)route.push(route.at(-1)+path[j-1].distanceTo(path[j]))
let stops=stations.map(name=>{
 let [x,y]=P.find(p=>p[2]=='Station'&&p[3]==name)
 let v=new T.Vector3(x,0,y),t=new T.Vector3(),best=1e9,m=0
 for(let j=1;j<path.length;j++){
 let line=new T.Line3(path[j-1],path[j]);line.closestPointToPoint(v,true,t)
 if(t.distanceTo(v)<best){best=t.distanceTo(v);m=route[j-1]+t.distanceTo(path[j-1])}}
 return [name.split(' (')[0],Math.round(m)]
})
let files=[[],[],[],[],[],[]]
for(let [key,val] of Object.entries(tiles))files[Math.abs(parseInt(key))%6].push([key,val])
for(let [i,f] of files.entries())fs.writeFileSync('game/world/'+i+'.gz',z.gzipSync(JSON.stringify(f)))
fs.writeFileSync('game/world/line.json',JSON.stringify([require('./route.json'),stops]))
fs.writeFileSync('game/world/places.gz',z.gzipSync(JSON.stringify(P)))
console.log(nodes,stops)
