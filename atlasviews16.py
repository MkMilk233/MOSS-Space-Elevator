"""Calibrated camera plates for the engineering atlas. Orthographic widths in metres.
No film crops are used for these drawings. Placement marks use the saved camera projection.
"""
from pathlib import Path
import json,numpy as np
D=Path(__file__).resolve().parent
decals=[]
view={}
def add(key,which,target,direction,span,aspect,up=(0,0,1),roll=0.,lens=0.,ev=0.,tint='alloy',distance=0.,size=4096,frame=265):
 assert key not in view
 view[key]=dict(key=key,which=which,at=list(target),direction=list(direction),span=span,aspect=aspect,up=list(up),roll=roll,lens=lens,ev=ev,tint=tint,distance=distance,size=size,frame=frame)
# Passenger carriage, service apertures and thermal protection.
add('pan','car',(0,0,-.45),(.708,-1.,.595),67.4,1.56,ev=.24,size=5200)
add('underside','car',(0,0,-2.8),(.695,.96,-.64),66.8,1.51,ev=.29,size=4500)
add('face','car',(0,0,-1.992),(0,-1,0),50.,2.23,ev=.22,size=3600)
add('profile','car',(0,0,-1.992),(1,0,0),38.,1.75,ev=.22,size=3328)
add('plan','car',(0,0,.0),(0,0,1),50.,1.307,up=(0,1,0),size=4096)
add('bottom','car',(0,0,0),(0,0,-1),50.,1.307,up=(0,-1,0),size=3800)
add('explode','expanded',(0,0,-2.),(.537,-1,.49),86.,1.51,ev=.21,size=5376)
add('belly','car',(0,.15,-6.4),(.262,-.63,-1.),32.5,1.465,roll=1.,ev=.17,size=3200)
add('guide','car',(18.52,-13.74,1.),(.73,-1.,.63),17.75,1.12,ev=.21,size=3264)
add('d4','car',(22.6,11.62,-3.2),(1.,-.428,-.419),5.2,1.52,ev=.34,lens=51.,size=2688)
add('duct','car',(20.28,14.24,-5.23),(.605,-.77,-.91),11.91,1.16,ev=.42,size=3264)
add('valve','car',(16.78,-11.34,5.34),(-.43,-.847,.75),11.,1.412,ev=.29,size=3144)
add('seven','wreck',(0.,0.,-1.5),(-.575,-1.,-.53),67.8,1.48,ev=.37,size=4200)
# The two service types, the three separate load-bearing saddles, and final holding point.
add('junction','rim',(0.,0.,0.),(.533,-1.,.67),408.,1.465,ev=.28,size=4500)
add('rimtop','rim',(0.,0.,0.),(0,0,1.),388.,1.,up=(0,1,0),ev=.38,size=4752)
add('half','light',(0.,0.,0.),(.533,-1.,.52),419.,1.736,ev=.28,size=3584)
add('saddle','saddle',(158,0,0),(.825,-.532,.54),84.,1.065,ev=.36,size=3144)
add('drive','hold',(-127.,-107.,1807.),(.521,-1.,-.482),125.,1.54,ev=.32,frame=274,lens=42.,size=4224)
add('liner','hold',(-110.9,-98.7,1790.44),(.75,.575,-.374),10.55,1.28,ev=.53,frame=274,lens=48.,size=3016)
add('relay','hold',(-127.,.0,1801.5),(.915,-.669,-.42),42.,1.416,ev=.27,lens=45.,size=3328)
add('skid','rig',(-110.9,-98.7,1791.25),(1.1,1.,-.316),11.,1.057,ev=.55,frame=274,size=2988)
# Terminal. Centre of cable bundles is x = -127 in this set.
add('station','terminal',(-70.,0.,3407.),(.796,1.,.62),3125.,1.536,ev=.25,size=5424)
add('stationrise','terminal',(-70.,0.,3372.),(-.754,.794,-.467),3000.,1.51,ev=.25,size=5040)
add('stationtop','terminal',(-53.,0.,3372.),(0,0,1),2880.,1.06,up=(0,1,0),ev=.17,size=5040)
add('stationface','terminal',(-53.,0.,3450.),(0,1,0),2910.,1.565,ev=.22,size=4792)
add('hatch','terminal',(-684.,338.,3385.),(-.458,.852,.65),219.,1.58,lens=42.,ev=.38,size=3600)
add('mast','terminal',(-127.,.0,3958.),(-.697,.916,.349),855.,1.05,ev=.28,size=3200)
add('dock','terminal',(-328.,930.,3201.),(-.25,.796,-.517),388.,1.34,lens=45.,ev=.25,size=3152)
# Salvage craft, boost tower and scale references.
add('rescue','rescue',(0.,0.,0.),(-.585,-1.,.46),25.4,1.645,ev=.35,size=3576)
add('rescue2','rescue',(0.,0.,-.14),(.583,-1.,-.684),26.2,1.49,ev=.35,size=3328)
add('inspect','inspect',(0.,-.35,.53),(.58,-1.,.451),13.6,1.625,ev=.24,size=2772)
add('tug','tug',(0.,-.315,.74),(-.522,.97,.612),20.3,1.38,ev=.22,size=2772)
add('tower','launch',(0.,0.,65.),(.623,-.831,.339),340.,.738,ev=.29,size=3072)
add('pad','launch',(0.,0.,-18.),(.68,-1.,.624),172.,1.42,lens=43.,ev=.27,size=3984)
view={k:v for k,v in view.items()if k in ['d4', 'dock', 'drive', 'duct', 'explode', 'face', 'guide', 'half', 'hatch', 'inspect', 'junction', 'liner', 'mast', 'pan', 'plan', 'profile', 'rescue', 'rescue2', 'rimtop', 'seven', 'skid', 'station', 'stationface', 'tug']}
def order():return list(view)
