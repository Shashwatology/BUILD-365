"""blender -b -t 4 -P tools/models.py"""
import bpy as b,os,math,random
from mathutils import Vector
random.seed(37)
ops=b.ops
mats={}
def mat(c):
 if c not in mats:
  m=b.data.materials.new(c);m.diffuse_color=tuple((x/255)**2.2 for x in bytes.fromhex(c))+(1,);m.roughness=.38
  if c==steel:m.metallic=.45
  mats[c]=m
 return mats[c]
def wipe():
 ops.object.select_all(action="SELECT");ops.object.delete()
def export(n):
 ops.export_scene.gltf(filepath=os.path.abspath('game/'+n+'.glb'),export_format='GLB',export_apply=True,export_yup=True)
def form(x,y,h,w,l,d,c,r=0,oval=False,ang=0):
 if oval:ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,location=(x,y,h))
 else:ops.mesh.primitive_cube_add(size=2,location=(x,y,h))
 o=b.context.object;o.scale=(w/2,l/2,d/2);o.data.materials.append(mat(c))
 ops.object.transform_apply(location=False,rotation=False,scale=True)
 if oval:ops.object.shade_smooth()
 elif r:
  m=o.modifiers.new('Edge','BEVEL');m.width=r;m.segments=3
  ops.object.modifier_apply(modifier=m.name)
 o.rotation_euler.y=ang
 return o
def ball(x,y,z,w,l,h,c,ang=0):return form(x,y,z,w,l,h,c,oval=True,ang=ang)
def rod(p,q,w,c):
 v=Vector(q)-Vector(p);o=form(*((Vector(q)+Vector(p))/2),w,w,v.length,c,w*.32);o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
def join(n,p=(0,0,0)):
 ops.object.select_all(action="DESELECT")
 for o in b.context.scene.objects:
  if not o.get('done'):o.select_set(True);b.context.view_layer.objects.active=o
 ops.object.join();o=b.context.object;o.name=n;o['done']=True
 b.context.scene.cursor.location=p;ops.object.origin_set(type='ORIGIN_CURSOR')
 ops.object.transform_apply(location=False,rotation=True,scale=True)
black='171924';steel='929ba3';white='eae5cd';glass='243347';gold='f5ac24';red='af234f';khaki='b99764'
def human(kind):
 wipe()
 skin=['975339','a96242','864733'][kind];shirt=['126166',khaki,'be442b'][kind];pants=['253042','8c6941','363348'][kind]
 ball(0,0,1.22,.46,.285,.61,shirt);form(0,0,1.21,.37,.25,.48,shirt,.085)
 ball(0,0,.98,.38,.27,.29,pants);form(0,0,1.01,.39,.28,.063,black,.025)
 form(0,.147,1,.083,.018,.05,steel)
 ball(0,0,1.51,.145,.14,.23,skin)
 ball(0,.015,1.675,.245,.245,.317,skin)
 ball(0,.049,1.61,.199,.182,.172,skin)
 ball(0,.138,1.64,.049,.051,.069,skin)
 ball(0,-.025,1.746,.269,.278,.22,black)
 ball(0,-.081,1.678,.238,.147,.202,black)
 if kind==1:
  ball(0,0,1.804,.311,.327,.126,khaki);form(0,.151,1.78,.24,.141,.025,black,.01)
  form(0,.155,1.826,.044,.018,.043,gold);ball(0,.136,1.596,.132,.03,.033,black)
  for k in range(5):ball(0,.145,1.13+.066*k,.014,.01,.014,gold)
 elif kind==0:
  form(0,-.182,1.266,.34,.169,.457,'202535',.066);form(0,-.27,1.208,.293,.06,.218,'353c49',.024)
  form(0,-.307,1.26,.214,.01,.014,gold);form(0,-.274,1.397,.091,.01,.055,'eaa335',.007)
  for i in range(16):ball(random.uniform(-.096,.096),random.uniform(-.09,.06),random.uniform(1.77,1.83),.11,.115,.099,black)
 for s in [-1,1]:
  ball(s*.12,.008,1.657,.04,.043,.068,skin);ball(s*.05,.129,1.683,.032,.016,.017,black)
  ball(s*.05,.127,1.711,.067,.016,.013,black)
  if kind==0:rod((s*.129,.14,1.16),(s*.153,.08,1.498),.043,black)
  if kind==1:
   form(s*.11,.122,1.32,.102,.03,.121,khaki,.01);form(s*.16,0,1.48,.108,.075,.022,'745435');form(s*.11,.143,1.395,.087,.012,.022,black)
 join('Torso',(0,0,1.01))
 for s,k in [(-1,'L'),(1,'R')]:
  x=.225*s
  ball(x,0,1.32,.166,.204,.329,shirt,-.184*s)
  ball(x+s*.036,.008,1.15,.129,.132,.31,shirt if kind!=1 else skin,-.08*s)
  ball(x+s*.045,.043,1.008,.092,.097,.185,skin)
  ball(x+s*.045,.074,.902,.085,.096,.164,skin)
  join('Arm'+k,(x,0,1.431))
  x=.105*s
  ball(x,0,.745,.194,.238,.501,pants);form(x,0,.668,.159,.189,.359,pants,.054)
  join('Thigh'+k,(x,0,.929))
  ball(x,-.018,.344,.141,.169,.432,pants);form(x,-.01,.248,.126,.14,.329,pants,.04)
  form(x,.043,.096,.156,.299,.15,black,.052);form(x,.043,.036,.16,.308,.044,white if kind==0 else black,.016)
  join('Shin'+k,(x,0,.51))
 export(['isha','officer','porter'][kind])
