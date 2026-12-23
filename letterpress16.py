"""Original two-character outline for the short."""
from PIL import Image,ImageDraw
def stroke(coords):
 return [(float(x),float(y))for x,y in (pair.split(',')for pair in coords.split())]
# 1000 units. Faceted terminals with narrow air between independent bars.
spr=[]
def pen(s,d=0):
 spr.append([(x+d+.092*(1000-y),y)for x,y in stroke(s)])
pen('179,75 314,75 253,271 185,398 37,398 121,245')
pen('245,189 443,189 443,296 195,296')
pen('607,189 910,189 910,268 880,296 607,296')
pen('44,447 430,447 397,553 44,553')
pen('599,447 960,447 960,553 565,553')
pen('461,35 586,35 586,398 542,553 442,711 280,865 88,970 27,866 210,765 341,640 418,523 461,395')
pen('590,581 681,696 790,786 972,874 904,975 718,885 580,768 516,684')
d=1082
def q(s):pen(s,d)
q('413,31 554,31 596,132 456,132')
q('117,152 950,152 950,229 918,254 239,254 239,565 209,784 137,971 25,924 91,750 117,557')
q('300,307 882,307 882,389 646,538 544,491 689,402 300,402')
q('435,451 638,540 641,559 479,559 375,511')
q('282,579 968,579 968,668 859,777 721,777 820,675 282,675')
q('562,695 687,695 687,887 603,963 365,963 322,852 544,852 562,835')
mx=2164;my=1000
ivory=(237,235,224)
def vector(target):
 text=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" role="img" aria-label="失序">'%(mx,my),'<g fill="#edebe0">']
 for path in spr:text.append(' <polygon points="'+' '.join('%.2f,%.2f'%t for t in path)+'"/>')
 text.append('</g></svg>')
 target.write_text('\n'.join(text),encoding='utf8')
def symbol(w):
 z=w/mx;s=4 if w<1900 else 2
 p=Image.new('L',(w*s,round(w*my/mx)*s));d=ImageDraw.Draw(p)
 for path in spr:d.polygon([(round(x*z*s),round(y*z*s))for x,y in path],fill=255)
 return p.resize((w,round(w*my/mx)),Image.Resampling.LANCZOS)
