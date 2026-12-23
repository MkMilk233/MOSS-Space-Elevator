// Solar System Scope night, clouds and specular maps. Equirectangular
// coordinates are evaluated on the analytic Earth. Keep the same meridian
// in both the nadir view and the final tilt through the limb.
uniform sampler2D earthAtlas15;
uniform vec4 orientation15;
uniform float gateRatio16;
vec2 globe15(vec3 nrm){
 float angle=radians(orientation15.x);
 float a=cos(angle),b=sin(angle);
 vec2 q=vec2(a*nrm.x-b*nrm.y,b*nrm.x+a*nrm.y);
 float s=length(q);
 float d=atan(s,nrm.z)*orientation15.z;
 vec3 e=vec3(q*(sin(d)/max(s,.00001)),cos(d));
 return vec2(.5+atan(e.x,e.z)*.15915494+orientation15.y/360.,.5-asin(clamp(e.y,-.99999,.99999))*.31830989);
}
vec3 coast15(vec3 ocean,vec3 nrm,float mu,float textureValue,float late){
 vec2 q=globe15(nrm);
 // Approximate the angular footprint near the horizon; never threshold
 // subpixel lights in screen space. The satellite pattern is already sparse.
 float texel=8192.*gateRatio16/wh.x;
 float mm=max(0.,log2(texel*(.042+.349*late)*(.72+.024/max(.012,mu))));
 vec3 rawGeo=textureLod(earthAtlas15,q,mm).rgb;
 float shore=1.-rawGeo.b;
 vec3 region=textureLod(earthAtlas15,q,2.28+mm*.6).rgb;
 float air=smoothstep(.001,.077,mu);
 vec3 z=nrm*411.;
 float ridges=fb(z*.458+cloudNoise(z*.104)*1.4);
 float oceanMist=fb(z*.618+1.57*cloudNoise(.78*z));
 float zone=smoothstep(-.24,.36,ridges+.7*oceanMist-.077);
 float shelf=smoothstep(.1,.87,region.b)*shore;
 float basin=(.69+.54*zone+.73*oceanMist);
 float daylight=.37+.43*smoothstep(-.022,.074,mu)+.137*zone;
 vec3 terrain=vec3(.017,.022,.031)*basin*shore*daylight;
 terrain+=vec3(.014,.027,.039)*shelf;
 float panel=smoothstep(.015,.127,textureValue);
 vec2 airUV=q+vec2(.1221,-.0316)+.00133*cloudNoise(z*.122).xy;
 vec3 weather=textureLod(earthAtlas15,airUV,mm+.133).rgb;
 vec3 winds=textureLod(earthAtlas15,airUV+vec2(.00081,-.00047),mm+.91).rgb;
 float cloud=clamp((.751*weather.g+.18*winds.g+.198*panel-.06)*(.909+.293*zone),0.,.949);
 float trans=exp(-1.96*cloud-.391*panel);
 vec3 airblue=vec3(.061,.113,.205)*(.82+.46*zone+.47*ridges);
 vec3 silver=vec3(.136,.19,.248)*clamp(weather.g-winds.g,-.11,.39);
 vec3 weather15=cloud*(airblue+silver)*(.92-.46*late);
 vec3 clean=ocean*(.66-.36*late)*vec3(.85,.914,.977)+(terrain+.0011)*trans+weather15;
 // Keep a few large insulated towns, black out parts of the power grid.
 float power=.29+.71*smoothstep(-.16,.073,fb(nrm*64.6+.4*cloudNoise(nrm*166.)));
 float blocks=fb(nrm*5134.)+.37*fb(nrm*12356.);
 float district=smoothstep(-.102,.22,blocks);
 float small=mix(.088+1.146*district,.91,late);
 // Resolve the cores of towns at nadir. Street density derives from a
 // planet-fixed sub-grid, tapered out once the footprint is sub-pixel.
 float near16=downlink>0 && ascent==0 ? 1. : 0.;
 float hot=rawGeo.r*small;
 if(near16>.0){
  vec3 point=nrm*32517.;
  float footprint=length(point)*.000066*(1560.*gateRatio16/wh.x);
  float source=fb(point*.343+cloudNoise(nrm*15540.)*.67);
  float borough=smoothstep(-.16,.246,source);
  float weave=mix(.23,1.13,borough)*mix(.64,1.18,district);
  hot=pow(max(0.,rawGeo.r),1.23)*mix(weave,.67,smoothstep(.92,2.75,footprint));
 }
 float spread=.628*textureLod(earthAtlas15,q,1.37+mm).r+.372*region.r;
 // Light emitted at street level shines through thinner cloud and leaves
 // a desaturated penumbra on the base of the cloud deck.
 vec3 amber=mix(vec3(1.,.437,.145),vec3(1.,.708,.338),smoothstep(-.14,.29,ridges+oceanMist));
 vec3 cities=(hot*2.89+spread*.56)*amber*trans+vec3(.44,.21,.081)*spread*(1.-trans);
 cities*=power*air*orientation15.w*(.375+2.217*late)*(1.-.23*near16);
 float night=1.-smoothstep(.18,.75,textureValue);
 return mix(ocean*.837,clean,smoothstep(.003,.057,mu))+cities*(.42+.58*night);
}
