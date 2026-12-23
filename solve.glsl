// A collocated incompressible smoke grid. Velocity in m/s. Pressure scaled by dt / dx.
// Staged update, no in-place stencil writes. Open sides, no penetration at the floor.
layout(local_size_x=8,local_size_y=4,local_size_z=4) in;
layout(binding=0) uniform sampler3D state;
layout(binding=1) uniform sampler3D predicted;
layout(binding=2) uniform sampler3D derivatives;
layout(binding=3) uniform sampler3D pressure;
layout(binding=4) uniform sampler3D noiseLUT;
layout(rgba16f,binding=0) writeonly uniform image3D dest;
layout(r16f,binding=1) writeonly uniform image3D scalar;
layout(r8,binding=2) writeonly uniform image3D cache;
uniform float dt,sec,h;
uniform vec3 inv;
const vec3 lo=vec3(-112.,-100.,-90.);
const vec3 size=vec3(224.,140.,112.);
vec3 u,p;
ivec3 cell;
vec3 vel(vec3 offset){return textureLod(state,u+inv*offset,0.).xyz;}
float vort(vec3 offset){return length(textureLod(derivatives,u+inv*offset,0.).xyz);}
float pr(vec3 offset){return textureLod(pressure,u+inv*offset,0.).x;}
vec3 rn(vec3 pt){return textureLod(noiseLUT,pt/64.,0.).xyz*2.-1.;}
vec3 E=vec3(1.,0.,0.),N=vec3(0.,1.,0.),U=vec3(0.,0.,1.);
float envelope(vec3 a,vec3 c,vec3 radius){vec3 f=(a-c)/radius;return exp(-dot(f,f));}
void main(){
 cell=ivec3(gl_GlobalInvocationID.xyz);
 u=(vec3(cell)+.5)*inv;p=lo+size*u;
#if defined(PREDICT)
 vec3 v=texelFetch(state,cell,0).xyz;
 vec3 mid=textureLod(state,u-.5*dt*v/size,0.).xyz;
 vec4 q=textureLod(state,u-dt*mid/size,0.);
 imageStore(dest,cell,q);
#elif defined(CORRECT)
 vec4 orig=texelFetch(state,cell,0);
 vec4 a=texelFetch(predicted,cell,0);
 vec4 rev=textureLod(predicted,u+dt*a.xyz/size,0.);
 vec4 corrected=a+.42*(orig-rev);
 vec3 upstream=u-dt*orig.xyz/size;
 ivec3 corner=ivec3(floor(upstream/inv-.5));
 ivec3 lim=textureSize(state,0)-1;
 vec4 mn=vec4(1e4),mx=-mn;
 for(int i=0;i<8;i++){
   ivec3 shift=ivec3(i&1,(i>>1)&1,i>>2);
   vec4 q=texelFetch(state,clamp(corner+shift,ivec3(0),lim),0);
   mn=min(mn,q);mx=max(mx,q);
 }
 a=mix(a,clamp(corrected,mn,mx),vec4(.66,.66,.66,.99));
 a*=exp(-dt*vec4(.163,.163,.145,.146));
 float on=smoothstep(-.16,.49,sec);
 float strength=.55+.53*on-.53*smoothstep(1.48,4.5,sec);
 vec3 n=rn(p*.091+vec3(-sec*.8,sec*.31,.53*sec));
 vec3 fine=rn(p*.38+vec3(sec,-sec*.6,sec*1.7));
 vec3 j=vec3(abs(p.x),p.yz)+n*2.45+fine*.69;
 // Primary downward impingement, lateral deflection and humid water deluge.
 float core=envelope(j,vec3(20.63,-14.77,-70.),vec3(6.2,7.7,12.2));
 float source=envelope(j,vec3(25.,-24.,-80.),vec3(12.6,10.,6.));
 float vent=envelope(j,vec3(53.5,-19.,-76.4),vec3(10.5,6.4,6.6));
 float rear=envelope(j,vec3(25.,11.,-78.),vec3(16.,10.,7.2));
 float floorMist=envelope(j,vec3(18.,-32.,-85.),vec3(26.,9.,5.6));
 float side=sign(p.x);float wind=smoothstep(-18.,18.,p.x);
 float modulation=.90+.167*sin(8.7*sec+side*3.)+.19*n.y;
 float src=source*1.51+vent*.835+rear+.29*floorMist;
 a.w+=dt*strength*max(.0,src-.083)*modulation*6.55;
 a.xyz=mix(a.xyz,vec3(0.,-1.,-48.)*strength,1.-exp(-dt*core*13.));
 a.xyz=mix(a.xyz,vec3(side*36.2,-21.+wind*2.7,8.5-wind*4.35)*strength+13.5*n+fine*10.5,1.-exp(-dt*(source+rear)*10.));
 a.xyz=mix(a.xyz,vec3(side*20.,-6.,20.3-11.5*wind)*strength+n*10.2+fine*7.6,1.-exp(-dt*vent*10.));
 a.xyz+=dt*floorMist*vec3(side*5.,-54.,-1.5)*strength;
 // Buoyancy, weak crosswind and blast turbulence.
 a.xyz+=dt*min(a.w*3.,1.)*(vec3(side*.34,-.91,5.62-wind*2.55)+n*8.35+fine*5.5);
 float spill=envelope(j,vec3(63.,-34.,-84.),vec3(19.,14.,5.58));
 a.xyz+=dt*spill*vec3(side*11.,-19.4,2.5);
 a.w+=dt*spill*.62*strength;
 a.xyz+=dt*(4.*n+3.*fine)*smoothstep(.005,.24,a.w);
 a.z=max(a.z,-max(0.,(p.z+89.55))*8.);
 // Open water trenches and smaller dust sources along the near apron.
 float apron=envelope(p+2.1*n+fine,vec3(-35.,-79.,-82.3),vec3(20.,6.4,4.4));
 apron+=envelope(p+2.54*n+.83*fine,vec3(68.,-81.,-82.4),vec3(13.,5.1,4.73));
 float jetwash=(1.-smoothstep(.13,1.42,sec));
 a.w+=dt*max(0.,apron-.06)*2.83*jetwash;
 a.xyz=mix(a.xyz,vec3(side*3.7,-3.,8.9)+n*6.3+fine*3.2,1.-exp(-8.5*dt*jetwash*apron));
 a.w=clamp(a.w*exp(-dt*.34*(1.-smoothstep(-97.,-61.,p.y))),0.,1.);
 imageStore(dest,cell,a);
#elif defined(CURLDIV)
 vec3 x=vel(E)-vel(-E),y=vel(N)-vel(-N),z=vel(U)-vel(-U);
 if(cell.z==0)z=vel(U)+texelFetch(state,cell,0).xyz;
 vec3 curl=vec3(y.z-z.y,z.x-x.z,x.y-y.x);
 imageStore(dest,cell,.5*vec4(curl,x.x+y.y+z.z));
#elif defined(RELAX)
 float b=texelFetch(derivatives,cell,0).w;
 float v=(pr(E)+pr(-E)+pr(N)+pr(-N)+pr(U)+pr(-U)-b)/6.;
 imageStore(scalar,cell,vec4(v*.998));
#elif defined(PROJECT)
 vec4 v=texelFetch(state,cell,0);
 vec3 g=.5*vec3(pr(E)-pr(-E),pr(N)-pr(-N),pr(U)-pr(-U));
 vec3 eta=vec3(vort(E)-vort(-E),vort(N)-vort(-N),vort(U)-vort(-U));
 vec3 w=texelFetch(derivatives,cell,0).xyz;
 vec3 f=cross(eta/max(length(eta),.007),w);
 v.xyz-=g;
 v.xyz+=dt*min(10.27,68./max(length(f),.01))*f;
 if(cell.z==0)v.z=max(0.,v.z);
 v.xyz*=min(1.,68./max(.001,length(v.xyz)));
 imageStore(dest,cell,v);
#elif defined(OUTPUT)
 float rho=texelFetch(state,cell,0).w;
 imageStore(cache,cell,vec4(sqrt(max(0.,rho))));
#endif
}

