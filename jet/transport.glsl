// A moving, nozzle-relative grid. Coordinates are metres; +Z is down the plume.
// Each quadrant is simulated independently. This is a visual-effects model
// with reduced velocities and a weak pressure projection, not engine CFD.
// flow = resolved velocity (xyz), thermal excess (w)
// species = exhaust mass fraction (x), remaining reactive fraction (y)
layout(local_size_x=8,local_size_y=4,local_size_z=4) in;
layout(binding=0) uniform sampler3D flow;
layout(binding=1) uniform sampler3D species;
layout(binding=2) uniform sampler3D aux;
layout(binding=3) uniform sampler3D auxSpecies;
layout(binding=4) uniform sampler3D pressure;
layout(binding=5) uniform sampler3D noiseLUT;
layout(rgba16f,binding=0) writeonly uniform image3D outState;
layout(rg16f,binding=1) writeonly uniform image3D outSpecies;
layout(r16f,binding=2) writeonly uniform image3D outPressure;
layout(rg8,binding=3) writeonly uniform image3D packedState;
uniform ivec3 dims;
uniform vec3 dx;
uniform float dt,sec;
layout(rg16f,binding=4) uniform image3D shutterSum;
uniform float weight;
uniform int first;
const ivec3 E=ivec3(1,0,0),N=ivec3(0,1,0),D=ivec3(0,0,1);
ivec3 cell,lo,hi;
vec3 pos,invd,uvw;
float phase;

float pow2(float x){return x*x;}
vec3 field(vec3 p){return textureLod(noiseLUT,(p+.5)/64.,0.).xyz*2.-1.;}
vec3 tc(vec3 v) {return clamp(v,(vec3(lo)+.5)*invd,(vec3(hi)+.5)*invd);}
ivec3 bc(ivec3 v) {return clamp(v,lo,hi);}
vec4 tap(vec3 v){return textureLod(flow,tc(v),0.);}
vec3 velocity(ivec3 d){return texelFetch(flow,bc(cell+d),0).xyz;}
float potential(ivec3 d){return texelFetch(pressure,bc(cell+d),0).x;}
float curlMag(ivec3 d){return length(texelFetch(aux,bc(cell+d),0).xyz);}
vec3 trace(vec3 v, float delta) {
 vec3 k=delta*invd/dx;
 vec3 mid=tap(uvw+.5*k*v).xyz;
 // A bounded RK2 trace avoids crossing the moving, high-shear jet twice.
 return tc(uvw+k*mix(v,mid,.77));
}

