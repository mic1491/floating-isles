# Removes the backdrop from the two new characters' concept art (used for the 3D texture atlas).
# run (in star-hop/): ComfyUI/.venv/bin/python blender/char_cutout.py   -> writes NAME_cut.png / NAME_white.png here
import numpy as np, cv2
from scipy import ndimage
from PIL import Image
POLY={'luya':[[(298,262),(318,185),(360,122),(432,84),(510,72),(580,82),(642,112),(700,172),(738,250),(746,330),(730,415),(690,452),(630,474),(606,430),(420,430),(392,478),(345,462),(298,398),(288,330)],
              [(640,100),(692,72),(756,80),(766,140),(814,166),(776,182),(754,224),(722,192),(700,150),(655,122)]],
      'ahui':[[(350,290),(366,232),(420,184),(480,155),(528,114),(568,80),(579,92),(598,104),(602,132),(594,178),(638,218),(664,272),(668,320),(656,368),(636,388),(384,388),(354,320)]]}
FLOOR={'luya':936,'ahui':957}
for name,polys in POLY.items():
    im=cv2.imread(f'art/characters/{name}_concept.png')
    a=im.astype(np.int16); mx=a.max(2); mn=a.min(2)
    pale=((mx-mn)<28)&(mn>150)
    mask=np.where(pale,cv2.GC_PR_BGD,cv2.GC_PR_FGD).astype(np.uint8)
    core=cv2.erode((~pale).astype(np.uint8),np.ones((7,7),np.uint8))
    mask[core>0]=cv2.GC_FGD
    mask[:50]=cv2.GC_BGD; mask[:,:180]=cv2.GC_BGD; mask[:,860:]=cv2.GC_BGD; mask[FLOOR[name]:]=cv2.GC_BGD
    P=np.zeros(mask.shape,np.uint8)
    for p in polys: cv2.fillPoly(P,[np.array(p)],1)
    mask[cv2.erode(P,np.ones((5,5),np.uint8))>0]=cv2.GC_FGD
    b=np.zeros((1,65)); f=np.zeros((1,65))
    cv2.grabCut(im,mask,None,b,f,6,cv2.GC_INIT_WITH_MASK)
    fg=((mask==1)|(mask==3)).astype(np.uint8)
    fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    lab,n=ndimage.label(fg); sizes=ndimage.sum(fg,lab,range(1,n+1)); fg=(lab==1+np.argmax(sizes)).astype(np.uint8)
    rgba=cv2.cvtColor(im,cv2.COLOR_BGR2BGRA); rgba[:,:,3]=fg*255; cv2.imwrite(f'{name}_cut.png',rgba)
    w=im.copy(); w[fg==0]=255; cv2.imwrite(f'{name}_white.png',w)
s=Image.new('RGB',(1600,800),(60,20,90))
for i,n in enumerate(('luya','ahui')):
    c=Image.open(f'{n}_cut.png').resize((800,800)); s.paste(c,(i*800,0),c)
s.save('cuts.jpg')
