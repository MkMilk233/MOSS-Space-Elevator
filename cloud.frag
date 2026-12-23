#version 430 core
// Camera-matched linear depth compositing. Lengths in the same units as sequence.py.
// The density field is evaluated in 3D along each ray, sampled again toward the
// hot core and the sky so that exposed turbulent rims scatter more than interiors.
in vec2 uv;
out vec4 rgba;
uniform sampler2D raw,iceMap,passMap;
uniform sampler2D depthMap;
uniform sampler3D noiseTable;
uniform sampler2D sparkMap;
uniform vec3 eye;
uniform mat3 basis;
uniform vec2 wh;
uniform float fov,seconds,originZ,quality,shutter;
uniform int ascent,downlink;
#define sat(x) clamp(x,0.,1.)
const vec2 lane13=vec2(-127.,-110.);
float sq(float x){return x*x;}
const vec2 jet=vec2(20.63132286,14.76593018);
const mat3 spin=mat3(0.,.8,.6,-.8,.36,-.48,-.6,-.48,.64);
float rand(vec2 p){return fract(52.982*fract(dot(p, vec2(.067111,.005837))));}
vec3 cloudNoise(vec3 p){return textureLod(noiseTable,(p+.5)/64.,0.).xyz-.5;}
float n(vec3 p){return textureLod(noiseTable,(p+.5)/64.,0.).x-.5;}
float fb(vec3 p){
 float f=.60*n(p);
 p=spin*p*2.071;f+=.33*n(p);
 p=spin*p*2.027;f+=.18*n(p);
 p=spin*p*2.118;f+=.10*n(p);
 return f;
}
float t,s;
// Density is the actual pressure-projected grid, stored using a square-root transfer.
// Turbulence below the voxel size perturbs only the edge, not the simulated trajectory.
uniform sampler3D mass;
const vec3 low=vec3(-112.,-100.,-90.);
const vec3 span=vec3(224.,140.,112.);
float rawMass(vec3 p){
 vec3 a=(p-low)/span;
 vec3 edge=min(a,1.-a);
 float k=smoothstep(0.,.051,min(edge.x,min(edge.y,edge.z)));
 return k*sq(textureLod(mass,a,0.).r);
}
vec3 micro(vec3 p){
 vec3 drift=vec3(mix(-5.6,6.1,smoothstep(-13.,21.,p.x)),-4.66,6.59)*s;
 vec3 u=(p-drift)*.239;
 vec3 f=cloudNoise(u+vec3(.08*s,-.044*s,.032*s));
 u=spin*(u+.86*f)*2.138;
 f+=.583*cloudNoise(u);
 u=spin*(u+.57*f)*2.043;
 f+=.311*cloudNoise(u);
 f+=.144*cloudNoise((spin*u)*2.191);
 return f;
}
float density(vec3 point,float rawValue){
 vec3 f=micro(point);
 float d=rawMass(point+3.48*f);
 float grain=fb((point+f-vec3(0.,-4.,4.8)*s)*1.38);
 float erosion=1.+2.10*grain+1.36*(f.y-f.z);
 return max(0.,mix(rawValue,d,.834)*max(.066,erosion));
}
vec3 scatter(vec3 p,float den,float fuel){
 p+=1.91*micro(p);vec2 c=sign(p.xy)*jet;
 vec3 v=vec3(c-p.xy,max(5.,-p.z-51.+max(0.,originZ+2.)*.49));
 float dist=length(v);
 vec3 dir=v/dist;
 vec3 sun=normalize(vec3(.01,.649,.751));
 float occ=1.48*rawMass(p+dir*1.15)+2.47*rawMass(p+dir*3.26)+4.35*rawMass(p+dir*6.74)+6.1*rawMass(p+dir*11.8)+9.9*rawMass(p+dir*19.7);
 float sky=1.55*rawMass(p+sun*1.25)+2.55*rawMass(p+sun*3.43)+3.96*rawMass(p+sun*6.46)+6.73*rawMass(p+sun*11.93)+11.63*rawMass(p+sun*21.6);
 float height=smoothstep(-89.,-29.,p.z);
 float direct=exp(-1.37*sky)*(.14+.86*height);
 float diff=.032+.275*height+.62*direct;
 vec3 col=vec3(.208,.257,.311)*diff+vec3(.61,.652,.699)*direct;
 col+=vec3(.093,.095,.11)*exp(-.143*sky)*(.46+.54*height);
 float illum=(1.-.88*smoothstep(17.,120.,originZ))*(.012+.097*exp(-occ*.29)+1.17*exp(-occ*.942))*fuel;
 illum*=1./(1.+dist*dist*.0041)*(1.-smoothstep(14.,71.,dist));
 col+=mix(vec3(.965,.282,.068),vec3(1.,.574,.262),exp(-.027*dist))*illum*4.48;
 return col;
}

// JET FIELD V10
// Four independent exhaust fields, packed as XY quadrants. In each moving
// grid +X lies along the pair of nozzles and +Z runs down the plume.
// R = sqrt(0.8 * thermal excess), G = sqrt(exhaust fraction).
uniform sampler3D jetFlow;
vec3 flame(vec3 ro,vec3 rd,vec2 c,float depth,out float zhit,out float haze){
 vec2 axis=normalize(c);
 vec2 side=vec2(-axis.y,axis.x);
 vec3 p=vec3(dot(ro.xy-c,axis),dot(ro.xy-c,side),originZ-5.575-ro.z);
 vec3 v=vec3(dot(rd.xy,axis),dot(rd.xy,side),-rd.z);
 vec3 invV=1./(v+1.e-8);
 vec3 lowT=(vec3(-12.,-12.,-.12)-p)*invV;
 vec3 highT=(vec3(12.,12.,128.)-p)*invV;
 vec3 entry=min(lowT,highT),leave=max(lowT,highT);
 float begin=max(.0,max(max(entry.x,entry.y),entry.z));
 float end=min(depth,min(min(leave.x,leave.y),leave.z));
 float closest=-dot(p.xy,v.xy)/max(.0001,dot(v.xy,v.xy));
 zhit=closest;
 haze=0.;
 if(end<=begin)return vec3(0.);
 vec3 mid=p+v*closest;
 float rad=min(12.,3.2+.226*max(0.,mid.z));
 if(length(mid.xy)>rad+.87+4.*abs(v.z))return vec3(0.);
 vec2 quadrant=step(vec2(0.),c)*.5;
 float phase=dot(quadrant,vec2(9.486,3.728))+quadrant.x*quadrant.y*11.824;
 float dRay=1./max(.14,length(v.xy));
 float clipLen=(rad+.82+2.5*abs(v.z))*dRay;
 begin=max(begin,closest-clipLen);
 end=min(end,closest+clipLen);
 if(end<=begin)return vec3(0.);
 float ds=(.216+.108*smoothstep(1.,64.,mid.z))/clamp(quality,.94,1.59);
 float steps=clamp(ceil((end-begin)/ds),3.,138.);
 ds=(end-begin)/steps;
 float cursor=begin+ds*(.23+.54*rand(gl_FragCoord.xy));
 vec3 result=vec3(0.);
 // alpha is remaining transmittance between the viewer and this step.
 float alpha=1.,weight=.0,zsum=.0;
 vec3 coordMul=vec3(1./48.,1./48.,1./128.);
 vec3 coordAdd=vec3(quadrant+.25,0.);
 float throttle=smoothstep(.006,.328,s+.039*sin(1.73*phase+.3));
 for(int i=0;i<138;i++,cursor+=ds){
  if(float(i)>=steps||alpha<.001)break;
  vec3 local=p+v*cursor;
  float h=max(0.,local.z);
  float r=length(local.xy);
  float f=smoothstep(.33,7.38,h);
  float maturity=smoothstep(.8,42.,h);
  float blend=smoothstep(0.,2.6,h);
  float rim=1.-smoothstep(9.85,11.95,max(abs(local.x),abs(local.y)));
  if(rim<.001||r>min(16.,3.+.33*h))continue;
  // Stretch fine-scale turbulent detail along the direction of travel.
  // Fetch transported temperature and exhaust fraction at the same point.
  vec3 u=vec3(local.xy*.54,(h+.0021*h*h)*.135-s*8.53+phase*9.417);
  vec3 w=cloudNoise(u);
  vec3 v1=cloudNoise(spin*(u+.56*w)*2.33+phase);
  vec3 edgeQ=(u+.52*w+.21*v1)*5.26;
  vec3 v2=cloudNoise(edgeQ)*.56+.22*(cloudNoise(edgeQ+vec3(0.,0.,.59))+cloudNoise(edgeQ-vec3(0.,0.,.59)));
  vec3 drift=w+.54*v1+.27*v2;
  vec3 displaced=local+(.016+.57*blend+1.74*f+1.41*maturity)*drift*vec3(1.,1.,1.45);
  displaced.xy=clamp(displaced.xy,vec2(-11.78),vec2(11.78));
  vec2 fields=textureLod(jetFlow,coordAdd+coordMul*displaced,0.).rg;
  fields=fields*fields*vec2(1.25,1.);
  // A short volumetric gather approximates forward-scatter in the humid
  // entrained air. Integrate only where the neighbouring gas is energetic.
  float turn=2.4*float(i)+phase;
  vec2 gutter=vec2(cos(turn),sin(turn))*(1.23+1.86*f)/48.;
  vec3 pt=coordAdd+coordMul*local;
  vec2 tc0=quadrant+.0048,tc1=quadrant+.4952;
  float nearT=textureLod(jetFlow,vec3(clamp(pt.xy+gutter.xy,tc0,tc1),pt.z),0.).r;
  nearT+=textureLod(jetFlow,vec3(clamp(pt.xy-gutter.xy,tc0,tc1),pt.z),0.).r;
  nearT+=textureLod(jetFlow,vec3(clamp(pt.xy+vec2(gutter.y,-gutter.x),tc0,tc1),pt.z),0.).r;
  nearT+=textureLod(jetFlow,vec3(clamp(pt.xy-vec2(gutter.y,-gutter.x),tc0,tc1),pt.z),0.).r;
  float mist=nearT*nearT*.0207*blend*rim*(1.-smoothstep(49.,95.,h));
  haze+=ds*mist*.57;
  result+=alpha*mist*ds*vec3(1.,.545,.232);
  if(fields.x<.03)continue;
  float bell=length(vec2(abs(local.x)-1.04,local.y));
  float seal=mix(1.-smoothstep(.714,.855,bell),1.,smoothstep(.05,2.75,h));
  float flamelet=dot(vec3(.35,.49,-.68),w)+dot(vec3(.49,-.45,.34),v1)+.42*v2.z;
  // Small filaments in the shear layer are stretched by faster gas at
  // the centreline. Their advection is locked to each engine, not the camera.
  vec3 streak=cloudNoise(vec3((local.xy+.42*drift.xy)*1.57,phase*6.23+.083*h-s*7.71));
  flamelet=flamelet*.88+streak.x*.49;
  float T=fields.x*(1.+(.059+.242*f+.243*maturity)*flamelet);
  float Y=fields.y;
  float wave=h/(3.94+.047*h)+.25*f*drift.z+.065*sin(24.*s+phase);
  float shock=exp(-.102*h)*sin(6.283185*wave+1.75*(bell-.46))*(.71+.29*throttle);
  T=max(0.,T*(1.+.176*shock));
  float edge=seal*rim*(1.-smoothstep(105.,127.,h))*smoothstep(-.1,.02,local.z);
  float burn=sqrt(max(.0,Y*(1.-Y)))*2.;
  float tau=ds*max(0.,T)*(.168*Y+.142*burn)*edge;
  float a=1.-exp(-tau);
  float brightness=(8.53+29.88*exp(-.236*h))*pow(clamp(T,.03,1.18),3.59)*(1.+burn*1.12);
  float activeMix=burn*burn*smoothstep(2.6,15.,h)*(1.-smoothstep(36.,69.,h));
  brightness+=activeMix*(1.8+2.52*max(0.,T-.23))*(1.+streak.z*.61)*smoothstep(.075,.38,T);
  float hot=smoothstep(.57,1.104,T);
  vec3 emission=mix(vec3(1.,.257,.045),vec3(1.,.646,.302),hot);
  emission+=vec3(0.,.041,.139)*max(0.,shock);
  float radiance=alpha*a*brightness;
  result+=emission*radiance;
  zsum+=radiance*cursor;
  weight+=radiance;
  alpha*=1.-a;
  haze+=ds*.137*edge*fields.x*(.42+.91*burn)*blend;
 }
 // Report the first moment of emission to the enclosing smoke integrator.
 if(weight>.0001)zhit=zsum/weight;
 haze=min(.87,haze);
 // The caller adds the returned radiance, so subtract the obscured part
 // of the incoming background locally rather than darkening the final grade.
 vec3 screen=textureLod(raw,uv,0.).rgb;
 vec3 extinguished=screen*vec3(.98,1.,1.09)*min(.44,(1.-alpha)*.622);
 return result-extinguished*smoothstep(.08,1.94,result.r);
}

