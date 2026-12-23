// SEV XV / open-domain, no-buoyancy smoke. Velocities in stage metres per second.
// MacCormack with donor-bound correction. Constraint solid wall uses the actual ship voxels.
layout(local_size_x=8,local_size_y=4,local_size_z=4) in;
layout(binding=0) uniform sampler3D state;
layout(binding=1) uniform sampler3D predicted;
layout(binding=2) uniform sampler3D deriv;
layout(binding=3) uniform sampler3D pressure;
layout(binding=4) uniform sampler3D noiseLUT;
layout(binding=5) uniform sampler3D solid;
layout(binding=6) uniform sampler3D kelvin;
layout(rgba16f,binding=0) writeonly uniform image3D flux;
layout(r16f,binding=1) writeonly uniform image3D scalar;
layout(rgba8,binding=2) writeonly uniform image3D exposure;
uniform float h,dt,sec;
uniform vec3 lo,inv,incident;
uniform vec4 site[45];
uniform vec4 on[15];
uniform float bleed;
const vec3 X=vec3(1.,0.,0.),Y=vec3(0.,1.,0.),Z=vec3(0.,0.,1.);
vec3 u,p;
ivec3 cell;
float sq(float x){return x*x;}
vec3 wind(vec3 x){return textureLod(noiseLUT,(x+.5)/64.,0.).xyz-.5;}
vec3 v(vec3 d){return textureLod(state,u+inv*d,0.).xyz;}
float perp(vec3 d){return length(textureLod(deriv,u+inv*d,0.).xyz);}
float press(vec3 d){return textureLod(pressure,u+inv*d,0.).r;}
vec3 drift(vec3 x){return textureLod(state,u-.5*dt*x*inv/h,0.).xyz;}
void main(){
 cell=ivec3(gl_GlobalInvocationID.xyz);
 u=(vec3(cell)+.5)*inv;p=lo+h*(vec3(cell)+.5);
#if defined(PREDICT)
 vec3 w=texelFetch(state,cell,0).xyz;
 imageStore(flux,cell,textureLod(state,u-dt*drift(w)*inv/h,0.));
#elif defined(CORRECT)
 if(texelFetch(solid,cell,0).x>.45){imageStore(flux,cell,vec4(0.));imageStore(scalar,cell,vec4(0.));return;}
 vec4 W=texelFetch(state,cell,0);
 vec4 A=texelFetch(predicted,cell,0);
 vec4 D=A+.47*(W-textureLod(predicted,u+A.xyz*dt*inv/h,0.));
 vec3 up=u-dt*drift(W.xyz)*inv/h;
 ivec3 k=ivec3(floor(up/inv-.5));
 vec4 mn=vec4(1e4),mx=-mn;
 for(int i=0;i<8;i++){
  ivec3 d=ivec3(i&1,(i>>1)&1,i>>2);
  vec4 f=texelFetch(state,clamp(k+d,ivec3(0),textureSize(state,0)-1),0);
  mn=min(mn,f);mx=max(mx,f);
 }
 A=mix(A,clamp(D,mn,mx),vec4(.78,.78,.78,.997));
 float heat=textureLod(kelvin,up,0.).r*exp(-dt*1.91);
 A*=exp(-dt*vec4(.061,.061,.061,.165));
 if(A.a<.00019)A.a=0.;
 vec3 n=wind(p*.011+sec*vec3(.249,-.445,.628));
 vec3 g=wind(p*.0361+sec*vec3(-.781,.54,1.17));
 vec3 off=n+g*.367;
 for(int i=0;i<15;i++){
  vec4 E=site[i*3];
  vec3 d=p-E.xyz;
  if(dot(d,d)>sq(E.w*3.1+h)||on[i].x<.002)continue;
  vec4 J=site[i*3+1];vec4 Q=site[i*3+2];vec3 axis=J.xyz;
  float id=float(i);float shock=on[i].y;float rate=on[i].z;
  float rad=max(E.w,h*1.79);
  float shift=(i==7?1.53:i==8?1.64:1.03);
  vec3 r=d/rad+off*.48-axis*shift;
  float t=dot(r,axis);
  float R2=dot(r,r)-.42*t*t;
  float mask=max(0.,exp(-R2*1.84)-.03);
  float strength=mask*(rate+.97*shock)*Q.x*on[i].x;
  float flood=1.-exp(-5.38*dt*strength);
  float power=J.w*(.82+rate*.321+.69*shock);
  vec3 swirl=cross(axis,r);
  vec3 jet=axis+off*(1.04+.53*shock)+swirl*(.386+.436*sin(1.89*sec+id*6.44))+.279*r;
  A.xyz=mix(A.xyz,power*jet,1.-exp(-11.7*dt*strength));
  A.a+=dt*(1.47+2.5*rate+2.7*shock)*strength;
  heat+=dt*(5.46+7.13*shock)*strength*Q.y;
 }
 // Mechanical release into the rarefied surroundings. No vertical updraft.
 float adv=smoothstep(.0004,.281,A.a);
 A.xyz+=dt*adv*(21.*off+vec3(-.96,.54,-2.23));
 vec3 e=min(u,1.-u)/inv;
 float open=smoothstep(.25,9.,min(min(e.x,e.y),e.z));
 A.a=clamp(A.a*open,0.,2.48);
 A.xyz*=.83+.17*open;
 imageStore(scalar,cell,vec4(min(2.81,heat)));
 imageStore(flux,cell,A);
#elif defined(DIV)
 vec3 a=v(X)-v(-X),b=v(Y)-v(-Y),c=v(Z)-v(-Z);
 vec4 q=.5*vec4(b.z-c.y,c.x-a.z,a.y-b.x,a.x+b.y+c.z);
 imageStore(flux,cell,q);
#elif defined(RELAX)
 float div=texelFetch(deriv,cell,0).w;
 float r=(press(X)+press(-X)+press(Y)+press(-Y)+press(Z)+press(-Z)-div)*.16649;
 imageStore(scalar,cell,vec4(r));
#elif defined(PROJECT)
 vec4 w=texelFetch(state,cell,0);
 vec3 grad=.5*vec3(press(X)-press(-X),press(Y)-press(-Y),press(Z)-press(-Z));
 vec3 eta=vec3(perp(X)-perp(-X),perp(Y)-perp(-Y),perp(Z)-perp(-Z));
 vec3 curl=texelFetch(deriv,cell,0).xyz;
 vec3 force=cross(eta/max(length(eta),.007),curl);
 w.xyz-=grad;
 w.xyz+=dt*min(5.64,205./max(.1,length(force)))*force;
 w.xyz*=min(1.,246./max(.01,length(w.xyz)))*(1.-step(.45,texelFetch(solid,cell,0).r));
 imageStore(flux,cell,w);
#elif defined(SCATTER)
 float rho=texelFetch(state,cell,0).w;
 if(rho<.0016){imageStore(exposure,cell,vec4(0.));return;}
 float therm=texelFetch(kelvin,cell,0).r;
 float tau=.36*h*rho;
 vec3 sun=normalize(incident);float t=.25;
 for(int j=0;j<27;j++){
  float stepLen=.675+.096*float(j)+.0072*float(j*j);
  t+=stepLen;
  vec3 at=u+inv*t*sun;
  float block=textureLod(solid,at,0.).x;
  tau+=h*stepLen*(textureLod(state,at,0.).w+4.12*block);
  if(tau>339.)break;
 }
 float trans=exp(-.0153*tau);
 float glow=.0;
 for(int i=0;i<15;i++){
  vec4 E=site[i*3];
  vec4 J=site[i*3+1];
  vec4 q=site[i*3+2];
  vec3 bias=E.xyz+J.xyz*E.w*.741;
  float x=length(bias-p)/E.w;
  if(x>7.8)continue;
  float bright=(.93+.26*on[i].z+1.47*on[i].y)*on[i].x;
  glow+=bright*q.y*q.y*exp(-.82*x)*smoothstep(0.,1.21,7.8-x);
 }
 float g=sqrt(clamp(rho/2.48,.0,1.));
 imageStore(exposure,cell,vec4(g,sqrt(therm/2.81),trans*g,g*sqrt(min(1.,glow*.57))));
#endif
}
