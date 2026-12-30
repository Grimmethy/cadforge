"""Three balls on a floor, lit by a ring light: python examples/ring_light_demo.py OUT.png (numpy and Pillow)"""
import sys; from pathlib import Path; import numpy as np; from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); from cadforge.ring_light import Ring,picture,srgb
def ball(middle,r,n=48):
    a=np.linspace(0,np.pi,n+1); b=np.linspace(0,2*np.pi,2*n+1); p=np.stack([np.sin(a)[:,None]*np.cos(b),np.sin(a)[:,None]*np.sin(b),np.cos(a)[:,None]*np.ones(len(b))],-1)*r+middle; A,B,C,D=p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]
    return np.concatenate([np.stack([A,B,C],2).reshape(-1,3,3),np.stack([A,C,D],2).reshape(-1,3,3)])
f=40.; shapes=[(np.array([[[-f,-f,0],[f,-f,0],[f,f,0]],[[-f,-f,0],[f,f,0],[-f,f,0]]]),(.55,.55,.58),False),(ball([-4,0,1.5],1.5),(.85,.3,.2),False),(ball([0,1,1.5],1.5),(.2,.5,.85),True),(ball([4,0,1.5],1.5),(.95,.7,.15),True)]
T=np.concatenate([t for t,c,g in shapes]); col=np.concatenate([np.tile(c,(len(t),1)) for t,c,g in shapes]); gloss=np.concatenate([np.full(len(t),g) for t,c,g in shapes])
im=picture(T,col,lens=(0,-17,8),look=(0,0,1.2),half=22,W=1200,H=700,gloss=gloss,ring=Ring(up=2.5)); Image.fromarray((srgb(im*1.6)*255).astype('u1')).resize((600,350),Image.LANCZOS).save(sys.argv[1])
