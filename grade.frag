#version 430 core
in vec2 uv;
out vec4 rgba;
uniform sampler2D light;
uniform float seconds;
uniform int ascent,downlink;
uniform vec2 wh;
uniform float gateRatio16;
float random(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
vec3 blur(vec2 st,float level){
 vec2 v=exp2(level)*.43/wh;
 vec3 c=textureLod(light,st,level).rgb*.21;
 c+=textureLod(light,st+v*vec2(.92,.38),level).rgb*.1975;
 c+=textureLod(light,st+v*vec2(-.38,.92),level).rgb*.1975;
 c+=textureLod(light,st-v*vec2(.92,.38),level).rgb*.1975;
 c+=textureLod(light,st-v*vec2(-.38,.92),level).rgb*.1975;
 return c;
}
vec3 shoulder(vec3 p){
 vec3 a=p*(2.51*p+.03)/(p*(2.43*p+.59)+.14);
 return clamp(a,0.,1.);
}
uniform sampler2D planeMap;
uniform float focalPlane;
// Match out-of-focus highlights on the added particles and volumes to the rendered negative.
// Lens breathing and the range falloff are gentle enough to leave the distant station legible.
vec3 exposure(vec3 base,vec2 offset,float level){
 float d=max(1.,textureLod(planeMap,uv,0.).r);
 if(ascent==1)d=1./max(1.e-7,textureLod(light,uv,max(.0,.904+level)).a);
 float ref=max(5.,focalPlane);
 float pupil=ascent==1?560.:mix(329.,2940.,smoothstep(385.,1422.,ref));
 // The little 13 mm downlink lens at a 10 m setting has much more depth
 // of field than the main unit. Receiver filtering follows in monitor.py.
 if(downlink>0&&ascent==0)pupil=14.;
 float radius=min(13.45,pupil*abs(1./ref-1./d))*wh.x/(3840.*mix(1.,gateRatio16,.72));
 if(ascent==0)radius*=.875+.55*smoothstep(16.8,20.8,seconds);
 if(ascent==0&&d<110.)radius+=.86*(1.-smoothstep(31.,75.,d))*wh.x/(3840.*mix(1.,gateRatio16,.72));
 if(radius<.47)return base;
 vec3 rgb=base;float w=1.;
 float dir=dot(offset,offset);
 float tilt=ascent==1?.97:1.11;
 for(int i=0;i<14;i++){
  float f=float(i)+.5;
  vec2 v=vec2(cos(f*2.399963)*.88,sin(f*2.399963)*1.18);
  vec2 pos=uv+v*radius/wh*sqrt(f/14.);
  float z=max(1.,textureLod(planeMap,pos,0.).r);
  if(ascent==1)z=1./max(1.e-7,textureLod(light,pos,max(.0,.904+level)).a);
  float q=exp(-abs(1./z-1./d)*9.7);
  float lod=clamp(log2(radius*tilt*.38),0.,2.);
  vec3 tap=textureLod(light,pos,lod).rgb;
  rgb+=tap*q;
  w+=q;
 }
 float blend=(ascent==0?.491:.36)+.29*smoothstep(1.18,8.1,radius)+.11*dir;
 return mix(base,rgb/w,blend*smoothstep(.62,1.9,radius));
}

// The Cycles Z pass has a single shutter sample. Measure whether the local
// depth boundary is coherent (a strut) or unresolved (a fast mixed edge).
// Only the latter needs a wide footprint. All light sums stay scene-linear.
float transition15(vec2 coord){
 float z=max(.01,textureLod(planeMap,coord,0.).r);
 vec2 e=1./wh;
 float mismatch=0.,spread=0.;vec2 dir=vec2(0.);
 for(int j=0;j<12;j++){
  float f=float(j)+.5;
  vec2 ray=vec2(cos(f*2.3999632),sin(f*2.3999632));
  vec2 pos=coord+ray*e*sqrt(f)*1.26;
  float u=textureLod(planeMap,pos,0.).r;
  float delta=smoothstep(.012,.086,abs(u-z)/max(.01,min(z,u)));
  mismatch+=delta;dir+=ray*delta;
  spread+=delta*sign(z-u);
 }
 float blend=mismatch/12.;
 float scatter=1.-smoothstep(.172,.313,length(dir)/12.);
 // Let coherent edges retain the physical focus rolloff.
 return clamp((.30+.70*scatter)*smoothstep(.016,.363,blend)+.35*smoothstep(.64,.91,abs(spread)/12.),0.,1.);
}
vec3 emulsion15(vec2 point,vec2 shift,float aperture){
 vec2 stepA=vec2(1.07,1.22)/wh;
 vec3 q=vec3(0.);
 const int count=12;
 for(int i=0;i<count;i++){
  float f=float(i)+.5;
  vec2 dir=vec2(sin(f*2.3999632),cos(f*2.3999632));
  vec2 p=point+stepA*dir*sqrt(f)*(.43+.312*aperture);
  vec3 t=textureLod(light,p,.35).rgb;
  t.r=textureLod(light,p+shift*.78,.35).r;
  t.b=textureLod(light,p-shift,.35).b;
  q+=t;
 }
 return q/float(count);
}

void main(){
 vec2 p=uv-.5;
 float r2=dot(p,p*(wh.y>wh.x?vec2(1.74,2.32):vec2(2.48,1.48)));
 vec2 shift=p*(.00017+.00079*r2);
 vec3 base=textureLod(light,uv,0.).rgb;
 base.r=textureLod(light,uv+shift*.78,0.).r;
 base.b=textureLod(light,uv-shift,0.).b;
 float m=log2(wh.x/(1920.*mix(1.,gateRatio16,.74)));
 vec3 tiny=blur(uv,1.12+m);
 vec3 near=blur(uv,2.55+m);
 vec3 bloom=near*.22+blur(uv,3.9+m)*.26+blur(uv,5.45+m)*.235+blur(uv,7.08+m)*.225+blur(uv,8.26+m)*.06;
 vec3 streak=vec3(0.);
 for(int j=1;j<16;j++){
  float f=float(j)/15.;
  vec2 stepUV=vec2(f*f*.18,0.);
  float lod=1.17+f*3.92+m;
  streak+=(max(textureLod(light,uv+stepUV,lod).rgb-1.35,0.)+max(textureLod(light,uv-stepUV,lod).rgb-1.35,0.))*(1.-f)/14.;
 }

 // Brief lens breathing under the first pressure shock and its weaker reflection.
 float impact=exp(-pow(abs((seconds-.524)*13.),2.))+.43*exp(-pow(abs((seconds-1.235)*10.),2.));
 // Cycle coverage vs. one depth sample per pixel. Reject only dark, isolated pinholes at the rim.
 if(ascent==0&&seconds>10.67){
  vec2 d=vec2(.844,.846)/wh;
  vec3 r=textureLod(light,uv+vec2(d.x,0.),0.).rgb;
  vec3 l=textureLod(light,uv-vec2(d.x,0.),0.).rgb;
  vec3 u=textureLod(light,uv+vec2(0.,d.y),0.).rgb;
  vec3 v=textureLod(light,uv-vec2(0.,d.y),0.).rgb;
  vec3 low=min(min(r,l),min(u,v));
  float hole=smoothstep(.002,.021,dot(low-base,vec3(.249,.66,.091)));
  float r11=smoothstep(10.67,11.32,seconds);
  base=mix(base,.22*(r+l+u+v)+.12*base,r11*(.14+hole*.67));
 }
 if(downlink==0){
  base=exposure(base,p,m);
  if(ascent==0){
   // Grazing rails against Earth and sparks seen through a moving strut
   // need coverage filtering even before the station comes into view.
   float a=transition15(uv);
   if(a>.004){
    vec3 q=emulsion15(uv,shift,a);
    vec3 wl=vec3(.31,.595,.095);
    float gap=dot(abs(base-q),wl)/max(.023,dot(base+q,wl));
    float mix15=.68*a+.79*smoothstep(.088,.41,gap)*smoothstep(.0,.371,a);
    base=mix(base,q,min(.972,mix15)*mix(.693,1.,smoothstep(10.31,11.1,seconds)));
   }
  }
 }
 vec3 c=mix(base,tiny,ascent==1?.116+.255*impact:.078);
 if(ascent==1)c=mix(c,near,.102*impact);
 else{
  // Scatter at the dirty edge of the lens during the four near passes.
  float q=exp(-pow(abs(seconds-12.96)*5.4,2.))+exp(-pow(abs(seconds-15.47)*5.,2.))+exp(-pow(abs(seconds-17.02)*6.3,2.))+exp(-pow(abs(seconds-18.78)*7.1,2.));
  if(q>.001){
   float side=seconds<14.||seconds>16.2&&seconds<18.1?1.:-1.;
   float field=smoothstep(-.07,.33,p.x*side);
   c=mix(c,tiny,q*field*.76);
   c=mix(c,near,q*field*.12);
  }
  float pan=smoothstep(16.,18.56,seconds);
  c=mix(c,textureLod(light,uv,max(.0,.87+m)).rgb,pan*.225);
 }


 c+=(ascent==1?bloom*.081:max(vec3(0.),bloom-.024)*.058)*vec3(1.025,.96,.935)+streak*vec3(.019,.021,.023);
 c+=vec3(.029,.011,.005)*max(vec3(0.),near-1.54);
 // Narrow lamp halation precedes the wider flare. Let amber and red indicators read in shadow.
 float ember=smoothstep(.52,1.8,base.r-base.b*1.5);
 float bulb=smoothstep(1.,2.8,max(base.b,base.r));
 c+=vec3(.188,.077,.032)*max(tiny-vec3(.67,.91,1.),vec3(0.));
 c+=.086*max(near-vec3(.71,.93,1.27),vec3(0.));
 c*=1.-(ascent==1?.49:.55)*r2;
 if(ascent==0){
  // Mild squeeze of the iris on the flare, followed by recovery.
  float flare=exp(-pow(abs((seconds-2.545)*12.),2.));
  float recover=exp(-pow(abs((seconds-2.694)*5.),2.));
  c+=max(bloom-vec3(.037,.056,.089),vec3(0.))*vec3(.112,.063,.032);
  c+=.009*streak*vec3(1.,.621,.41);
  c*=1.+.074*flare-.164*recover;
  float surge=exp(-pow(abs((seconds-5.82)*5.),2.))+.43*exp(-pow(abs((seconds-7.33)*6.),2.));
  float flash7=exp(-pow(abs((seconds-10.81)*4.),2.));
  c*=1.-.13*surge-.135*flash7;
  c+=vec3(.067,.039,.026)*max(bloom-.031,0.)*smoothstep(5.3,7.,seconds);
 
 }
 c*=mix(ascent==1?.625:.772,1.07,clamp(ember*.59+bulb*.67,0.,1.));
 // A very small amount of silver retention in the middle of the characteristic curve.
 vec3 surround=blur(uv,4.06+m);
 float surroundY=dot(surround,vec3(.26,.64,.10));
 float sceneY=dot(base,vec3(.26,.64,.10));
 float micro=log2((sceneY+.054)/(surroundY+.054));
 c*=exp2(.118*clamp(micro,-1.44,1.12));
 float iris=1.;
 if(ascent==1){
  // Flash, brief gain correction behind the shock front, then adapt to the open sky.
  iris=1.19+.16*exp(-pow(abs((seconds-.404)/.18),2.))-.23*smoothstep(.46,.86,seconds)-.2*smoothstep(3.68,4.9,seconds);
 }
 if(downlink>0)iris*=ascent==1?.925:.89;
 c*=iris*(ascent==1?vec3(.495,.49,.48):vec3(.482,.474,.471));
 c=max(c,0.);
 float y=dot(c,vec3(.26,.644,.096));
 // Retain filtered warmth in highlights, separately from the cool silver midrange.
 float sat=mix(ascent==1?.77:.734,ascent==1?.986:.927,smoothstep(.075,.46,y));
 c=mix(vec3(y),c,sat);
 c=mix(c,c*(ascent==1?vec3(.781,.952,1.10):vec3(.801,.985,1.128)),1.-smoothstep(.009,.195,y));
 if(ascent==0)c*=vec3(.98,1.027,1.001);
 vec3 mapped=shoulder(max(c,0.));
 float l=dot(mapped,vec3(.25,.65,.1));
 vec3 v;
 vec2 px=gl_FragCoord.xy+fract(seconds*3.11)*2351.;
 float stage=ascent==1?0.:smoothstep(7.3,9.,seconds);
 if(ascent==1){
  mapped+=vec3(.00169,.00271,.00471)*pow(1.-l,4.);
  v=pow(mapped,vec3(.456));
  v=mix(v,smoothstep(vec3(.06),vec3(.913),v),.153);
  v=clamp(v*1.024-.0234,0.,1.);
  v=vec3(.011,.017,.025)+v*vec3(.961,.953,.943);
 }else{
  // Film toe. Subtle cool bias does not lift black levels in unlit areas.
  vec3 toe=vec3(.000046,.000108,.000214)*pow(max(0.,1.-l),3.);
  v=pow(max(mapped+toe,0.),vec3(.461));
  v=mix(v,smoothstep(vec3(.035),vec3(.923),v),.096);
  v=vec3(.0058,.0081,.0119)+v*vec3(.981,.977,.968);
  v=clamp(v,0.,1.);
 }
 float grain=random(px)+random(px+78.65)-1.;
 v+=grain*(ascent==1?.0114+.0145*sqrt(l):.0078+.0162*sqrt(l)+stage*.0018);
 rgba=vec4(clamp(v,vec3(.0),vec3(1.)),1.);
}

