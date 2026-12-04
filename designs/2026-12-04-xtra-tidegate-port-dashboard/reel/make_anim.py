# Builds the photo animation assets (container hoist sprite, clean plate, water ripple loop, crane light points)
import numpy as np, cv2, json
from PIL import Image
from scipy import ndimage
P=np.array(Image.open('photo@2x.jpg').convert('RGB')).astype(np.float32)
H,W,_=P.shape
# --- container + spreader sprite (2x coords)
poly=np.array([(1939,742),(1943,727),(1985,721),(1985,689),(2043,689),(2043,721),(2089,725),(2094,745),(2094,823),(1939,823)],np.int32)
m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[poly],255)
mf=cv2.GaussianBlur(m,(0,0),0.9)
x0,y0,x1,y1=1928,676,2104,832
spr=np.dstack([P[y0:y1,x0:x1],mf[y0:y1,x0:x1]]).astype(np.uint8)
Image.fromarray(spr,'RGBA').save('anim/container.png')
# --- clean plate: stretch cable/sky rows 600..686 down over the container area
px0,py0,px1,py1=1928,600,2104,840
src=P[600:687,px0:px1]
plate=cv2.resize(src,(px1-px0,py1-py0),interpolation=cv2.INTER_LINEAR)
md=cv2.dilate(m,np.ones((7,7),np.uint8));md=cv2.GaussianBlur(md,(0,0),1.5)
pa=md[py0:py1,px0:px1].copy(); pa[:686-py0]=0  # only replace inside/under the container
Image.fromarray(np.dstack([plate,pa]).astype(np.uint8),'RGBA').save('anim/plate.png')
# --- water ripple loop
wy0=1496; N=48; band=P[wy0:,:]; h=band.shape[0]
yy=np.arange(h)[:,None]; xx=np.arange(W)[None,:].astype(np.float32)
f=yy/h; A=(0.5+2.6*f); lam=(5+20*f)
for k in range(N):
  ph=2*np.pi*k/N
  dx=A*np.sin(2*np.pi*yy/lam+ph)+0.4*A*np.sin(2*np.pi*yy/(lam*2.7)-2*ph+1.3)
  mapx=(xx-dx).astype(np.float32); mapy=np.repeat(yy.astype(np.float32),W,1)
  out=cv2.remap(band,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
  Image.fromarray(out.astype(np.uint8)).save(f'anim/water/{k:02d}.jpg',quality=90)
# --- crane light points (bright small blobs above the water)
L=P.mean(2); sat=P.max(2)-P.min(2)
b=(L>238)&(np.arange(H)[:,None]<1480)&(np.arange(W)[None,:]>860)
lab,n=ndimage.label(b); pts=[]
for i,sl in enumerate(ndimage.find_objects(lab),1):
  ys,xs=sl; sz=(ys.stop-ys.start)*(xs.stop-xs.start)
  if 2<=sz<=900: pts.append([(xs.start+xs.stop)/4,(ys.start+ys.stop)/4,min(28,4+np.sqrt(sz)*1.6)])
pts.sort(key=lambda p:-p[2]); pts=pts[:60]
json.dump({'water_y':wy0/2,'water_frames':N,'container':[x0/2,y0/2,(x1-x0)/2,(y1-y0)/2],'plate':[px0/2,py0/2,(px1-px0)/2,(py1-py0)/2],'lights':pts},open('anim/anim.json','w'),indent=1)
print(len(pts),'lights')
