// Half a kilometre of expanding, backlit vapor. Density, advected heat, direct
// visibility, and penetration of the local combustion events share one grid.
uniform sampler3D mass15;
const vec3 lower15=vec3(-1375.,-1144.,2488.);
const vec3 span15=vec3(2496.,2288.,1664.);
vec3 stationDrift15(vec3 back,vec3 rd,float z){
 if(haveMass15==0)return back;
 vec3 a=(lower15-eye)/rd;
 vec3 b=(lower15+span15-eye)/rd;
 vec3 near=min(a,b);vec3 far=max(a,b);
 float lo=max(3.,max(near.x,max(near.y,near.z)));
 float hi=min(z,min(far.x,min(far.y,far.z)));
 if(lo>hi)return back;
 float jitter=rand(gl_FragCoord.xy+41.11);
 vec3 sun=normalize(vec3(-.62,-.875,.165));
 float phase=dot(rd,sun);
 float key=.49+1.16*pow(max(0.,phase),3.2)+.49*pow(max(0.,-phase),2.94);
 float T=1.;vec3 L=vec3(0.);
 float stepSize=(wh.x>2100.?5.12:6.68);
 float t=lo+stepSize*jitter;
 for(int k=0;k<464;k++){
  if(t>=hi||T<.009)break;
  vec3 p=eye+rd*t;
  vec3 local=(p-lower15)/span15;
  float proxy=textureLod(mass15,local,3.).r;
  if(proxy<.00006){t+=32.;continue;}
  float d=textureLod(mass15,local,0.).r;
  if(d<.009){t+=10.44;continue;}
  float ds=d<.142?stepSize*1.445:stepSize;
  vec3 q=p*.0351+vec3(.243,-.421,-.638)*s;
  vec3 roll=cloudNoise(q*.429)+.407*cloudNoise(q*1.113+.34*cloudNoise(q));
  vec3 offset=(roll*18.2+cloudNoise(q*1.34+roll)*6.3);
  vec4 f=textureLod(mass15,local+offset/span15,0.);
  if(f.r>.012){
   vec3 curl=spin*q*1.25+roll*1.31;
   float breakup=fb(curl)+.354*fb(3.48*curl+roll);
   float low=fb(q*.435+.723*roll);
   float density=2.48*f.r*f.r*clamp(.81+2.02*breakup+.784*low,.064,1.79);
   density*=smoothstep(.002,.21,d);
   float lit=clamp(f.b/max(f.r,.025),0.,1.);
   float amber=pow(f.a/max(.025,f.r),2.)*1.754;
   float temp=2.81*f.g*f.g;
   float skin=clamp(1.1+1.79*breakup-.47*low,.14,2.16);
   float charcoal=1.-.53*smoothstep(.025,.485,density);
   float front=pow(lit,1.4)*key*skin;
   vec3 col=vec3(.0073,.013,.023)*(.5+.61*skin)*charcoal;
   col+=vec3(.252,.317,.423)*front*charcoal;
   col+=vec3(.181,.181,.174)*front*pow(max(.01,lit),5.7)*clamp(1.+.44*breakup,.01,1.5);
   col+=vec3(1.36,.293,.051)*amber*skin*charcoal;
   float core=pow(max(0.,(temp-.068)*(.73+.84*skin)),1.78);
   col+=mix(vec3(1.,.141,.016),vec3(1.,.666,.302),smoothstep(.43,1.6,core))*core*2.9;
   float alpha=1.-exp(-density*min(ds,hi-t)*.0198);
   L+=T*alpha*col;
   T*=1.-alpha;
  }
  t+=ds;
 }
 return T*back+L;
}