uniform sampler2D prevImg,nextImg,prevZ,nextZ;
uniform sampler2D shardMap;
vec3 specks15(vec3 bg,vec2 st){
 vec4 flakes=textureLod(shardMap,st,0.);
 return bg*(1.-clamp(flakes.a,0.,1.))+flakes.rgb;
}
uniform vec3 prevEye,nextEye;
uniform mat3 prevBasis,nextBasis;
uniform vec2 prevCam,nextCam;
uniform int neighbours;

// During the two short ignition pulses the indirect orange reflection is sparse.
// Gather linear radiance on the same piece of metal before comparing moving samples.
float pulse9(){
 return smoothstep(5.34,5.57,s)*(1.-smoothstep(6.36,6.62,s))+smoothstep(7.003,7.144,s)*(1.-smoothstep(7.506,7.748,s));
}
vec3 plate9(sampler2D img,sampler2D depth, vec2 point,float z,vec3 c,float maxGain) {
 float g=maxGain*(1.-smoothstep(.071,.437,dot(c,vec3(.235,.681,.084))));
 if(g<.002)return c;
 float rad=clamp(wh.x/3840.,.58,1.);
 vec3 total=c*1.6;
 float norm=1.6;
 for(int a=-3;a<=3;a++)for(int b=-3;b<=3;b++){
   if((a==0&&b==0)||(a*a+b*b>13))continue;
   vec2 q=vec2(a,b);
   vec2 at=point+q*(1.482*rad)/wh;
   float dep=textureLod(depth,at,0.).r;
   vec3 sampleColor=max(vec3(0.),textureLod(img,at,0.).rgb);
   float lum=dot(sampleColor,vec3(.235,.681,.084));
   float range=abs(dep-z)/max(.064,.00237*z);
   float d=dot(abs(sampleColor-c)/(c+sampleColor+.061),vec3(.23,.59,.18));
   float w=exp(-range-.114*dot(q,q)-8.6*d*d)/(1.+lum*.8);
   total+=w*sampleColor;norm+=w;
 }
 return mix(c,total/norm,g);
}


vec4 lookupPair(sampler2D im,sampler2D dp,vec3 e,mat3 bs,vec2 k,vec3 surface,vec3 ref,float cabin){
 vec3 ray=surface-e;
 ray.z+=cabin*(k.y-originZ);
 vec3 lc=ray*bs;
 vec2 coord=vec2(.5)+lc.xy*vec2(1.,-wh.x/wh.y)/(-lc.z*k.x);
 if(any(greaterThan(abs(coord-.5),vec2(.499))))return vec4(0.);
 float a=-lc.z;
 float err=abs(texture(dp,coord).r-a);
 float vis=1.-smoothstep(.00051,.0038,err/a);
 vec3 sampleRGB=texture(im,coord).rgb;
 if(ascent==0&&a<173.&&vis>.001&&pulse9()>.0001){
  sampleRGB=plate9(im,dp,coord,textureLod(dp,coord,0.).r,sampleRGB,.974*pulse9());
 }
 vec3 diff=abs(ref-sampleRGB)/(.043+ref+sampleRGB);
 float prob=vis*(1.-smoothstep(.29,.96,length(diff)));
 return vec4(sampleRGB,1.)*prob*.84;
}
vec3 integrateFrames(vec3 original,vec3 surface){
 vec3 l=abs(surface-vec3(ascent==1?vec2(0.):lane13,originZ));
 float car=float(l.x<24.5&&l.y<19.&&l.z<7.9);
 vec4 a=lookupPair(prevImg,prevZ,prevEye,prevBasis,prevCam,surface,original,car);
 vec4 b=lookupPair(nextImg,nextZ,nextEye,nextBasis,nextCam,surface,original,car);
 vec4 total=vec4(original,1.)+a+b;
 return total.xyz/total.w;
}
vec3 stabilize(vec2 st,vec3 c,float z){
 // Spatial sample rejection in scene-linear space for low-sample Cycles frames.
 vec3 sum=c*2.6;float w=2.6;
 vec2 px=1./wh;
 float Y=dot(c,vec3(.25,.62,.13));
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
   if(i==0&&j==0)continue;
   vec2 nu=st+px*vec2(i,j);
   vec3 a=texture(raw,nu).rgb;
   float Z=texture(depthMap,nu).r;
   float q=dot(a,vec3(.25,.62,.13));
   float wt=exp(-abs(z-Z)/max(z*.018,.08))*exp(-abs(q-Y)/(Y*.81+.022));
   sum+=a*wt;w+=wt;
 }
 return mix(c,sum/w,ascent==1?.92:.62);
}
// Unconfined plume of propellant products, dust and fragments.
// A local cone widens with time of flight. No ambient buoyancy at altitude.
// Both volumes are tied to a moving leak on SEV-07. Integrate up to the visible surface.
uniform vec3 rupture,auxRupture,tiltInner16,tiltOuter16;
uniform mat3 turn07;
vec3 vent(vec3 col, vec3 rd,float z,vec3 center,vec3 dir,float scale, float seed,vec3 tilt){
 vec3 a=(center-eye)/scale;
 vec3 b=a+dir*24.;
 float at=dot(b,rd);
 float rr=dot(b-rd*at,b-rd*at);
 if(rr>1406.25||at< -37.5||z/scale<at-37.5)return col;
 float radius=sqrt(max(0.,1406.25-rr));
 float hi=min(z/scale+.48,at+radius);
 float lo=max(1.,at-radius);
 if(lo>=hi)return col;
 float dt=.292/quality;
 float jitter=rand(gl_FragCoord.xy*.321+seed);
 vec3 L=vec3(0.);
 float trans=1.;
 float pulse=exp(-sq((s-2.565)/.083));
 float burn=.97+.105*cos(51.*s+seed)+.125*sin(28.*s-seed)+1.63*pulse;
 vec3 side=normalize(cross(dir,vec3(1.,.31,0.)));
 for (float t=lo+jitter*dt;t<hi;t+=dt){
  vec3 p=t*rd-a;
  float h=dot(p,dir);
  if(h< -1.9||h>=53.)continue;
  float d=max(.05,h);
  float width=1.783+.231*d;
  vec3 q=p-h*dir-tilt*sq(d/53.);
  float emitted16=s-d*scale/58.;
  if(dot(q,q)>3.9*width*width)continue;
  vec3 v=(p-dir*(s-2.36)*28.)+vec3(seed);
  vec3 displacement=cloudNoise(v*.177)+.37*cloudNoise(spin*v*.473);
  vec3 flow=q+displacement*(.73+width*.76)+side*(.079*d*sin(d*.21-s*5.+seed));
  float r=length(flow)/width;
  if(r>1.43)continue;
  float nu=fb(.66*(v+1.18*displacement));
  float wisp=fb(spin*v*.239+displacement*.92);
  float density=1.-smoothstep(.035,1.23,r-.82*nu-.54*wisp);
  float fleck=max(.005,1.+4.7*wisp+4.69*nu);
  float amount=.772*density*fleck*(1.-smoothstep(27.,53.,h))*smoothstep(-1.78,.32,h)/(1.+d*.093);
  float feed16=smoothstep(-.98,.35,emitted16)*(1.-smoothstep(3.41,4.29,emitted16));
  amount*=feed16*(.245+.755*smoothstep(.39,1.92,emitted16));
  float fire=(.79+.24*sin(37.*emitted16+seed)+pulse*1.19)*smoothstep(-1.65,-.23,h)*(.37+.63*smoothstep(.84,2.17,emitted16));
  float glow=fire*exp(-d*.19)*max(.062,1.+1.44*wisp+2.8*nu);
  float temp=glow*max(0.,1.14-.91*r+1.4*wisp+1.19*nu);
  float tip=smoothstep(.34,.91,temp);
  vec3 ash=mix(vec3(.006,.008,.012),vec3(.26,.304,.356),smoothstep(.08,1.12,r*.79+1.56*wisp+.85*nu+.41*dot(flow,vec3(-.47,-.56,.68))/width));
  ash*=.68+.62*smoothstep(5.,36.,h);
  vec3 c=ash+vec3(.916,.19,.032)*(.48*glow+1.1*temp*burn);
  c+=mix(vec3(1.,.184,.012),vec3(1.,.677,.34),smoothstep(.68,2.46,temp))*tip*burn*7.68;
  float alpha=1.-exp(-dt*amount);
  L+=trans*alpha*c;
  trans*=1.-alpha;
  if(trans<.012)break;
 }
 return L+trans*col;
}


// Exposure regions in scene coordinates track both cars during the camera swing.
// Keep nuisance sun glints out of the fire's exposure range.
uniform vec3 stream1,stream2,stream3,ruin;
float insideCar(vec3 x,vec3 dims){
 vec3 q=abs(x)/dims;
 return 1.-smoothstep(.94,1.23,max(q.x,max(q.y,q.z)));
}
#include "world15.glsl"
uniform vec3 planetCentre16;
vec3 coreEarth();
vec3 layerLight(vec3 c, vec3 p, vec3 rd,float z,float farSky){
 float vehicle=insideCar(p-vec3(lane13,originZ),vec3(24.5,18.9,8.4));
 float wreck=insideCar(p-ruin,vec3(27.,23.,13.6));
 float base=max(vehicle,wreck);
 float Y=dot(c,vec3(.26,.65,.09));
 float warm=smoothstep(.32,1.9,c.r-1.65*c.g);
 float range=smoothstep(140.,590.,z);
 float close=1.-smoothstep(45.,160.,z);
 float focus=mix(.817,.633,range);
 focus*=1.-.175*close;
 float act=smoothstep(1.94,2.36,s)*(1.-smoothstep(2.65,3.24,s));
 float early=1.-smoothstep(4.92,6.13,s);
 float key=mix(1.47,.92,early)*(1.-.103*act);
 float lit=mix(focus,mix(key,1.47,wreck),base);
 float keyLimit=mix(.912,1.86-.576*early,base);
 float saturation=mix(.75,.94,base);
 vec3 steel=mix(vec3(Y),c,saturation)*lit;
 steel*=1./(1.+max(0.,Y*lit-.105)/keyLimit);
 vec3 hot=c*(.386+.27*base+.069*range);
 c=mix(steel,hot,warm);
 // Weak reflected blue in the shadows. Deep separation without a global veil of fog.
 c*=mix(vec3(.794,.94,1.09),vec3(1.),smoothstep(.018,.146,Y));
 float horizon=exp(-pow(abs((rd.z+.345)*13.5),1.53));
 float edge=exp(-pow(abs((rd.z+.344)*46.7),1.36));
 if(farSky>.0){
  float y=max(.0,Y);

  // Use original radiance for the oceans. Compress high-frequency cloud contrast.
  float band=smoothstep(-.957,-.31,rd.z);
  float side=smoothstep(-.89,.27,rd.x);
  float glow=exp(-sq((rd.x+.81)*3.3))*exp(-sq((rd.z+.356)*8.2));
  float k=.397+.167*band;
  vec3 ocean=vec3(.742,.952,1.192)*y*k/(1.+1.21*y);
  ocean+=vec3(.00062,.0012,.0024)+vec3(.002,.004,.009)*band;
  ocean+=vec3(.046,.069,.105)*horizon+vec3(.059,.097,.146)*edge;
  ocean+=vec3(.084,.067,.038)*glow;
  ocean+=vec3(.001,.0021,.0036)*smoothstep(-.39,-.31,rd.z);
  ocean*=1.-.142*side;
  if(s<6.75||downlink>0){
   vec3 off=coreEarth()-eye;
   float axis=dot(rd,off);
   float disc=axis*axis-dot(off,off)+106180.*106180.;
   float limb=dot(rd,normalize(off))-sqrt(max(0.,1.-sq(106180./length(off))));
   if(axis>0.&&disc>0.)ocean=coast15(ocean,normalize(rd*(axis-sqrt(disc))-off),limb,y,.0);
  }
  c=mix(c,ocean,farSky);
 }
 return max(c,0.);
}
// Detached gas and a tapering fan of incandescent dust drift off the three failing sections.
// The cone is axis-aligned in 3D and clipped to the angular size and distance of each parent.
vec3 debrisTrace(vec3 bg,vec3 rd,float z,vec3 src,float id){
 vec3 v=src-eye;
 vec3 axis=normalize(vec3(-.34+.14*sin(1.+id),.08+.245*cos(1.74*id),1.));
 float d=dot(v,rd);
 if(d<10.||d>z+163.)return bg;
 vec3 h=axis-rd*dot(axis,rd);
 vec3 r=v-rd*d;
 float l=clamp(-dot(r,h)/max(.0001,dot(h,h)),0.,228.);
 float dep=d+l*dot(axis,rd);
 if(z<dep-19.)return bg;
 vec3 p=rd*dep-v-l*axis;
 float w=6.7+.162*l;
 if(dot(p,p)>w*w*4.84)return bg;
 vec3 seed=(v+eye+v*.01)*.0001+vec3(id*14.22);
 vec3 u=(p+axis*(l-32.*s))*.075+seed;
 vec3 warp=cloudNoise(u*.577)*1.65+.67*cloudNoise(u*1.25);
 float f=fb(u*1.7+warp*.546);
 float dist=length(p/w+warp*.62);
 float fall=(1.-smoothstep(92.,227.,l))*(1.-smoothstep(.17,1.61,dist-.76*f))/(1.+l*.014);
 float dust=.91*fall*max(.0,1.+f*3.92);
 float g=exp(-.5*sq(length(p)/(w*.86)))*exp(-l*.034);
 float a=smoothstep(-19.,-1.,z-dep);
 float event=exp(-sq((s-(id==1.?.94:id==2.?2.11:3.88))*9.81));
 float ember=.47+event*2.6+.112*sin(20.*s+id)+.098*cos(27.*s-id);
 float hot=max(0.,.33+2.34*f)*g*ember;
 vec3 tail=mix(bg,vec3(.007,.009,.011)+.052*max(0.,.35+f)*vec3(.74,.86,.97),clamp(dust,0.,.87));
 tail+=vec3(.95,.228,.047)*(hot+.165*g)+vec3(1.,.477,.133)*(1.08+event*5.65)*exp(-.146*length(r));
 return mix(bg,tail,a);
}


