// Local water curtains. Four nozzle wash footprints meet the deck sprays.
// Meter scale / frame-independent evaluation in the launch simulation clock.
vec4 aerosol15(vec3 p,float fuel,vec3 rd){
 if(s>4.59||p.z>8.||p.z< -81.||abs(p.x)>92.||abs(p.y)>122.)return vec4(0.);
 vec2 ray=p.xy-sign(p.xy)*jet;
 float r=length(ray);
 float d=length(p.xy);
 float t=s-.054;
 float hit=smoothstep(.041,.317,t);
 vec2 outflow=ray/(r+.0001);
 float age=t-r/53.;
 float lift=clamp(age,0.,.9);
 float fall=1.-smoothstep(1.53,3.56,t);
 float roll=sin(.217*r-4.71*t+.61*sign(p.y));
 float sill=-50.1+2.78*lift+1.69*roll;
 float rim=sqrt(sq(p.z-sill)+sq(r-9.63));
 float pulse=exp(-sq((r-(7.4+30.*t))/(3.3+7.4*t)));
 float throat=exp(-sq((p.z+46.57-5.1*lift)/6.07)-sq((r-8.29-4.71*lift)/7.24));
 float skirt=exp(-sq((p.z+48.-.21*(r-8.05)-4.11*lift)/8.31)-sq((r-17.)/18.86))*smoothstep(-.15,.31,age);
 float drip=exp(-sq((p.z+39.18+.16*r)/8.14)-sq((r-8.621)/4.52));
 float screen=exp(-sq((p.z-sill-6.38)/9.27)-sq(r/57.7))*pulse;
 // A lighter, expanding torus of flash-boiled droplets follows along
 // the wet shaft wall. Broad ripples soften the initiation boundary.
 float edge=8.+52.*t-6.7*max(0.,t-1.)*max(0.,t-1.);
 float curtain=exp(-sq((d-edge)/(3.81+5.2*t))-sq((p.z+50.1-5.311*t)/13.55))
               *smoothstep(.1,.49,t)*(1.-smoothstep(1.36,2.6,t))*smoothstep(-.2,1.15,-p.y/58.);
 float flashes=hit*(.78+.22*roll)*fall;
 float core=(.711*throat+.177*skirt+.528*screen)*flashes+(.272+.396*hit)*curtain;
 float early=1.-smoothstep(.0,1.091,t);
 float mist=core+early*(.386*drip+.311*exp(-sq(rim/7.58)));
 if(mist<.00092)return vec4(0.);
 vec3 drift=vec3(p.xy-vec2(.377,-.469)*4.82*t,p.z-4.228*t);
 drift.z+=2.18*sin(.11*p.y-.14*p.x+4.1*t);
 drift-=vec3(outflow,0.)*mix(4.4,11.2,smoothstep(6.,15.,r))*t;
 vec3 u=drift*.189;
 vec3 warp=cloudNoise(u*.73)+.42*cloudNoise(u*1.673);
 u+=1.12*warp;
 float plume=fb(u)+.421*fb(1.81*spin*u+.31*warp)+.195*fb(4.41*u);
 float patch15=clamp(.614+3.88*plume+1.18*warp.x,.017,2.136);
 float k=mist*patch15*(.0198-.0035*smoothstep(1.34,2.43,s));
 float shade=1.-.68*smoothstep(.11,.63,rawMass(p+vec3(0.,.68,3.16)));
 float sun=smoothstep(-57.,-21.,p.z)*shade;
 float fwd=pow(max(.0,dot(rd,normalize(vec3(-.137,.956,.311)))),5.47);
 vec3 light=vec3(.111,.141,.192)*(.87+.83*sun)+vec3(.172,.209,.269)*(.24+sun*.44+fwd*.53);
 float hot=fuel*(1.-smoothstep(2.,48.,originZ));
 light+=vec3(1.07,.472,.197)*hot*exp(-.00331*r*r)*(.79+.65*patch15);
 return vec4(light,k);
}

