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
   float falloff=1.-.48*(1.-smoothstep(138.,634.,z));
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