uniform sampler2D frictionMap;
uniform vec4 padGlow;
uniform float padZ;
// Subpixel contact, reflected heat and a faint orange image in the polished guide.
// Evaluate on world geometry so the rear lamp cannot shine through the car.
vec3 holdLight(vec3 col,vec3 rd,float z){
 if(dot(padGlow,vec4(1.))<.0001)return col;
 vec3 hit=eye+rd*z;
 for(int j=0;j<4;++j){
  float power=padGlow[j];
  if(power<.00015)continue;
  vec2 sg=vec2(j%2==0?-1.:1.,j<2?1.:-1.);
  vec2 pin=vec2(16.11,11.53)*sg;
  vec3 c=vec3(lane13+pin,originZ+padZ);
  vec3 v=c-eye;
  float k=dot(v,rd);
  vec3 q=v-rd*k;
  float sep=dot(q,q);
  float occl=smoothstep(-.32,.39,z-k);
  vec3 surf=hit-c;
  float b=length(surf);
  if(b<11.){
   float w=clamp(dot(col,vec3(.25,.63,.12))*2.4,.045,1.);
   col+=power*vec3(1.,.221,.032)*(.256+1.83*w)*exp(-.538*b);
   float l=length(surf.xy);
   float run=exp(-l*l*3.91)*exp(-abs(surf.z)*.23);
   col+=power*run*vec3(1.,.172,.022)*.67;
  }
  if(sep>52.)continue;
  vec3 glint=vec3(1.,.613,.213)*(10.81*exp(-12.*sep))+
      vec3(1.,.225,.034)*(.916*exp(-1.49*sep)+.172*exp(-.254*sep));
  vec3 diff=vec3(1.,.159,.018)*exp(-.091*sep)*.082;
  col+=power*(glint*occl+diff*smoothstep(-2.,.32,z-k));
 }
 return col;
}
// Malfunctioning guide shoes and short, asymmetric firing of the emergency jets.
// All geometry is in the same world-space units as the opaque Cycles pass.
// Call once after the sky and station volumes. No procedural warping of the plate.
float arcWindow(float a,float b,float time){
 return smoothstep(a,a+.027,time)*(1.-smoothstep(b-.048,b,time));
}
vec3 arcShoe(vec3 rd,float z,vec3 lip,float power,float phase){
 if(power<.001)return vec3(0.);
 vec2 radial=normalize(lip.xy);
 float side=lip.z>0.?1.:-1.;
 vec3 c=vec3(lane13+lip.xy+.63*radial+.72*side*vec2(-radial.y,radial.x),originZ+lip.z);
 vec3 ray=c-eye;
 float d=dot(ray,rd);
 if(d<=0. || d>z+1.7)return vec3(0.);
 vec3 offset=ray-rd*d;
 float r2=dot(offset,offset);
 if(r2>14.0)return vec3(0.);
 float cover=smoothstep(-1.46,.14,z-d);
 float flash=power*(.81+.19*sin(52.7*s+phase)+.22*sin(32.*s-3.13*phase));
 float ring=exp(-2.53*r2);
 float glow=exp(-.394*r2);
 float amp=flash*cover;
 // The scrape catches the rim of the sleeve, while reflected light is in the 3D plate.
 return amp*(vec3(1.,.68,.32)*(18.*exp(-14.*r2))
            +vec3(1.,.29,.046)*(2.85*ring+.172*glow));
}
float arcBurn(int k,float time){
 float p=0.;
 if(k==0){
  p=arcWindow(5.55,6.36,time)*(1.-.75*exp(-sq((time-5.682)*31.))
                            -.60*exp(-sq((time-6.127)*23.))
                            -.58*exp(-sq((time-6.282)*31.)));
  p+=.86*arcWindow(7.12,7.52,time)*(1.-.75*exp(-sq((time-7.263)*26.)));
 }else if(k==1){
  p=.43*arcWindow(5.59,5.95,time)*(.69+.27*cos((time-5.638)*50.));
 }else{
  p=.53*arcWindow(5.87,6.22,time)*(.71+.285*cos((time-5.91)*31.));
  p+=.55*arcWindow(7.23,7.47,time)*(.72+.25*cos((time-7.295)*61.));
 }
 return max(0.,p)*(.919+.112*sin(43.*time+float(k))+.073*cos(63.*time));
}
vec3 arcNozzle(vec3 rd,float z,vec2 xy,int k){
 // Intersect a conservative cylinder about a double bell. This also handles
 // the end-on camera without dividing by a near-zero projection along Z.
 vec3 a=vec3(lane13+xy,originZ-5.57)-eye;
 float reach=k==0?44.:24.;
 float limit=k==0?10.2:7.1;
 float parallel=max(1.e-9,dot(rd.xy,rd.xy));
 float b=dot(a.xy,rd.xy);
 float r0=dot(a.xy,a.xy)-limit*limit;
 float discr=b*b-parallel*r0;
 if(discr<0.)return vec3(0.);
 float delta=sqrt(discr);
 float nearT=max(.4,(b-delta)/parallel);
 float farT=min(z+.13,(b+delta)/parallel);
 if(abs(rd.z)>.00001){
  float a1=(a.z+.53)/rd.z;
  float a2=(a.z-reach)/rd.z;
  nearT=max(nearT,min(a1,a2));
  farT=min(farT,max(a1,a2));
 }else if(a.z<-.53 || a.z>reach)return vec3(0.);
 if(farT<=nearT)return vec3(0.);
 float seed=float(k)*6.23;
 float ds=max(.156/quality,(farT-nearT)/(139.*quality));
 vec2 axis=normalize(xy);
 vec2 side=vec2(-axis.y,axis.x);
 float jitter=rand(gl_FragCoord.xy+seed*.231);
 vec3 L=vec3(0.);
 float vis=1.;
 for(float u=nearT+jitter*ds;u<farT;u+=ds){
  vec3 p=rd*u-a;
  float h=max(0.,-p.z);
  float W=.74+.112*h;
  float outer=1.23+W*1.97;
  if(dot(p.xy,p.xy)>outer*outer)continue;
  // Collapse and reignition propagate down the plume rather than changing
  // all points at once. The effective luminous front lags the bell flash.
  float age=s-h*.00488;
  float fuel=arcBurn(k,age);
  if(fuel<.012)continue;
  float root=smoothstep(.0,4.9,h);
  float taper=1.-smoothstep(.37*reach,reach,h);
  if(taper<.001)continue;
  vec3 q=vec3(p.xy, h-s*51.)+vec3(seed,0.,seed*3.);
  vec3 curl=cloudNoise(q*vec3(.473,.473,.159))+.53*cloudNoise(q*vec3(1.21,1.21,.252));
  vec2 warped=p.xy+root*(curl.xy*.64*W+side*(.034*h*sin(seed+h*.52-s*34.)));
  vec3 v=vec3(warped,h-54.*s);
  float nf=fb(v*vec3(1.22,1.22,.287)+curl*.72);
  float pocket=fb(v*vec3(.61,.61,.138)+vec3(seed)+1.45*curl);
  float shock=sin(h*1.52/(1.+.021*h)+pocket*.96+seed);
  float lip=smoothstep(-.53,.04,-p.z);
  float knot=clamp(.75+1.38*pocket+.72*nf+.11*shock,.045,1.68);
  float width=W*(1.+.105*shock*exp(-h*.094)+.44*root*pocket);
  // Two differently fed throats share a shroud. Resolve both before the
  // shear layers merge, then break up into isolated oxidizer-rich pockets.
  float split=1.04*(1.-smoothstep(.75,8.2,h));
  float core=0.;
  float fringe=0.;
  for(int n0=0;n0<2;n0++){
   float sign0=n0==0?1.:-1.;
   float feed=n0==0?1.:.61+.29*cos(age*37.+seed);
   vec2 throat=warped-sign0*split*axis;
   float r2=dot(throat,throat)/max(.096,width*width);
   core+=feed*exp(-2.52*r2);
   fringe+=feed*exp(-1.03*r2);
  }
  float section=1.+.13*shock;
  float plasma=lip*fuel*taper*section*mix(1.,knot,root);
  // Most energy stays within a few metres of the bell. Farther down,
  // larger, cooler pockets retain detail and the underlying sky.
  float hot=core*plasma*(12.5*exp(-h*.171)+1.02*exp(-h*.076));
  float red=fringe*plasma*max(.034,.71+1.73*nf+1.67*pocket)
           *(2.49*exp(-h*.138)+.63*exp(-h*.051));
  float cold=smoothstep(2.,18.,h+.97*nf);
  vec3 c=mix(vec3(1.,.672,.313),vec3(1.,.224,.041),cold)*hot
         +mix(vec3(1.,.25,.037),vec3(.916,.121,.018),cold)*red;
  // Integrate with a mild opacity so an end-on exhaust does not clip to a white disk.
  if(downlink>0){
   float strand=fb(vec3(2.99*warped+curl.xy,.318*h-42.*s+seed));
   float puff=fb(vec3(1.143*warped,.174*h-13.47*s)+curl*.82);
   c*=clamp(.977+root*(1.3*strand+.77*puff),.29,1.735);
  }
  L+=ds*vis*c;
  vis*=exp(-ds*(.024*hot+.044*red));
  if(vis<.012)break;
 }
 return downlink>0 ? L*.248 : L;
}
// R6: two short correction pulses. Thruster origins come from the animated rescue armature.
uniform mat3 tugBasis;
uniform vec3 tugOrigin;
vec3 trimMotor(vec3 ro,vec3 ray,float z,float side,float f){
 vec3 mt=normalize(tugBasis[1]);
 vec3 root=tugOrigin+tugBasis*vec3(5.769*side,5.659,0.);
 vec3 p=ro-root;
 float l=dot(mt,ray),j=dot(mt,p),b=dot(ray,p)-l*j;
 float t=-b/max(.0001,1.-l*l);
 vec3 radial=p+t*ray;
 float d=dot(mt,radial);
 float r=length(radial-d*mt);
 if(r>3.3 || t < -8. || t>z+5. || d< -7.||d>24.)return vec3(0.);
 vec3 power=vec3(0.);
 float begin=max(t-7.,.25);
 float end=min(t+7.,z+.08);
 float ds=(end-begin)/32.;
 if(ds<.001)return power;
 float gate=smoothstep(2.,6.,f)*(1.-smoothstep(16.,21.,f))*(.926+.113*cos(f*1.982));
 vec3 u=normalize(tugBasis[2]);
 for(int i=0;i<32;i++){
  vec3 pos=p+ray*(begin+(float(i)+.5)*ds);
  float h=dot(mt,pos);
  if(h<0.||h>19.)continue;
  float w=.452+.124*h;
  vec3 c=pos-mt*h;
  vec3 swirl=cloudNoise((pos-mt*(f*2.49))*1.17);
  c+=swirl*w*.76*smoothstep(.48,7.,h);
  float R2=dot(c,c)+sq(.614)-1.228*abs(dot(u,c));
  float energy=gate*exp(-1.57*R2/sq(w)-h*.312)*(1.+.306*cos(h*4.7/(1.+.071*h)));
  energy*=1.-smoothstep(13.,19.,h);
  power+=ds*energy*mix(vec3(.624,.792,1.),vec3(.25,.42,.673),smoothstep(.54,4.4,h));
 }
 return power*(side>0.?2.87:1.33);
}
vec3 workLights(vec3 col,vec3 rd,float z){
 float f=73.+s*24.*42./59.;
 if(f<2.||f>21.||s>0.)return col;
 return col+trimMotor(eye,rd,z,1.,f)+trimMotor(eye,rd,z,-1.,f);
}


