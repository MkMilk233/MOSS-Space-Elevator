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