void main(){
 cell=ivec3(gl_GlobalInvocationID.xyz);
 if(any(greaterThanEqual(cell,dims)))return;
 ivec3 extent=ivec3(dims.xy/2,dims.z);
 ivec3 tile=cell/extent;
 lo=tile*extent;
 hi=lo+extent-1;
 invd=1./vec3(dims);
 uvw=(vec3(cell)+.5)*invd;
 pos=(vec3(cell-lo)+.5)*dx-vec3(12.,12.,0.);
 phase=4.743*float(tile.x)+1.864*float(tile.y)+2.956*float(tile.x*tile.y);
#if defined(TRACE)
 vec3 uv0=trace(texelFetch(flow,cell,0).xyz,-dt);
 imageStore(outState,cell,tap(uv0));
 imageStore(outSpecies,cell,textureLod(species,uv0,0.));
#elif defined(CORRECT)
 vec4 orig=texelFetch(flow,cell,0);
 vec2 old=texelFetch(species,cell,0).rg;
 vec4 a=texelFetch(aux,cell,0);
 vec2 mass=texelFetch(auxSpecies,cell,0).rg;
 vec3 src=trace(orig.xyz,-dt);
 vec3 rev=trace(orig.xyz,dt);
 vec4 corrected=a+.5*(orig-textureLod(aux,rev,0.));
 vec2 mc=mass+.5*(old-textureLod(auxSpecies,rev,0.).rg);
 ivec3 corner=ivec3(floor(src*vec3(dims)-.5));
 vec4 v0=vec4(1e5),v1=vec4(-1e5);
 vec2 m0=vec2(2.),m1=vec2(-2.);
 // Limited MacCormack for momentum, heat, mixture and residual fuel.
 for(int q=0;q<8;q++){
  ivec3 v=bc(corner+ivec3(q&1,(q>>1)&1,(q>>2)&1));
  vec4 ai=texelFetch(flow,v,0);
  vec2 mi=texelFetch(species,v,0).rg;
  v0=min(v0,ai);v1=max(v1,ai);
  m0=min(m0,mi);m1=max(m1,mi);
 }
 a=mix(a,clamp(corrected,v0,v1),vec4(.64,.64,.68,.88));
 mass=mix(mass,clamp(mc,m0,m1),.86);
 float h=pos.z;
 float radius=length(pos.xy);
 float id=pos.x>0.?1.:-1.;
 vec2 local=pos.xy-vec2(id*1.04,0.);
 float r=length(local);
 float cycle=sec+.039*sin(1.73*phase+.3)+id*.0071;
 float throttle=smoothstep(.006,.328,cycle);

 float wake=.038*sin(32.8*sec+phase)+.024*sin(57.8*sec-phase*2.4)+.011*cos(79.31*sec+phase*3.14);
 float U=(103.+129.*throttle)*(1.+wake);
 float tail=smoothstep(1.,14.,h);
 float distal=smoothstep(21.,68.,h);

 float width=1.23+.079*h;
 // A self-similar mean carrier entrains ambient air. Resolved eddies are
 // transported independently and exchange momentum with this broad coflow.
 float profile=exp(-pow2(radius/(width*1.53)));
 float downstream=U/(1.+h*.0084);
 vec2 air=vec2(1.7*sin(phase+.5),-1.2*cos(phase-1.4));
 vec3 target=vec3(air*.8+pos.xy*((.067-.038*distal)*downstream/width)*profile,19.+(downstream-19.)*(.19+.81*profile));
 float relax=5.8+2.1*(1.-tail);
 a.xyz=mix(a.xyz,target,1.-exp(-dt*relax));
 // A turbulent shear layer grows out of the twin lips. Injection correlation
 // lengths increase downstream. Only momentum receives this forcing.
 vec3 eddyPos=vec3(pos.xy,h*.35-sec*42.+23.74*phase);
 float scale=.43/(1.+.018*h);
 vec3 bulk=field(vec3(pos.xy*scale,h*.064-sec*6.4+7.03*phase));
 vec3 fine=field(eddyPos*vec3(.94,.94,.48)+bulk*.36+phase*16.7);
 vec3 wind=bulk+.67*fine;
 float weight=(.75+.25*tail)*smoothstep(-.04,.37,mass.x+.48*profile);
 float shear=.61+1.72*(1.-abs(2.*mass.x-1.))+.42*(1.-profile);
 a.xyz+=wind*vec3(1.,1.,1.48)*min(1.,dt*9.)*weight*(18.+28.*throttle)*(1.-.24*distal)*shear;
 // Temperature relaxation, dilution, finite-rate afterburn in cells which
 // contain hot exhaust and entrained air. Yield is limited by residual fuel.
 float entrained=max(0.,1.-mass.x);
 float reacted=mass.y*(1.-exp(-dt*26.7*entrained*smoothstep(.04,.36,a.w)));
 mass.y-=reacted;
 a.w+=reacted*(.80-.45*distal);
 a.w*=exp(-dt*(1.93+.68*distal+.83*entrained+.31*a.w*a.w+.82*(1.-throttle)));
 mass*=exp(-dt*(.24+.51*entrained+.31*distal));
 // The exit boundary is a pair of real 1.63 m apertures with time-staggered
 // pilots. The inlet field includes the first expansion and recompression.
 float cellLength=3.54+.67*throttle;
 float arg=6.283185*(h/(cellLength+.042*h))+.14*sin(38.*cycle+phase)+.12*id;
 // Seed low-amplitude helical instability of the outer shear layer.
 float az=phase*5.82+sec*(29.66+id*2.8)-.16*h;
 float helix=dot(local,vec2(cos(az),sin(az)))/max(.32,r);
 float jetRadius=.792+.055*h-.055*sin(arg)+.056*helix*smoothstep(.4,2.8,h);
 float inlet=1.-smoothstep(jetRadius-.15,jetRadius+.22,r+.068*fine.x);

 float keep=1.-smoothstep(max(.95,U*dt*1.09),4.86,h);
 float supply=inlet*keep;
 float vOut=U*(1.-.063*cos(arg)+.028*fine.z);
 vec2 normal=local/max(.32,r);
 float conv=U*(-.061*cos(arg-.15)+.059+.079*helix*smoothstep(.21,.91,r));
 vec3 inj=vec3(normal*conv+wind.xy*13.05+vec2(normal.y,-normal.x)*id*5.51-vec2(id*7.12,0.),vOut);
 float temp=(.82+.18*throttle)*(.966+.069*sin(arg)+wake*.43+.049*fine.y+.045*bulk.x-.057*smoothstep(.5,.92,r));
 // Do not allow a stagnant parcel outside the lip to recirculate
 // indefinitely into the next frame.
 float reset=1.-smoothstep(.31,1.33,h);
 a.w*=1.-reset*(1.-inlet);
 mass*=1.-reset*(1.-inlet);
 a=mix(a,vec4(inj,temp),supply);
 mass=mix(mass,vec2(1.,.71+.094*wind.y),supply);
 float border=smoothstep(10.4,12.,max(abs(pos.x),abs(pos.y)));
 a.w*=1.-.74*border;
 mass*=1.-.74*border;
 a.w=clamp(a.w,0.,1.35);
 mass=clamp(mass,vec2(0.),vec2(1.));
 imageStore(outState,cell,a);
 imageStore(outSpecies,cell,vec4(mass,0.,0.));
#elif defined(CURL)
 vec3 ax=(velocity(E)-velocity(-E))*(.5/dx.x);
 vec3 ay=(velocity(N)-velocity(-N))*(.5/dx.y);
 vec3 az=(velocity(D)-velocity(-D))*(.5/dx.z);
 vec3 omega=vec3(ay.z-az.y,az.x-ax.z,ax.y-ay.x);
 float div=ax.x+ay.y+az.z;
 // Leave the near-nozzle expansion alone. The entrainment zone receives a
 // weak pressure projection to relax spurious compression after advection.
 imageStore(outState,cell,vec4(omega,div*smoothstep(1.7,6.3,pos.z)));
#elif defined(RELAX)
 vec3 k=1./(dx*dx);
 vec3 sumP=vec3(potential(E)+potential(-E),potential(N)+potential(-N),potential(D)+potential(-D));
 float rhs=texelFetch(aux,cell,0).w;
 float nextP=(dot(k,sumP)-rhs)*.5/(k.x+k.y+k.z);
 imageStore(outPressure,cell,vec4(nextP*.981));
#elif defined(PROJECT)
 vec4 state=texelFetch(flow,cell,0);
 vec3 omega=texelFetch(aux,cell,0).xyz;
 vec3 gradP=.5*vec3(potential(E)-potential(-E),potential(N)-potential(-N),potential(D)-potential(-D))/dx;
 vec3 gradW=.5*vec3(curlMag(E)-curlMag(-E),curlMag(N)-curlMag(-N),curlMag(D)-curlMag(-D))/dx;
 vec3 f=cross(gradW/max(.01,length(gradW)),omega);
 vec3 vort=f*(dt*29.8*dx.x);
 float free=smoothstep(1.7,7.1,pos.z);
 state.xyz+=free*(vort*min(1.,5.2/max(length(vort),.001))-gradP*.77);
 state.z=clamp(state.z,4.,269.);
 state.xy*=min(1.,47./max(.01,length(state.xy)));
 imageStore(outState,cell,state);
#elif defined(EXPOSE)
 vec2 fields=vec2(texelFetch(flow,cell,0).w,texelFetch(species,cell,0).r);
 vec2 acc=first==1?vec2(0.):imageLoad(shutterSum,cell).rg;
 acc+=fields*fields*weight;
 imageStore(shutterSum,cell,vec4(acc,0.,0.));
#elif defined(STORE)
 vec2 acc=sqrt(max(vec2(0.),imageLoad(shutterSum,cell).rg));
 acc=max(vec2(0.),acc-vec2(.0015,.0025));
 imageStore(packedState,cell,vec4(sqrt(acc*vec2(.8,1.)),0.,1.));
#endif
}