// Thrust corrections on the service vehicles, from the shutter-open and -close
// poses of the animated rear manifolds. Each root has two small offset ports.
uniform int shortCount;
uniform sampler2D flightMap;
uniform vec4 shortOpen[4],shortShut[4],shortDir[4],shortSeam[4];
vec3 assistance14(vec3 col,vec3 rd,float z) {
 for(int j=0;j<shortCount;++j){
  vec3 o=shortOpen[j].xyz-eye;
  vec3 turn=shortShut[j].xyz-shortOpen[j].xyz;
  float size=shortShut[j].w;
  vec3 axis=shortDir[j].xyz;
  vec3 twin=shortSeam[j].xyz;
  vec3 mid=o+.5*turn+axis*(5.6*size);
  float depth=dot(mid,rd);
  float width=8.9*size+.52*length(turn);
  if(depth<1.||depth>z+width||length(mid-depth*rd)>width)continue;
  float sin2=max(.005,1.-sq(dot(rd,axis)));
  float w=shortOpen[j].w;
  vec3 acc=vec3(0.);
  const int cnt=17;
  for(int i=0;i<cnt;i++){
   vec3 p=o+turn*((float(i)+.5)/float(cnt));
   float u=dot(p,rd);
   float nearAxis=(u-dot(p,axis)*dot(rd,axis))/sin2;
   float lo=max(1.,max(u-4.*size,nearAxis-size*5.5));
   float hi=min(z+.13,min(u+14.*size,nearAxis+size*5.5));
   if(hi<=lo)continue;
   float stepSize=(hi-lo)/(20.*size);
   vec3 base=(lo*rd-p)/size;
   for(int h=0;h<20;h++){
    vec3 v=base+rd*(stepSize*(float(h)+.5));
    float x=dot(v,axis);
    if(x<=0.||x>13.2)continue;
    vec3 t=v-x*axis;
    float rad=.298+.124*x;
    float r2=dot(t,t)+sq(.416)-.832*abs(dot(twin,t));
    if(r2>4.*rad*rad)continue;
    float core=exp(-1.29*r2/(rad*rad)-.411*x);
    core*=(1.-smoothstep(9.4,13.2,x))*(.845+.155*sin(4.4*x+.18*seconds));
    acc+=stepSize*core*mix(vec3(.85,.922,1.),vec3(.312,.466,.628),smoothstep(.31,5.6,x));
   }
  }
  col+=acc*(1.568*w/float(cnt));
 }
 return col;
}

vec3 fault(vec3 col,vec3 rd,float z){
 if(s<3.87 || s>8.74)return col;
 vec3 light=vec3(0.);
 float a=arcWindow(3.88,4.27,s)+.89*arcWindow(4.71,4.98,s);
 float b=arcWindow(5.28,5.76,s)+.71*arcWindow(6.31,6.55,s);
 float c=.91*arcWindow(7.16,7.47,s)+.82*arcWindow(8.35,8.72,s);
 if(a>0.)light+=arcShoe(rd,z,vec3(16.11,-11.53,8.12),a,.72);
 if(b>0.)light+=arcShoe(rd,z,vec3(16.11,11.53,-4.67),b,1.36);
 if(c>0.)light+=arcShoe(rd,z,vec3(-16.11,11.53,-4.67),c,3.74);
 if((s>5.55&&s<6.58)||(s>7.12&&s<7.74))light+=arcNozzle(rd,z,jet,0);
 if(s>5.59&&s<6.08)light+=arcNozzle(rd,z,jet*vec2(1.,-1.),1);
 if((s>5.87&&s<6.35)||(s>7.23&&s<7.6))light+=arcNozzle(rd,z,jet*vec2(-1.,1.),2);
 return col+light;
}

// The distant ocean is a scaled sphere. Evaluate its tangent anew on each ray.
vec3 coreEarth(){
 // Baked world transform, independent of the retime on the carriage.
 return planetCentre16;
}
float planetMask(vec3 rd,float z){
 if(z>200000.)return 1.;
 if(z<4000.)return 0.;
 vec3 p=eye+rd*z;
 // Motion samples along the far terrestrial tangent can return a slightly different Z.
 // Use a broad separation away from the coastal construction zone.
 float a=length(p-coreEarth())-106180.;
 float bw=1.-smoothstep(19.47,22.8,s);
 float nearPad=(1.-smoothstep(20500.,24000.,length(p.xy)))*smoothstep(-65800.,-63200.,p.z);
 float margin=mix(264.,4.6+33.*bw,nearPad);
 return 1.-smoothstep(margin,margin+mix(85.,7.+16.*bw,nearPad),a);
}
uniform int haveMass15;
const vec4 vents[9]=vec4[9](
 vec4(410,359,3250,50),vec4(167,596,3270,40),vec4(-735,121,3260,55),vec4(-87,-615,3250,37),
 vec4(-471,-169,3065,34),vec4(-153,398,3061,32),vec4(21,61,2965,28),vec4(197,87,3545,58),vec4(-669.918,382.277,3360.8,19.2));
const vec3 eject[9]=vec3[9](vec3(.64,.3,-.93),vec3(.18,.75,-.4),vec3(-.72,.08,-.92),vec3(.24,-.9,-.76),
 vec3(-.78,-.34,-.62),vec3(.33,.41,-.91),vec3(.48,-.13,-.91),vec3(.91,.22,.53),vec3(-.267,-.812,.858));
vec3 ruptureCloud(vec3 back,vec3 rd,float z,int i){
 vec4 v=vents[i];float id=float(i);
 vec3 pole=normalize(eject[i]);float r=v.w;
 vec3 a=(v.xyz-eye)/r;
 vec3 at=a+pole*3.42;
 float mid=dot(at,rd);
 float h2=dot(rd*mid-at,rd*mid-at);
 if(h2>50.||mid< -7.1||mid-7.12>z/r)return back;
 float R=sqrt(max(0.,50.-h2));
 float lo=max(.2,mid-R);
 float hi=min(z/r+.049,mid+R);
 float dt=.088/quality;
 float T=1.;
 vec3 L=vec3(0.);
 float off=rand(gl_FragCoord.xy+id*3.11);
 float flash=exp(-sq((s-10.68)*7.71))*float(i==0||i==5)+.43*exp(-sq((s-9.11-.573*id)*5.34));
 float rate=.94+.14*cos(13.*s+id*12.)+.152*sin(7.2*s+id*5.);
 vec3 seed=vec3(id*7.775,id*3.912,37.36);
 for(float h=lo+dt*off;h<hi;h+=dt){
  vec3 p=rd*h-a;
  float y=dot(p,pole);
  if(y< -1.32||y>9.8)continue;
  float l=max(y,0.);
  float radius=1.245+.488*l;
  vec3 tangent=p-pole*y;
  if(dot(tangent,tangent)>3.49*radius*radius)continue;
  vec3 adv=p-pole*((s-9.5)*1.46)+seed;
  vec3 turb=cloudNoise(adv*.982+seed*.2)+.58*cloudNoise(spin*adv*1.928)+.21*cloudNoise(adv*4.48);
  vec3 q=tangent+turb*(.53+.39*radius)+.133*sin(adv.yzx*1.74+id);
  float f=fb(adv*2.68+1.39*turb);
  float slow=fb(spin*adv*.83+seed);
  float edge=length(q)/radius-.64*f-.27*slow;
  float density=(1.-smoothstep(.046,1.31,edge))*smoothstep(-1.32,.08,y)*(1.-smoothstep(4.19,9.8,l));
  if(density<.002)continue;
  float caustic=fb(p*5.2+turb*1.71-pole*s*14.9+seed);
  float soot=max(.0,.93+4.91*f+3.65*slow+1.5*caustic);
  float den=density*soot*1.54*(haveMass15==1?1.-.958*smoothstep(.93,4.32,l):1.)/(.81+.203*l);
  float heat=exp(-l*.84)*max(.0,1.19+3.53*slow+2.54*caustic+1.9*f-edge*.773)*rate;
  float skin=clamp(.4*dot(q/radius,vec3(-.84,.28,.39))+.62*edge+.54*f+.91*slow,.0,1.);
  vec3 haze=mix(vec3(.004,.006,.011),vec3(.193,.234,.286),skin);
  float fire=heat*(.92+1.9*flash+.34*smoothstep(12.,18.3,s));
  vec3 amber=vec3(1.,.207,.028)*(.143+.84*heat)*exp(-l*.37);
  vec3 pocket=mix(vec3(1.,.16,.019),vec3(1.,.684,.29),smoothstep(.92,3.68,fire));
  vec3 color=haze*(.394+1.12*smoothstep(.5,4.,l))+amber*(.47+flash*.86)+pocket*(.84*fire+4.7*max(0.,fire-.717));
  float alpha=1.-exp(-dt*den);
  L+=T*alpha*color;
  T*=1.-alpha;
  if(T<.014)break;
 }
 return L+T*back;
}
// A slower, partly transparent sheet of dust crossing the outside of the wheel.
vec3 mantle(vec3 col,vec3 rd,float depth){
 vec3 center=vec3(-123.,88.,3050.);
 vec3 d=eye-center;
 float k=dot(-d,rd);
 if(k<0.||depth<k-1390.)return col;
 float jitter=rand(gl_FragCoord.xy);
 float start=max(20.,k-1240.);
 float end=min(k+1240.,depth);
 float dt=23.8/quality;
 float T=1.;vec3 L=vec3(0.);
 for(float i=start+jitter*dt;i<end;i+=dt){
  vec3 p=d+i*rd;
  float m=length(p*vec3(.93,.93,1.41));
  if(m>1140.)continue;
  vec3 q=(p-vec3(17.,12.,-21.)*(s-9.))*.0056;
  float noise=fb(q+.91*cloudNoise(q*.83));
  float stream=fb(spin*q*2.461+1.9*cloudNoise(q*2.3));
  float thick=smoothstep(-.162,.333,noise+.33*stream)*(.31+.88*smoothstep(333.,767.,m))*(1.-smoothstep(745.,1140.,m));
  thick*=.34+.78*smoothstep(-150.,384.,p.x+.24*p.y);
  float illumination=exp(-.000007*dot(p-vec3(413.,186.,68.),p-vec3(413.,186.,68.)));
  vec3 c=vec3(.062,.093,.146)*(.31+noise+.26*stream)+vec3(.166,.044,.008)*illumination*(.57+1.26*exp(-sq((s-10.68)*5.)));
  float alpha=1.-exp(-dt*.00261*thick*(1.-.205*smoothstep(13.,20.,s)));
  L+=T*alpha*c;T*=1.-alpha;
 }
 return L+T*col;
}
float starfield(vec3 rd){
 vec3 g=rd*133.;
 vec3 c=floor(g);
 float h=fract(sin(dot(c,vec3(13.37,73.43,17.15)))*19322.038);
 if(h<.938)return 0.;
 float r=length(fract(g)-.5);
 return exp(-sq(r*9.3))*pow((h-.938)/.062,2.3);
}
 // Coastal night chart on the upper hemisphere. Fixed to the sphere, including
 // terrain lighting and population, to keep the terminal pullback free of swim.
