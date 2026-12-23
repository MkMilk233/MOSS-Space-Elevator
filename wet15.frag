#version 430 core
// Lens protector and two damped oscillators in a vehicle-mounted camera.
// Each cell carries a fixed wetting site and its own contact angle and release time.
uniform sampler2D negative,padDepth;
// Carry the reciprocal focal distance through the same shutter as the colour.
// The alpha channel of this intermediate pass is otherwise unused.
float vergence(vec2 point){
 return 1./max(1.,textureLod(padDepth,point,0.).r);
}
uniform vec2 wh;
uniform int pod;
uniform float seconds,shutter;
in vec2 uv;
out vec4 rgba;
float sat(float x){return clamp(x,0.,1.);}
float sq(float t){return t*t;}
vec3 hash33(vec2 v){
 vec3 p=fract(vec3(v.xyx)*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);
 return fract((p.xxy+p.yxx)*p.zyx);
}
float noise(vec2 p){
 vec2 i=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 return mix(mix(hash33(i).x,hash33(i+vec2(1,0)).x,f.x),
            mix(hash33(i+vec2(0,1)).x,hash33(i+1.).x,f.x),f.y)-.5;
}
vec3 osc(float t,float damping,float freq){
 if(t<0.)return vec3(0.);
 float w=t*freq*6.283185;
 return exp(-t*damping)*vec3(.67*sin(1.27*w),sin(w),.521*sin(w*.592));
}
vec3 movement(float t){
 vec3 b=.693*osc(t-.162,4.53,5.11)+1.08*osc(t-.392,3.217,6.26)
        +.432*osc(t-.617,2.11,9.42)+.279*osc(t-1.136,1.873,3.19);
 float drive=smoothstep(.029,.274,t)*(1.-smoothstep(1.2,3.826,t));
 float low=sin(t*7.61);
 b+=drive*vec3(.073*sin(t*61.11),.146*cos(t*46.31),.181*sin(t*42.97));
 b.y-=.37*exp(-sq((t-.4)/.111));
 b.z+=drive*low*.19;
 return b*(pod>0?.00585:.00465);
}
vec2 stretch(vec2 p,float t){
 vec3 m=movement(t);
 vec2 a=(p-.5)*vec2(1.,wh.y/wh.x);
 float ripple=.000261*sin(11.1*a.y+42.31*t)*smoothstep(.1,.36,t)*(1.-smoothstep(.71,2.91,t));
 return ((a*(1.-.022)+m.xy+vec2(-a.y,a.x)*m.z*1.32)+ripple)*vec2(1.,wh.x/wh.y)+.5;
}
vec4 stain(vec2 p,float scale,vec2 seed,float threshold,float size,float life){
 // Radial surface gradients of individual beads. Large beads shear before
 // slipping. The softer trailing film is deliberately less reflective.
 vec2 g=p*scale+seed;
 vec2 id=floor(g);vec2 f=fract(g);
 vec4 sum=vec4(0.);
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
  vec2 k=vec2(i,j);
  vec3 h=hash33(id+k+seed);
  if(h.x<threshold)continue;
  vec3 r=hash33(id+k+7.437);
  float on=h.z<.24?-.49:mix(.377,1.32,r.z);
  float age=seconds-on;
  float a=smoothstep(.0,.116,age)*(1.-smoothstep(.48*life,(1.27+.8*h.x)*life,age));
  if(a<.001)continue;
  float tilt=h.y-.5;
  float slip=max(0.,age-.129);
  vec2 d=f-(k+vec2(h.y,r.y)*.98+.011);
  float push=smoothstep(.327,1.842,seconds);
  d.y-=slip*slip*(.018+.076*r.x);
  d+=vec2(.009,-.019)*sin(14.54*age);
  d.x+=tilt*push*.041;
  float radius=(.074+.22*pow(r.x,2.7))*size;
  d/=radius;
  d.x+=.137*d.y*tilt;
  d.y*=.956-.217*slip*push;
  float q=length(d)*(.961+.098*tilt*sin(d.x*6.+d.y*1.469));
  if(q>1.817)continue;
  float enter=smoothstep(.0,.26,age);
  float rim=1.-smoothstep(.391,1.463,q);
  float spec=exp(-sq((q-.836)/.399));
  float haze=1.-smoothstep(.19,1.746,q);
  float amp=a*(.68+.321*h.y);
  sum.xy+=d*amp*rim;
  sum.z+=haze*amp;
  sum.w+=spec*amp*(.314-.378*d.y+.17*d.x);
 }
 return sum;
}
// Coalescence on the protective glass. The main site is stationary until
// the pressure front arrives, then retreats down the window along a thin tail.
vec3 beads(vec3 c,vec2 p,vec2 scene,float t,float printScale){
 vec2 screen=vec2(1.,wh.y/wh.x);
 float trigger=smoothstep(.311,.429,t);
 for(int i=0;i<13;i++){
  vec3 h=hash33(vec2(float(i)*1.113,7.314+float(pod)*.517));
  vec3 r=hash33(vec2(131.+float(i)*.469,32.69));
  vec2 center=(h.xy-.5)*vec2(.973,.413);
  if(length(center*vec2(.91,1.718))<.266)center.x+=sign(center.x+.0001)*.233;
  float start=.291+.72*r.x*r.x;
  float age=t-start;
  if(age<0.||age>2.66)continue;
  float gain=smoothstep(0.,.061,age)*(1.-smoothstep(.44+1.06*h.z,1.32+1.29*h.z,age));
  float shock=1.-exp(-12.8*age);
  float size=(.00378+.01213*r.z*r.z)*(.74+.26*shock);
  float lag=max(.0,age-.417*h.y);
  center.y+=.00366*shock+.0091*age+.018*lag*lag;
  center.x+=.0041*cos(13.*age+h.z*6.283)+lag*.021*(h.y-.5);
  vec2 d=(p-center)/size;
  d.x+=d.y*(r.y-.49)*.167;
  d.y*=.896-.163*smoothstep(.19,1.02,age);
  vec2 q=vec2(d.x*(1.+.141*max(.0,-d.y)),d.y);
  float rad=length(q);
  if(rad>2.22)continue;
  float rim=exp(-sq((rad-.961)/.426));
  float opacity=(1.-smoothstep(.52,1.584,rad))*gain;
  float bright=exp(-sq((rad-.781)/.419))*smoothstep(-.12,.689,-d.y+.28*d.x);
  vec2 ray=clamp(.5+center/screen-.060*d/screen,vec2(.008),vec2(.992));
  vec3 rgb=textureLod(negative,ray,4.52+printScale).rgb;
  vec3 field=textureLod(negative,scene,5.78+printScale).rgb;
  vec3 sparkle=min(vec3(2.68),.19+field+.311*textureLod(negative,clamp(ray+vec2(.0,.133),.0,1.),5.38+printScale).rgb);
  vec3 layer=mix(field,rgb,.517)*(1.-.24*rim)+sparkle*bright*.86;
  layer+=vec3(.021,.032,.044)*rim;
  c=mix(c,layer,min(.642,.59*opacity));
 }
 return c;
}
void main(){
 float t=seconds;
 vec2 p=(uv-.5)*vec2(1.,wh.y/wh.x);
 float dt=shutter/24.;
 vec2 center=stretch(uv,t);
 vec2 before=stretch(uv,t-dt*.5);
 vec2 after=stretch(uv,t+dt*.5);
 float jitter=length((after-before)*wh);
 float lod=clamp(log2(max(1.,jitter*.141)),0.,1.5);
 vec3 c=textureLod(negative,center,lod).rgb;
 float dist=vergence(center);
 float T=1.;
 if(jitter>.216){
  for(int i=0;i<8;i++){
   float f=(float(i)+.5)/8.;
   vec2 tap=stretch(uv,t+dt*(f-.5));
   float wt=1.-.47*pow(abs(f-.5)*2.,2.);
   c+=textureLod(negative,tap,lod).rgb*wt;
   dist+=vergence(tap)*wt;T+=wt;
  }
  c/=T;
 }
 float wave=exp(-sq((t-.584)/.482))+.513*exp(-sq((t-1.14)/.941));
 float edge=smoothstep(.07,.486,length(p*vec2(.871,1.911)));
 float layer=sat(.41+.69*edge+.27*(uv.y-.5));
 vec2 k=p+vec2(.58,.32)+vec2(7.97,4.66)*float(pod);
 vec4 big=stain(k,10.,vec2(3.,19.),.585,1.64,1.346);
 vec4 fine=stain(k,34.,vec2(131.,2.),.691,1.34,1.042);
 vec4 minims=stain(k,88.,vec2(11.,13.),.715,.9,.922);
 vec4 drops=big+.736*fine+.411*minims;
 float printScale=log2(wh.x/3840.);
 if(drops.z>.001){
  vec2 bend=vec2(.019,.0417)*(big.xy+.379*fine.xy+.263*minims.xy);
  float power=clamp(.858*layer*drops.z,0.,.721);
  vec3 refract0=textureLod(negative,center-bend,3.74+printScale+1.33*big.z).rgb;
  vec3 scatPatch=textureLod(negative,center-.74*bend-vec2(.0,.011),4.81+printScale).rgb;
  c=mix(c,mix(refract0,scatPatch,.249),power);
  c+=drops.w*layer*(.032+.383*scatPatch);
  c*=1.-.123*layer*drops.z;
 }
 // Veiling glare through the finest fog, particularly underneath the sky light.
 vec2 air=k*11.+vec2(2.45,3.13)*t;
 float scatPatch=.713+.484*noise(air)+.283*noise(air*2.3)+.277*noise(air*6.1);
 float mist=(.12+.70*edge)*wave*scatPatch;
 mist*=.78+.56*smoothstep(.31,.76,uv.y);
 vec3 wash=textureLod(negative,center,6.44+printScale).rgb;
 c=mix(c,wash,.096*mist);
 c+=mist*(vec3(.016,.027,.034)+vec3(.042,.031,.021)*clamp(wash,.0,3.));
 if(t<3.8)c=beads(c,p,center,t,printScale);
 rgba=vec4(c,dist/T);
}