for i in range(3):human(i)
wipe()
form(0,0,.77,3.45,19.9,.45,black,.13);form(0,0,1,3.52,20,.17,steel,.05)
form(0,0,3.95,3.58,20,.43,'aeaeb6',.21)
for i in [-6,0,6]:
 form(0,i,4.23,2.2,3,.3,steel,.13)
 for j in range(9):form(0,i-1.1+j*.263,4.39,1.41,.12,.02,black)
for s in [-1,1]:
 x=1.71*s
 for l,r in [(-10,-6.96),(-5.05,-.96),(.96,5.05),(6.96,10)]:
  m=(l+r)*.5
  form(x,m,2.43,.098,r-l,2.76,white,.035)
  form(x+s*.062,m,1.65,.044,r-l,1.13,red)
  form(x+s*.062,m,3.57,.044,r-l,.1,red)
  for j in [-1,1]:
   y=m+j*(r-l)*.244
   form(x+s*.071,y,2.799,.071,(r-l)*.428,1.127,black,.035)
   form(x+s*.11,y,2.79,.026,(r-l)*.405,1.01,glass)
   for h in range(5):form(x+s*.138,y,2.43+h*.144,.027,(r-l)*.419,.022,steel)
  form(1.249*s,m,1.45,.731,r-l-.19,.22,'315470',.077)
 for y in (-6,0,6):
  for j in [-1,1]:
   rod((x,y+j*.923,1.1),(x,y+j*.923,3.73),.058,steel)
  form(x,y,3.581,.132,1.9,.331,red)
 for y in (-7,7):
  for j in [-1,1]:ball(s*1.36,y+j*.86,.481,.351,.957,.957,black)
 y=s*9.94
 form(0,y,2.48,3.5,.21,2.98,gold,.089)
 form(0,y+s*.106,2.99,3.21,.073,1.718,black,.036)
 form(0,y+s*.149,3.57,1.726,.023,.32,'211d18')
 for j in [-1,1]:
  form(j*.78,y+s*.15,2.783,1.434,.036,1.028,glass,.014)
  rod((j*.19,y+s*.179,2.32),(j*.92,y+s*.179,2.936),.04,black)
  form(j*1.28,y+s*.128,1.601,.51,.076,.316,black,.034)
  for u in [-1,1]:ball(j*1.28+u*.12,y+s*.17,1.601,.19,.074,.19,white)
 for j in range(11):form((j-5)*.242,y,.673,.063,.128,.698,steel)
form(0,0,3.713,.223,19,.042,white)
join('EMU');export('local')