float c9capsule(vec2 p,vec2 a,vec2 b,float ra,float rb){
 vec2 w=b-a;
 float t9=clamp(dot(p-a,w)/dot(w,w),0.,1.);
 return mix(ra,rb,t9)-length(p-a-t9*w);
}
float c9join(float a,float b,float k){
 float h=clamp(.5+.5*(b-a)/k,0.,1.);
 return mix(a,b,h)+k*h*(1.-h);
}
float c9map(vec2 p){
 // Inverted signed distance. Broad connected plates, then straits, remnants
 // of folded offshore ridges and a long, tapering arm of the mainland.
 float west=c9capsule(p,vec2(-386.,-138.),vec2(-209.,12.),102.,71.);
 west=c9join(west,c9capsule(p,vec2(-201.,71.),vec2(-118.,58.),85.,48.),24.);
 west=c9join(west,c9capsule(p,vec2(-192.,7.),vec2(-159.,-23.),48.,21.),18.);
 west=c9join(west,c9capsule(p,vec2(-261.,-94.),vec2(-191.,-107.),41.,9.),16.);
 west=c9join(west,c9capsule(p,vec2(-157.,-22.),vec2(-117.,-31.),21.,6.),7.);
 west=c9join(west,c9capsule(p,vec2(-109.,46.),vec2(-85.,6.),23.,12.),14.);
 west=c9join(west,c9capsule(p,vec2(-84.,7.),vec2(-73.,-21.),13.,9.),5.);
 west=c9join(west,c9capsule(p,vec2(-80.,-3.),vec2(-62.,-5.),8.,3.),5.);
 west=min(west,-c9capsule(p,vec2(-137.,-49.),vec2(-117.,-9.),10.,13.));
 west=min(west,-c9capsule(p,vec2(-276.,-86.),vec2(-219.,-46.),13.,7.));
 float south=c9capsule(p,vec2(-237.,-312.),vec2(-90.,-239.),121.,69.);
 south=c9join(south,c9capsule(p,vec2(-118.,-224.),vec2(-109.,-137.),24.,11.),19.);
 south=c9join(south,c9capsule(p,vec2(-98.,-208.),vec2(-38.,-158.),33.,13.),17.);
 south=c9join(south,c9capsule(p,vec2(-61.,-213.),vec2(138.,-146.),46.,69.),23.);
 south=c9join(south,c9capsule(p,vec2(91.,-121.),vec2(83.,-2.),46.,26.),15.);
 south=min(south,-c9capsule(p,vec2(-129.,-147.),vec2(-159.,-265.),13.,6.));
 float islands=c9capsule(p,vec2(-67.,37.),vec2(-36.,7.),5.,1.9);
 islands=max(islands,c9capsule(p,vec2(-45.,52.),vec2(14.,28.),11.,5.));
 islands=max(islands,c9capsule(p,vec2(-68.,-47.),vec2(-44.,-93.),7.,4.));
 islands=max(islands,c9capsule(p,vec2(-168.,-114.),vec2(-143.,-92.),7.,1.8));
 islands=max(islands,c9capsule(p,vec2(21.,-39.),vec2(22.,-11.),8.,3.3));
 return max(max(west,south),islands);
}
float c9ridge(vec3 p){
 // Folded uplift, with subordinate ridges breaking into finer gullies.
 float d=abs(n(p));
 p=spin*p*2.13;
 d+=abs(n(p))*.54;
 p=spin*p*2.17;
 d+=abs(n(p))*.292;
 return 1.-min(1.,d*1.36);
}
vec3 land9(vec3 ocean,vec3 normalEarth,float imagery,float mu){
 if(mu<=.0||normalEarth.z<.28)return ocean;
 vec2 p=normalEarth.xy*1000.;
 vec3 chart=vec3(p,normalEarth.z*331.);
 vec3 f0=cloudNoise(chart*.0331);
 vec3 f1=cloudNoise(spin*chart*.0879+.42*f0);
 vec3 f2=cloudNoise(chart*.2011+f1);
 vec3 f3=cloudNoise((spin*chart)*.5243+f2);
 vec3 f4=cloudNoise(chart*1.3711+.46*f3);
 vec2 w=p+15.7*f0.xy+9.1*f1.yz+5.4*f2.zx+2.34*f3.xy+.96*f4.yz;
 float coast=c9map(w)+1.61*f3.z+.84*f4.x+.45*fb(spin*chart*2.02);
 // The lowland basin drains into a deep drowned valley. Small branches
 // appear when its shoreline recedes into the estuary.
 float river=abs(p.x+149.8+.39*(p.y-4.)+3.8*sin(.185*p.y+.94)+5.2*f1.y+1.51*f2.z+.57*f4.z);
 float reach=1.-smoothstep(33.,37.,abs(p.y+1.3));
 float delta=river-mix(.21,2.71,smoothstep(-15.,36.,-p.y));
 coast=min(coast,delta+100.*(1.-reach));
 float water=smoothstep(-1.,.55,coast);
 float land=smoothstep(-.31,.29,coast);
 float shelf=exp(-abs(coast)*.192);
 float shallows=(1.-land)*shelf*(.43+.81*f2.x+.64*f3.y);
 float day=smoothstep(-.12,.4,-normalEarth.x-.42*normalEarth.y);
 float haze9=1.-smoothstep(.012,.104,mu);
 float extinction=smoothstep(.054,.307,imagery);
 float veil=smoothstep(.027,.162,imagery+.021*f3.y);
 vec3 seafloor=vec3(.004,.012,.027)*(.6+day*.72+.43*f1.z+.21*f2.x);
 seafloor+=vec3(.024,.105,.137)*shallows;
 // Near-IR contrast between dark ocean, pale bedrock and ridges grazing the terminator.
 vec3 grounds=seafloor;
 vec3 lights=vec3(0.);
 if(water>.0){
  vec3 uplift=spin*vec3(p.x-.61*p.y,p.y*.51,chart.z*.36);
  vec3 geo=uplift*.254+2.3*f1+.75*f2+.31*f3;
  float peaks=smoothstep(.03,.376,.73*f0.x+f1.z+.48*f2.x+.1)*(1.-shelf);
  float ridges=c9ridge(geo);
  float sunward=c9ridge(geo+vec3(.137,.058,-.096))-ridges;
  float section=(.83+f1.x*.36+f2.y*.31+f3.z*.24+f4.y*.19);
  vec3 inland=mix(vec3(.045,.052,.066),vec3(.092,.103,.111),day)*section;
  vec3 highlights=vec3(.091,.108,.13)*(.69+day*1.03);
  inland+=highlights*peaks*(.49*ridges+4.03*sunward);
  inland+=vec3(.012,.016,.015)*shelf*(.4+f3.y);
  grounds=mix(grounds,max(inland,vec3(.006,.011,.019)),land);
  // City lights share basins, river banks and accessible coasts, with
  // connected districts, dimmer roads, and just a few bright centres.
  float shore=exp(-abs(coast-2.)*.11);
  float valley=reach*exp(-river*.137);
  float corridor=.39*f0.y+.44*f1.x+.38*f2.z+.11*f3.x+.22*shore+.28*valley-.23*peaks;
  float inhabited=smoothstep(.142,.386,corridor);
  vec3 town=cloudNoise((chart+f2*.92)*1.0793);
  vec3 blocks=cloudNoise(spin*(chart+.67*f3)*2.53);
  vec3 street=cloudNoise((chart+.13*f4)*4.073);
  float vein=abs(town.y*.27+f2.z*.73+f3.z*.44+f4.x*.16);
  float road=exp(-vein*33.)*(.69+f4.y)*smoothstep(.034,.175,corridor);
  float conurbation=smoothstep(-.03,.32,town.x+.68*f3.y+.58*blocks.x+.32*street.x);
  float point=smoothstep(.124,.42,street.y+blocks.z*.62+.27*town.z);
  // Principal motorways link slivers of coastal lowland and two inland
  // river ports. Split and curve with the terrain at high altitude.
  vec2 r=p+6.12*f0.xy+3.28*f1.yz+1.7*f2.zx+.47*f3.xy;
  vec2 port=vec2(-151.3,24.);
  vec2 junction=vec2(-172.2,-20.8);
  vec2 bay=vec2(-143.,-12.2);
  vec2 cap=vec2(-78.1,-20.2);
  float line=c9capsule(r,port,vec2(-173.8,-2.9),.09,.17);
  line=max(line,c9capsule(r,port,bay,.19,.09));
  line=max(line,c9capsule(r,junction,vec2(-173.8,-2.9),.09,.12));
  line=max(line,c9capsule(r,junction,vec2(-197.2,-57.6),.11,.04));
  line=max(line,c9capsule(r,bay,junction,.08,.14));
  line=max(line,c9capsule(r,cap,vec2(-101.4,-.5),.13,.1));
  line=max(line,c9capsule(r,cap,vec2(-66.8,-9.7),.13,.07));
  line=max(line,c9capsule(r,vec2(-101.4,-.5),vec2(-99.5,28.7),.035,.125));
  line=max(line,c9capsule(r,vec2(-101.4,-.5),bay,.07,.14));
  float motorway=(.81*exp(-max(0.,-line)*6.)+.19*exp(-max(0.,-line)*1.14))*(.61+.63*blocks.x+.39*town.z);
  float proximity=min(min(length(r-port),length(r-cap)),min(length(r-junction),length(r-bay)));
  float city=exp(-max(0.,proximity+2.8*blocks.y+5.7*f3.y)*.325);
  float density=inhabited*(.038+conurbation*(.22+.68*point))+road*.295+motorway*.38+city*(.16+.73*conurbation);
  density*=land*(.51+1.53*point);
  lights=mix(vec3(1.,.472,.182),vec3(.941,.642,.329),smoothstep(-.2,.34,f3.z+town.z))*density;
 }
 float lit=smoothstep(.018,.107,mu);
 float air=(1.-extinction)*(.95-.40*veil);
 vec3 landImage=ocean*(.78+.22*veil)+grounds*air*(1.-haze9*.64);
 landImage+=lights*lit*air*.162;
 return mix(ocean,landImage,smoothstep(.01,.071,mu));
}

// Use a soft-limited estimator on indirectly lit metal. The Z test preserves
// boundaries. Persistent red lamps, direct speculars and flame cores remain distinct.
vec3 shade9(vec2 st,vec3 c,float z,float strength){
 vec3 acc=vec3(0.);float wt=0.;float count=0.;float votes=0.;
 float luma=dot(vec3(.261,.656,.083),c);
 for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++){
   if(x==0&&y==0)continue;
   vec2 q=vec2(x,y);
   vec2 uv9=st+q/wh;
   float dep=textureLod(depthMap,uv9,0.).r;
   float v=exp(-abs(dep-z)/(.0033*z+.122)-dot(q,q)*.189);
   vec3 a=max(vec3(0.),textureLod(raw,uv9,0.).rgb);
   float lum=dot(vec3(.261,.656,.083),a);
   float grey=1./(1.+lum*1.6);
   acc+=a*v*grey;wt+=v*grey;
   votes+=v*smoothstep(.18,.63,lum/(.004+luma));
   count+=v;
 }
 if(count<1.2)return c;
 vec3 mean=acc/max(wt,.001);
 float ref=dot(vec3(.261,.656,.083),mean);
 float k=smoothstep(1.6,3.91,(luma+.013)/(ref+.013))*(1.-smoothstep(.10,.36,votes/count));
 float hard=smoothstep(.051,.38,ref);
 vec3 mixed=mix(c,mean,.76-.46*hard);
 vec3 limited=mix(mixed,min(mean*1.316+.013,c),k);
 float lamp=smoothstep(.42,1.43,c.r-3.4*c.g)*smoothstep(.044,.27,votes/count);
 return mix(c,limited,strength*(1.-.79*lamp));
}



// The ocean is a sphere, with layers integrated in front of and behind the physical steel.
// Ray distances are along normalized world rays. Heights are deliberately exaggerated for the shot.
const float R11=106180.;
vec2 shear11(vec2 p){
 vec2 d=p-vec2(1760.,2780.);
 float r=length(d);
 float a=2.1*exp(-r*.000166)+.29*exp(-r*.000052);
 return mat2(cos(a),sin(a),-sin(a),cos(a))*d;
}
float wind11(vec2 d){
 vec3 p=vec3(d*.000316,26.8);
 vec3 a=cloudNoise(p+1.3);
 vec3 b=cloudNoise(p*2.611+.81*a);
 return .59*a.x+.32*b.y+.191*n(spin*p*5.62+b*1.31);
}
float cloudmass11(vec2 local,float h,float control){
 vec3 p=vec3(local*.00148,h*.00186);
 vec3 w=cloudNoise(p*.733);
 vec3 f=cloudNoise(p*2.53+.36*w);
 vec3 q=spin*p*6.118+.75*f;
 float detail=.432*w.y+.282*f.x+.213*n(q)+.137*n(spin*q*2.27)+.104*n(q*5.67)+.062*n(q*11.7);
 return control+detail-.053-.34*sq((h-590.)*.00185);
}
float column11(vec2 p,float h){
 // The steel casts a gradually widening shadow into the marine haze.
 vec2 a=p-vec2(-127.,0.);
 float t=dot(a,vec2(.814,-.581));
 float b=dot(a,vec2(.581,.814))/(79.+.035*max(0.,t)+h*.015);
 return exp(-b*b-max(0.,t)*.000169)*smoothstep(0.,288.,t);
}
float light11(vec2 xy){
 vec2 uvp=xy-vec2(-127.,0.);
 vec3 fluct=cloudNoise(vec3(uvp*.0022,29.));
 float d=length(uvp+fluct.xy*343.);
 float spot=exp(-sq((uvp.x+367.)/551.)-sq((uvp.y-251.)/316.));
 return (.53*exp(-sq((d-430.)/401.))+.27*exp(-d*.00069))*(.72+.62*fluct.x+.39*fluct.z)+.51*spot;
}
vec3 marine11(vec3 c, vec3 point,float hit,float alt){
 vec2 p=point.xy-vec2(-127.,0.);
 float dist=length(p);
 float hot=light11(point.xy);
 float rad=length(p+cloudNoise(vec3(p*.0021,17.)).xy*196.);
 if(dist<6800.){
  // Dredged channels, breakwaters, industrial glow and soft wave scatter.
  float waterline=1.-smoothstep(50.,310.,abs(rad-725.));
  float bed=exp(-sq((rad-1011.)*.00092));
  float chop=fb(vec3(p.x*.008,p.y*.021,19.4));
  float depth=.42+chop+.47*n(vec3(p*.0056,37.));
  float shelf=(.98*bed+.45*waterline)*max(0.,depth);
  float flood=exp(-sq((rad-562.)*.0013));
  c=mix(c,c*vec3(.73,.81,.93)+vec3(.012,.061,.078)*shelf+vec3(.116,.049,.014)*flood,hit);
  if(hit<1.){
   float iron=dot(c,vec3(.22,.68,.1));
   float light=smoothstep(.121,.584,iron);
   c=mix(c,c*(.84+.19*depth)+vec3(.053,.042,.027)*hot+(vec3(1.,.35,.052)*.83+vec3(.152,.214,.26))*light,1.-hit);
  }
  c+=vec3(.241,.113,.021)*hot;
 }
 return c*(1.-.78*column11(point.xy,max(alt,0.)));
}

// Smooth subpixel coverage along the two illuminated edge strands. Each glint is fixed to the rail.
vec3 strands11(vec3 c,vec3 rd,float z,float hit,float mu) {
 vec2 d=vec2(-127.,0.)-eye.xy;
 float a=dot(rd.xy,d)/max(1e-5,dot(rd.xy,rd.xy));
 float h=eye.z+rd.z*a;
 if(a<0.||h>2100.||h< -62300.||z<a-340.)return c;
 vec2 side=normalize(vec2(-rd.y,rd.x));
 float x=dot(side,rd.xy*a-d);
 if(abs(x)>185.)return c;
 float fog=smoothstep(-61700.,-55600.,h);
 float alt=1.-smoothstep(1800.,4800.,abs(h));
 float radius=mix(47.,82.,alt);
 float energy=smoothstep(-.19,.195,fb(vec3(h*.000348,4.88,12.38))+.24*fb(vec3(h*.0031,5.44,2.01)));
 float rag=.87+.30*fb(vec3(h*.00846,12.83,6.33));
 float w=clamp(a*fov/wh.x*.64,4.,39.);
 float coverage=clamp(8.4/w,.32,.97);
 float sharp=exp(-sq((x-radius)/(w+6.)))+.65*exp(-sq((x+radius)/(w+5.)));
 float core=exp(-sq((x+6.)/(radius*.63)));
 float flash=smoothstep(.43,.93,energy);
 float axis=smoothstep(0.,9400.,-h);
 
 float g=(.23+.80*energy)*rag*(.39+.94*axis);
 vec3 spec=mix(vec3(.142,.206,.276),vec3(.306,.296,.245),.60*flash);
 vec3 glow=spec*g*coverage*sharp+vec3(.024,.035,.052)*core*(.73+energy);
 float k=smoothstep(16.65,18.99,s)*fog*(1.-smoothstep(90.,620.,h));
 float dark=step(.0,mu)*.41*smoothstep(.042,.24,dot(c,vec3(.22,.69,.09)));
 // Resolve highlights on the three physical main bundles. The emissive
 // width never exceeds a few pixels and is cut off by the near trusses.
 float reveal=smoothstep(21.41,23.83,s);
 vec3 base=c*(1.-dark*k*core)+glow*k*(1.-.57*reveal);
 if(reveal>.0){
  float gate=(1.-smoothstep(1640.,2150.,h))*smoothstep(-45800.,-28200.,h);
  for(int i=0;i<3;i++){
   float angle=-.523599+float(i)*2.094395;
   vec2 ray=vec2(cos(angle),sin(angle));
   vec2 realLine=d+158.*ray;
   float ap=dot(rd.xy,realLine)/dot(rd.xy,rd.xy);
   if(z<ap-37.)continue;
   float dx=dot(side,realLine);
   float ht=eye.z+ap*rd.z;
   float aw=clamp(ap*fov/wh.x,1.08,15.);
   float sunlight=.52+.58*smoothstep(-.42,.25,fb(vec3(ht*.00107,18.08,3.761+angle)));
   float left=abs(dx-9.6);
   float right=abs(dx+10.8);
   float glint=exp(-sq(left/(2.2+aw*.631)))+.529*exp(-sq(right/(1.36+aw*.636)));
   glint*=clamp(3.5/aw,.16,1.);
   float shield=exp(-sq(dx/18.4));
   base=base*(1.-.34*reveal*shield*gate)+reveal*gate*sunlight*
    (vec3(.145,.178,.199)*glint+vec3(.017,.024,.042)*shield);
  }
 }
 return base;
}
vec3 weather11(vec3 c,vec3 rd,float z,float hit,float mu){
 vec3 ctr=coreEarth();
 vec3 dif=ctr-eye;
 float axis=dot(rd,dif);
 float disc=axis*axis-dot(dif,dif)+R11*R11;
 float fade=smoothstep(16.08,17.96,s);
 c=strands11(c,rd,z,hit,mu);
 vec3 old=c;
 float foot=axis-sqrt(max(0.,disc));
 float limit=mix(z,foot,hit);
 float cull=disc+2.*R11*5800.;
 if(cull<=0.||axis<=0.)return c;
 vec3 land=eye+rd*foot;
 vec3 endpt=eye+rd*limit;
 float alt=length(endpt-ctr)-R11;
 float visible=smoothstep(.006,.065,mu);
 float close=1.-smoothstep(3000.,37000.,length(land.xy));
 // Broken night illumination, specular cabling and sharp scale falloff as it approaches the ocean.
 if(hit<.992&&limit<95000.&&length(endpt.xy+vec2(127.,0.))<245.&&endpt.z<1600.){
  float zonal=fb(vec3(.00083*endpt.z,1.47,7.21));
  float panel=fb(vec3(.0122*endpt.z,.0013*endpt.x,.0013*endpt.y));
  float deep=smoothstep(3100.,47000.,-endpt.z);
  float solar=smoothstep(-.24,.17,zonal+.22*panel);
  float factor=.56+.69*solar+.15*panel;
  c*=mix(1.,factor*(1.-.32*deep),smoothstep(0.,2700.,-endpt.z));
  c+=vec3(.063,.069,.069)*solar*max(0.,panel);
 }
 if(visible<.00001 || alt>=5700.)return mix(old,c,fade);
 float mask=1.-smoothstep(2100.,5600.,alt);
 vec2 st=shear11(land.xy);
 float clearing=exp(-sq((land.x+10800.)/7610.)-sq(land.y/4900.));
 float openFront=fb(vec3(st*.000116,17.64));
 float localWeather=.031+.418*openFront-.214*clearing-.092*smoothstep(3000.,11860.,abs(land.x));
 float dist=length(land.xy+vec2(127.,0.));
 vec2 uvGeo=globe15(normalize(land-ctr))+vec2(.1221,-.0316);
 float frameWeather=textureLod(earthAtlas15,uvGeo,3.67).g;
 localWeather+=(-.206+.378*frameWeather)*(1.-.89*clearing);
 float sky=wind11(st);
 float lighting=smoothstep(-.40,.44,dot(normalize(land-ctr),vec3(-.67,-.49,.023)));
 if(alt<1060.){
  vec2 shadow=shear11(land.xy+vec2(-1240.,881.));
  float cover=smoothstep(-.092,.212,wind11(shadow)+.053);
  c*=1.-(.377*cover+.019)*(1.-smoothstep(112.,1060.,alt));
  c=mix(c,marine11(c,endpt,hit,alt),1.-smoothstep(566.,1060.,alt));
 }
 // Clip 3D cumulus against the sea and the truss. A second inclined sample gives silver edges.
 float ceiling=1470.;
 float t0=axis-sqrt(max(0.,disc+ceiling*(2.*R11+ceiling)));
 float t1=min(limit,axis-sqrt(max(0.,disc+104.*(2.*R11+104.))));
 float dt=(t1-t0)/26.;
 vec3 rgb=vec3(0.);float T=1.;
 float j=rand(gl_FragCoord.xy)*.66+.17;
 
 if(dt>0.){
  for(int k=0;k<26;k++){
   float t0k=t0+dt*(float(k)+j);
   vec3 p=eye+rd*t0k;
   float h=length(p-ctr)-R11;
   vec2 xy=shear11(p.xy);
   float cond=.97*wind11(xy)+localWeather;
   float local=length(p.xy+vec2(127.,0.));
   // Stable eye in a crescent of lower clouds. The breakwater remains visible in patches.
   float wedge=p.x-.55*p.y+.00039*p.y*p.y;
   float swoop=exp(-sq((wedge+398.)/284.)-sq((p.y-571.)/1402.));
   cond+=.144*exp(-sq((local-1860.)/714.))-.129*exp(-sq(local/843.))+.253*swoop;
   float f=cloudmass11(xy,h,cond);
   if(f<-.075)continue;
   float density=smoothstep(-.075,.192,f);
   vec2 at=p.xy+vec2(-327.,233.);
   vec2 stp=shear11(at);
   float toward=cloudmass11(stp,h+189.,.97*wind11(stp)+localWeather);
   float att=exp(-max(.0,toward+.063)*6.7);
   float rim=smoothstep(.01,.338,f-toward)*(.21+.76*att);
   float glow=(.26+.84*lighting)*(.085+.86*att+.94*rim);
   float view=1.-exp(-density*dt*.00368*(.51+.769*frameWeather+.62*clearing));
   float bump=fb(vec3(p.xy*.021,h*.009))+n(vec3(p.xy*.062,h*.012))*.41;
   float tuft=.62*fb(vec3(p.xy*.007,45.))+.38*fb(vec3(p.xy*.037,31.7));
   vec3 clouds=vec3(.024,.045,.081)*(.43+.94*h/ceiling)+vec3(.147,.179,.218)*glow;
   clouds*=clamp(1.+.84*tuft+.54*bump,.42,1.7);
   clouds*=1.-.57*column11(p.xy,h);
   clouds+=vec3(.416,.141,.031)*light11(p.xy)*exp(-h*.00128);
   rgb+=T*view*clouds*.623;T*=1.-view;
   if(T<.017)break;
  }
 }
 c=c*T+rgb;
 // Marine air in the lower shaft, with warm scattered light from the container yards.
 float haze=(.56*exp(-max(0.,alt)*.00085)+.14*exp(-max(0.,alt)*.00024))*mask;
 vec3 mist=vec3(.035,.07,.128)+vec3(.051,.066,.082)*(.54+sky);
 mist+=vec3(.184,.083,.019)*light11(endpt.xy);
 c=mix(c,mist*.71,haze*mix(.20,.42,1.-hit));
 // The thin, wind-sheared shelf over the Cb tops is several kilometres in front of the low deck.
 vec3 sum=vec3(0.);T=1.;
 float hi=4880.;
 float stratus=axis-sqrt(max(0.,disc+hi*(2.*R11+hi)));
 float end=min(limit,axis-sqrt(max(0.,disc+2140.*(2.*R11+2140.))));
 dt=(end-stratus)/9.;
 if(dt>0.){
  for(int i=0;i<9;i++){
   vec3 pt=eye+rd*(stratus+dt*(float(i)+j));
   float h=length(pt-ctr)-R11;
   vec2 st=shear11(pt.xy*1.23+vec2(704,-357.));
   vec3 warp=cloudNoise(vec3(st*.00043,32.));
   vec3 strand=vec3(.00042*st.x,.00219*st.y,.00049*h)+.138*warp;
   float edge=fb(strand+2.1*warp)+.53*fb(strand*3.61+warp);
   float band=.68*wind11(st)+edge*.58-.185+localWeather*.52-.25*sq((h-3160.)*.0009);
   vec2 seg=pt.xy-vec2(220.,384.);
   float shelf=exp(-sq((seg.x-.46*seg.y)/891.)-sq((seg.y-151.)/2208.));
   float density=smoothstep(-.056,.282,band+shelf*.347);
   float part=1.-exp(-density*dt*.000389);
   sum+=T*part*(vec3(.102,.149,.219)+vec3(.195,.212,.23)*lighting*(.56+edge));
   T*=1.-part;
  }
  c=c*T+sum*.743;
 }
 // Thin slanting deck crossing a sector of the port. The near side of the cable occludes this layer.
 if(close>.1&&alt<2700.){
  float midDeck=axis-sqrt(max(0.,disc+1460.*(2.*R11+1460.)));
  vec3 p=eye+rd*midDeck;
  vec2 dx=p.xy-vec2(34.,287.);
  float f=fb(vec3(dx*.00211,17.2));
  float g=fb(vec3(dx*.00664,22.7));
  float detail=fb(vec3(dx*.0276,35.91));
  float height=1670.+581.*f+249.*g;
  float mask=smoothstep(-11.,430.,height-alt);
  float rib=(dx.x+.34*dx.y+272.+344.*f+173.*g)/612.;
  float lobe=exp(-rib*rib-sq((dx.y-426.)/1941.));
  float coverage=smoothstep(.041,.81,lobe*(.76+.68*f+.64*g+.35*detail));
  float cap=exp(-sq((dx.x+1271.)/716.)-sq((dx.y-423.)/1821.));
  float white=smoothstep(-.39,.29,f+.47*g+.44*detail);
  vec3 unlit=vec3(.034,.069,.114)+vec3(.117,.136,.147)*white;
  vec3 vapor=unlit+vec3(.161,.076,.029)*light11(p.xy);
  c=mix(c,vapor,mask*sat(.84*coverage+.51*cap*white));
 }
 return mix(old,c,fade*visible);
}


#include "medium15.glsl"
#include "coverage15.glsl"
vec3 space7(vec3 col,vec3 rawCol,vec3 rd,float z,float ground){
 float w=smoothstep(4.78,6.75,s);
 vec3 ray=eye+rd*z;
 vec3 a=coreEarth()-eye;
 float distance=length(a);
 float mu=dot(rd,a/distance)-sqrt(max(0.,1.-sq(106180./distance)));
 float rim=exp(-sq(mu*mix(110.6,165.,smoothstep(16.,18.,s))));
 float wide=exp(-abs(mu)*mix(22.61,28.2,smoothstep(16.,18.,s)));
 float late=smoothstep(14.5,19.7,s);

 vec3 target=vec3(-127.,0.,3290.)-eye;
 vec3 at=eye+rd*dot(target,rd);
 vec3 away=at-vec3(-127.,0.,3290.);
 float crown=exp(-sq(length(away-vec3(268.,445.,35.))*.00142))*smoothstep(7.48,9.34,s)*step(10.,dot(target,rd));
 float reflection=exp(-sq(length(away-vec3(-422.,-347.,-125.))*.00167))*smoothstep(7.1,9.1,s)*step(10.,dot(target,rd));
 float sheet=fb(at*.0031+vec3(-.079,.063,-.103)*s);
 float haze=smoothstep(-.23,.31,sheet);
 if(z>dot(target,rd)+440.)col+=vec3(.008,.017,.033)*crown*(.55+.86*haze);
 if(ground>.0){
  float y=dot(rawCol,vec3(.245,.663,.092));
  vec3 ocean=mix(vec3(y),rawCol,.41)*vec3(.357,.439,.564)/(1.+y*.78);
  vec3 dir=normalize(a);
  // Analytic spherical hit locks roads, shorelines and distant lights to the planet.
  float rayAxis=dot(rd,a);
  float t9=max(1.,rayAxis-sqrt(max(0.,rayAxis*rayAxis-dot(a,a)+106180.*106180.)));
  vec3 nrm=normalize(rd*t9-a);
  float cloud=smoothstep(.04,.35,y);
  float surfaceNoise=fb(nrm*219.+3.11*cloudNoise(nrm*84.));
  float dusk=smoothstep(-.28,.57,nrm.y*.61-nrm.x*.98+.46*rd.x);
  ocean*=mix(.92,.29,dusk)*(.97+.39*surfaceNoise*cloud);
  ocean+=vec3(.003,.006,.011)+vec3(.009,.014,.021)*smoothstep(-.42,-.04,-mu);
  if(s>15.&&mu>.004) ocean=mix(ocean,land9(ocean,nrm,y,mu),smoothstep(15.,17.,s));
  if(mu>0.)ocean=coast15(ocean,nrm,mu,y,1.);
  vec3 space=vec3(.00023,.00043,.00085)+.090*starfield(rd)*vec3(.79,.88,1.);
  float sun=exp(-sq((rd.x+.75)*5.77));
  float daylight=.61+.23*sin(7.46*rd.x+5.73*rd.y)+.51*sun;
  float scatter=.57+.59*daylight;
  vec3 world=mix(space,ocean,smoothstep(-.003,.005,mu));
  world+=(vec3(.13,.268,.438)*rim+vec3(.048,.106,.164)*wide)*scatter;
  world+=vec3(.32,.178,.068)*sun*(rim*.68+.51*wide);
  world+=vec3(.082,.18,.316)*exp(-sq((mu-.001)*309.))*daylight;
  float grazing11=smoothstep(16.5,18.6,s);
  float gold11=exp(-sq((rd.y+.61)*2.75))*grazing11;
  world+=vec3(.071,.158,.282)*exp(-sq(mu*576.))*grazing11;
  world+=vec3(.319,.137,.035)*gold11*(.52*rim+.89*exp(-sq((mu-.0032)*417.)));
  world+=vec3(.028,.051,.085)*crown*(.38+.91*haze);
  world+=vec3(.081,.027,.007)*reflection*(.071+.41*haze);
  
  // D4 remains a nadir shot during the main camera tilt. It never switches
  // to the dedicated limb grade. The gain recovery is handled in its receiver.
  col=mix(col,world,ground*(downlink>0?.495:w));
 }
 if(z<102000.&&ground<.999){
  float yard=smoothstep(2450.,2820.,ray.z)*(1.-smoothstep(4100.,4320.,ray.z))*(1.-smoothstep(1710.,1870.,length(ray.xy+vec2(127.,0.))));
  float tower=step(110.,z)*(1.-smoothstep(100.,268.,length(ray.xy-vec2(-127.,0.))));
  float floorPort=(1.-smoothstep(-62260.,-59600.,ray.z));
  float bright=smoothstep(.2,1.23,rawCol.r-rawCol.g);
  float cool=smoothstep(.38,1.3,rawCol.b);
  float intensity=dot(rawCol,vec3(.269,.62,.111));
  float details=smoothstep(.013,.45,intensity);
  float skyBounce=smoothstep(-.45,.8,-rd.y*.61+rd.x*.39);
  vec3 clean=col;
  // XV. The break in the outer hull has no frontal soft box. Light only reaches
  // this side from the narrow key, reflected sunlight, working lamps and local fires.
  if(yard>.001){
   vec3 p=ray+vec3(127.,0.,-3290.);
   float range15=length(p.xy);
   float grime=fb(p*.0376+.44*cloudNoise(p*.033))+fb(spin*p*.0136+11.)*.58;
   float torn=fb(.16*spin*p)+.61*fb(.095*p);
   float bay=n(floor(p*vec3(.042,.042,.066))*.57);
   float soot=0.,bounce=0.;
   for(int j=0;j<9;j++){
    vec3 dv=ray-vents[j].xyz;
    float dz=length(dv);
    float f=dz/vents[j].w;
    float shock=exp(-sq((s-10.68)*6.5))*float(j==0||j==5);
    float gate=(j==8?smoothstep(20.1,22.1,s):1.);
    float heat=gate*(.83+.116*sin(s*9.31+float(j)*4.)+3.72*shock);
    float wick=.61*grime+torn*.27;
    soot=max(soot,gate*smoothstep(.33,.92,1.14-.171*f+wick));
    bounce+=heat*(1.-smoothstep(1.96,6.4,f))*exp(-.86*f)*clamp(.56+.73*grime+.66*torn,.11,1.14);
   }
   float shiny=smoothstep(.62,2.,intensity);
   float bolts=smoothstep(1.11,3.,max(rawCol.r,rawCol.b));
   float mask=1.-max(bright,.868*bolts);
   float Y=max(.0,dot(rawCol,vec3(.26,.65,.09)));
   float shadow=smoothstep(.009,.16,Y);
   float sun=smoothstep(.11,.91,Y);
   vec3 metal=mix(rawCol,vec3(Y),.148);
   vec3 silver=mix(vec3(.78,.91,1.116),vec3(1.02,1.003,.978),smoothstep(.056,.52,Y));
   float cobalt=smoothstep(-830.,490.,.71*p.x-.569*p.y+.23*p.z);
   float face=clamp(.753+.387*grime+.179*torn+.169*bay,.315,1.065);
   float patina=clamp(1.-soot*(.707+.139*torn),.169,1.);
   vec3 light=metal*silver*(.76+.23*cobalt+.16*sun)*face*patina;
   light/=1.+max(.0,Y-.302)*.382;
   float falloff=1.-.344*(1.-smoothstep(138.,634.,z));
   light*=mix(falloff,1.,.34*sun);
   // Only pigment and material caught in the light change colour. Keep unlit trusses black.
   vec3 rust=vec3(.523,.281,.123)*smoothstep(.19,.416,.276*bay+grime);
   light+=rust*shadow*.226*Y/(.52+Y);
   light+=vec3(.795,.179,.034)*bounce*(.24+1.21*shadow);
   float leaking=smoothstep(20.1,22.1,s)*exp(-length(ray-vents[8].xyz)/34.);
   light+=vec3(.731,.125,.015)*leaking*(.119+1.44*shadow);
   // Subordinate the rim on the camera side and leave the receding structures visible
   // where the key light strikes the broken outline.
   light*=.76+.24*smoothstep(-56.,440.,p.x-.39*p.y)+.19*sun;
   vec3 signal=rawCol*mix(.392,.708,bright);
   signal+=min(rawCol,vec3(.94,.23,.06))*bounce*.41;
   clean=mix(col,mix(signal,light,mask),yard);
  }
  float piece=smoothstep(11.65,12.41,s)*(1.-smoothstep(18.96,19.87,s))*(1.-smoothstep(155.,705.,z))*smoothstep(168.,233.,length(ray.xy+vec2(127.,0.)));
  clean*=1.+.12*tower+.27*floorPort+.115*details+.13*piece;
  clean+=min(rawCol,vec3(2.14,1.91,1.24))*(.132*cool+.21*bright)*(1.-yard);
  clean=mix(clean,vec3(.004,.011,.022),floorPort*.17);

  // Late ground detail: flooded-yards, edge beacons and tungsten task lamps.
  if(ray.z< -60200.&&length(ray.xy)>2900.){
   float hot=smoothstep(.23,1.22,rawCol.r);
   float steel=smoothstep(.026,.5,intensity);
   clean=mix(clean,vec3(.046,.066,.096)+vec3(.26,.18,.116)*steel+max(rawCol,vec3(0.))*(.089+.47*hot),.77);
   clean*=.916+.272*fb(ray*.0013);
   clean+=vec3(.006,.012,.026);
  }
  // Silhouette of the far side of the riser against Earth.
  clean+=vec3(.047,.112,.18)*wide*late*.096;
  col=mix(col,clean,w*(1.-ground));
 }
 if(s>16.0)col=weather11(col,rd,z,ground,mu);
 if(s>6.4){
  vec3 noPlume=col;
  col=seal15(col,rd,z);
  col=mix(noPlume,col,smoothstep(6.4,7.09,s));
 }
 return col;
}


// Suspended metal oxides and propellant products. Intersect world-space spheres,
// fade their edges before extinction and let the foreground steel cut the ray.
vec3 aerogel10(vec3 c,vec3 rd,float far,vec3 ctr,vec3 drift,float R,vec3 albedo,float scattering,float seed) {
 vec3 delta=ctr-eye;
 float along=dot(delta,rd);
 vec3 normal=along*rd-delta;
 float radius2=dot(normal,normal)/(R*R);
 if(radius2>=1.||along+R<0.||along-R>far||scattering<.0001)return c;
 float span=R*sqrt(max(0.,1.-radius2));
 float a=max(2.,along-span);float b=min(along+span,far);
 if(b<=a)return c;
 float dt=(b-a)/20.;
 float trans=1.;vec3 color=vec3(0.);
 float off=rand(gl_FragCoord.xy+seed);
 for(int i=0;i<20;i++){
  vec3 local=(rd*(a+dt*(float(i)+off))-delta)/R;
  vec3 eddy=(local+drift/R)*3.66+seed;
  vec3 q=cloudNoise(eddy*.85);
  float f=fb(eddy+q*1.82);
  float fine=.45*n(spin*eddy*6.21+q*5.);
  float amount=max(.0,.57+1.62*f+fine)*max(0.,.95-dot(local,local));
  float alpha=1.-exp(-dt/R*scattering*amount);
  float l=clamp(.61-.41*local.z+q.x*.62+f*.86,.09,1.5);
  color+=trans*alpha*(l*albedo);
  trans*=1.-alpha;
 }
 return trans*c+color;
}
vec3 driftingAsh(vec3 col,vec3 rd,float z){
 // The "camera" cuts a thin layer of debris immediately after the crossing.
 float streak=smoothstep(2.28,2.55,s)*(1.-smoothstep(2.88,3.62,s));
 if(streak>.0001){
  vec3 ctr=vec3(lane13+vec2(-49.,-11.),52.);
  col=aerogel10(col,rd,z,ctr,vec3(-6.,14.,61.)*(s-2.43),106.,
    mix(vec3(.065,.081,.102),vec3(.43,.133,.041),exp(-sq((s-2.54)*8.74))),streak*.342,16.77);
 }
 float p=smoothstep(7.71,9.12,s)*(1.-smoothstep(18.81,21.8,s));
 if(p>.0001){
  vec3 move=vec3(-9.,11.,47.)*(s-10.);
  float glint=exp(-sq((s-10.74)*3.23));
  col=aerogel10(col,rd,z,vec3(-416.,-252.,2610.),move,412.,vec3(.078,.11,.139)+vec3(.145,.050,.011)*glint,.64*p,26.);
  col=aerogel10(col,rd,z,vec3(343.,285.,2314.),vec3(-26.,4.,-9.)*(s-11.),368.,vec3(.106,.115,.127)+vec3(.22,.057,.011)*glint,.42*p,3.43);
  // A dark, nearer dust ribbon which the carriage disappears behind for a few beats.
  col=aerogel10(col,rd,z,vec3(44.,-158.,1801.),vec3(8.,11.,24.)*(s-13.),242.,vec3(.033,.057,.082),.395*p,11.);
 }
 if(s>19.5){
  float gate=smoothstep(19.5,21.8,s);
  col=aerogel10(col,rd,z,vec3(-723.,357.,3450.),vec3(21.,25.,-22.)*(s-21.),186.,vec3(.059,.067,.088),.759*gate,71.4);
  col=aerogel10(col,rd,z,vec3(-270.,349.,3600.),vec3(-8.,19.,-39.)*(s-20.),418.,vec3(.086,.097,.111),.457*gate,8.27);
 }
 return col;
}

#include "deluge15.glsl"
// Daylight transmission, air light and shaft visibility along a lens ray.
// Resolve the stochastic sky hit over the projected aperture. Only the gain
// is filtered. The actual steel, lamps, engine jets and smoke stay intact.
vec3 shaftTerms15(float d){
 float h=(1.-exp(-min(d,510.)*.00149))*.799;
 return vec3(h,(1.-.398*smoothstep(350.,820.,d))*(1.-h),.3+.7*smoothstep(68.,280.,d));
}
vec3 shaftEdge15(vec2 st,float rayScale,float dist){
 vec3 centre=shaftTerms15(dist);
 if(downlink>0)return centre;
 vec2 stepSize=max(.35,wh.x/3840.)/wh;
 float farZ=0.,nearZ=1.e10;
 for(int i=0;i<10;i++){
  float f=float(i)+.5;
  vec2 dir=vec2(cos(f*2.3999632),sin(f*2.3999632));
  float zt=textureLod(depthMap,st+dir*stepSize*sqrt(f)*1.592,0.).r*rayScale;
  farZ=max(zt,farZ);nearZ=min(zt,nearZ);
 }
 nearZ=min(nearZ,dist);farZ=max(farZ,dist);
 if(nearZ>830.||farZ-nearZ<42.)return centre;
 float strength=smoothstep(42.,195.,farZ-nearZ);
 float total=1.,energy=.17+min(1.8,dot(textureLod(raw,st,0.).rgb,vec3(.22,.69,.09)));
 vec3 taps=centre;float gain=taps.y*energy;
 for(int i=0;i<46;i++){
  float f=float(i)+.5;
  vec2 dir=vec2(cos(f*2.3999632),sin(f*2.3999632));
  vec2 point=st+dir*stepSize*sqrt(f)*.923;
  float d=textureLod(depthMap,point,0.).r*rayScale;
  float w=exp(-.052*f);
  float e=.17+min(1.8,dot(textureLod(raw,point,0.).rgb,vec3(.22,.69,.09)));
  vec3 q=shaftTerms15(d);
  taps+=q*w;gain+=q.y*w*e;total+=w;energy+=e*w;
 }
 taps/=total;taps.y=mix(taps.y,gain/energy,.906);
 return mix(centre,taps,strength);
}
void main(){
 s=seconds;t=s/5.;
 vec2 st=uv;
 vec2 sensor=(uv-.5)*vec2(1.,-wh.y/wh.x);
 vec3 rd=normalize(basis*vec3(sensor*fov,-1.));
 float plane=texture(depthMap,st).r;
 // Cycles Z stores forward distance in this pass. Convert to arc length on each perspective ray.
 float z=plane*length(vec3(sensor*fov,-1.));
 vec3 col=texture(raw,st).rgb;
 if(quality<=1.7){
  if(z<4300.)col=stabilize(st,col,plane);
  float fired=smoothstep(5.17,5.49,s)*(1.-smoothstep(6.36,6.69,s))+smoothstep(6.88,7.12,s)*(1.-smoothstep(7.57,7.91,s));
  if(ascent==0&&z<190.)col=shade9(st,col,plane,.49+.505*fired);
  else if(ascent==0&&z<3200.)col=shade9(st,col,plane,.363);
  else if(ascent==1&&z<370.)col=shade9(st,col,plane,.49);
 }
 if(ascent==0&&z<170.&&pulse9()>.0001)col=plate9(raw,depthMap,st,plane,col,.886*pulse9());
 if(neighbours>0&&(z<900.||(ascent==0&&s>6.4&&z<23000.)))col=integrateFrames(col,eye+rd*z);
 if(ascent==0){
  // Samples near an eclipse of the bright limb must weight coverage rather than
  // switch between two grades at a single Z hit. Track projected vertical speed.
  vec2 vertical=vec2(basis[0].z,-basis[1].z)+sensor*fov*basis[2].z;
  vec2 tangent=normalize(vertical+.00001);
  vec2 perp=vec2(-tangent.y,tangent.x);
  float ground=step(4800.,z);
  float k=smoothstep(90.,760.,z)*(1.-ground);
  if(neighbours>0){
   float velocity=(522.+454.*min(1.,s*24./119.))*24./119.-13.48*max(0.,s-119./24.);
   velocity+=43.*pow(max(0.,1.-.095*s),.45);velocity*=1.-smoothstep(7.,10.,s);
   float coverage=ground*.46;
   float amount=k*.46;
   float w=.46;float nearby=min(plane,1000.);
   for(int i=-5;i<=5;i++){
     if(i==0)continue;
     float bi=float(i);
     vec2 offset=tangent*bi*1.341+perp*1.136*sin(2.6*bi);
     float zn=texture(depthMap,uv+offset/wh).r;
     float w0=exp(-.115*bi*bi);
     coverage+=w0*step(4800.,zn);
     amount+=smoothstep(90.,760.,zn)*(1.-step(4800.,zn))*w0;
     w+=w0;
     nearby=min(nearby,zn);
   }
   vec3 local=abs(eye+rd*z-vec3(ascent==1?vec2(0.):lane13,originZ));
   bool vehicle=(local.x<24.5&&local.y<19.2&&local.z<7.91);
   float trail=velocity/24.*shutter*length(vertical)*wh.x/max(fov*nearby,1.);
   if(trail>1.6&&!vehicle){
    float m=smoothstep(1.6,18.,trail);
    float span=min(trail*.213,5.6);
    vec3 sum=col*1.54;
    float wt=1.54;
    for(int j=-6;j<=6;j++){
     if(j==0) continue;
     float u=float(j)/6.;
     vec2 off=(tangent*span*u+perp*(.47+m*.44)*sin(float(j)*2.41))/wh;
     vec3 tap=textureLod(raw,uv+off,0.).rgb;
     float fall=dot(abs(tap-col)/(col+tap+.108),vec3(.275,.61,.115));
     float b=exp(-1.79*u*u)*(1.-.83*smoothstep(.275,.753,fall));
     sum+=b*tap;wt+=b;
    }
    col=mix(col,sum/wt,m*.95);
    ground=mix(ground,coverage/w,m);
    k=mix(k,amount/w,m);
   }
  }
  if(s>6.06)ground=mix(ground,planetMask(rd,z),smoothstep(6.06,6.37,s));
  // Remove the original world colour leaking through sub-pixel struts
  // before replacing the horizon. Protect neutral and amber highlights.
  if(s>16.30&&ground<.999){
   vec3 railpoint=eye+rd*z;
   float within=(1.-smoothstep(165.,235.,length(railpoint.xy+vec2(127.,0.))))*(1.-smoothstep(1860.,2470.,railpoint.z))*smoothstep(-54000.,-36000.,railpoint.z);
   float progress=smoothstep(16.54,16.87,s);
   vec3 horizonBg=vec3(.38989258,.668457,.98876953);
   float spill=clamp((col.b-.875*col.r)/(.98877-.38989*.875),0.,1.);
   vec3 coverage=col/max(horizonBg,vec3(.001));
   spill=min(spill,min(min(coverage.r,coverage.g),coverage.b));
   col-=horizonBg*within*progress*max(0.,spill)*.995;
  }
  vec3 c0=col;
  col=layerLight(col,eye+rd*z,rd,z,ground);
  if(s>4.78||downlink>0)col=space7(col,c0,rd,z,ground);
  if(s<6.4){
  vec3 tailBase=col;
  col=debrisTrace(col,rd,z,stream1,1.);
  col=debrisTrace(col,rd,z,stream2,2.);
  col=debrisTrace(col,rd,z,stream3,3.); col=mix(col,tailBase,smoothstep(5.59,6.39,s)); }
  if(s>-.99 && s<5.34){
   col=vent(col,rd,z,auxRupture,turn07*normalize(vec3(-.364,.299,1.)),.93,6.12,tiltOuter16);
   col=vent(col,rd,z,rupture,turn07*normalize(vec3(-.267,.313,1.)),1.107,1.56,tiltInner16);
  }
  col+=texture(sparkMap,st).r*vec3(.968,.359,.115);
  col=fault(col,rd,z);
  if(s<0.)col=workLights(col,rd,z);
  else {
   vec4 flight=textureLod(flightMap,st,0.);
   col=col*(1.-clamp(flight.a,0.,1.))+flight.rgb;
   if(shortCount>0)col=assistance14(col,rd,z);
  }
  col=holdLight(col,rd,z);
  float q=texture(frictionMap,st).r;
  col+=q*mix(vec3(1.,.20,.025),vec3(1.,.54,.16),smoothstep(2.,13.,q));
  col=driftingAsh(col,rd,z);
  vec4 foreground=textureLod(passMap,st,0.);
  col=col*(1.-clamp(foreground.a,0.,1.))+foreground.rgb;
  rgba=vec4(specks15(col,st),1.);return;
 }
 float fuel=(.19+.81*smoothstep(.052,.479,s))*(.99+.069*sin(s*29.)+.046*cos(s*71.));
 vec3 fire[4];float tz[4];float shimmer=0.;
 for(int i=0;i<4;i++){
  float x;
  fire[i]=flame(eye,rd,jet*vec2(i%2==0?-1.:1.,i>=2?1.:-1.),z,tz[i],x);
  if(downlink>0)fire[i]*=.185; shimmer=max(shimmer,x);
 }
 vec3 sp=texture(sparkMap,st).r*vec3(1.05,.38,.070);
 if(shimmer>0.001){
  vec2 dx=cloudNoise(vec3(uv*vec2(73.,28.),s*4.)).xy;
  col=mix(col,texture(raw,st+shimmer*dx*vec2(.004,.002)).rgb,.76*shimmer);
 }
 // In-scattered daylight in a deep humid shaft.
 vec3 sun=normalize(vec3(-.019,1.08,.958));
 float cosA=max(dot(rd,sun),0.);
 vec3 tr15=shaftEdge15(st,length(vec3(sensor*fov,-1.)),z);
 col*=vec3(1.355,1.335,1.29)*tr15.y;
 vec3 glow=(.064+.157*pow(cosA,7.)+.46*pow(cosA,35.))*vec3(.76,.858,.934);
 col+=glow*tr15.x;
 col+=.041*pow(cosA,16.)*vec3(.52,.78,1.);
 float ca=max(dot(rd,normalize(vec3(-.011,.64,.747))),0.);
 col+=.142*pow(ca,98.)*vec3(.958,.924,.92);
 col+=.019*pow(ca,16.)*vec3(.779,.83,1.);
 // In-scattering between steel girders from the sky visible in the depth pass.
 vec3 sol=normalize(vec3(-.023,.651,.751))*basis;
 vec2 sunUV=vec2(.5)+sol.xy*vec2(1.,-wh.x/wh.y)/(-sol.z*fov);
 float shaft=0.;
 float off=rand(gl_FragCoord.yx);
 for(int i=0;i<42;i++){
  float tau=(float(i)+off)/42.;
  vec2 a=mix(st,sunUV,.62*tau);
  shaft+=smoothstep(300.,1500.,textureLod(depthMap,clamp(a,.001,.999),0.).r)*(1.-.52*tau);
 }
 shaft/=31.1;
 float ray=pow(ca,6.)*shaft;
 col+=vec3(.148,.174,.19)*ray*tr15.z;
 col+=vec3(.116,.12,.114)*pow(ca,24.)*shaft;
 vec3 scatterCol=vec3(0.);float trans=1.;
 float jitter=rand(gl_FragCoord.xy);float pos=rd.z<-.31&&eye.z>23.?max(8.,(eye.z-23.)/-rd.z)+jitter*.345:8.+jitter*.345;
 float far=min(rd.z<-.02?max(241.,eye.z+240.):241.,z);
 for(int j=0;j<640;j++){
  if(pos>far||trans<.00002)break;
  vec3 p=eye+rd*pos;
  if(p.z>22.&&rd.z>0.)break;
  float d=rawMass(p);
  float stepLen=1.064/quality;
  if(d>.00002){
   stepLen=(.283-.091*smoothstep(.008,.25,d))/quality;
   float den=density(p,d);
   float f=1.-exp(-stepLen*den*.757);
   if(f>.000023)scatterCol+=trans*f*scatter(p,den,fuel);
   trans*=1.-f;
  }
  if(d<.386){
   vec4 vapour=aerosol15(p,fuel,rd);
   if(vapour.a>.00002){
    float m=1.-exp(-vapour.a*stepLen);
    scatterCol+=trans*m*vapour.rgb;
    trans*=1.-m;
   }
  }
  for(int k=0;k<4;k++)if(pos<=tz[k]&&pos+stepLen>tz[k]){scatterCol+=trans*fuel*fire[k];fire[k]=vec3(0.);}
  pos+=stepLen;
 }
 for(int k=0;k<4;k++)col+=fuel*fire[k];
 col+=sp*(.204+.71*smoothstep(.07,.56,s));
 vec3 total=col*trans+scatterCol;
 total+=vec3(.043,.046,.045)*pow(ca,9.)*shaft*(1.-trans);
 vec4 ice=texture(iceMap,st);
 total=mix(total,total*(1.-ice.a)+ice.rgb,.25+.75*sqrt(trans));
 rgba=vec4(specks15(total,st),1.);
}










