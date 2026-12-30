"""ring_light.py against answers worked out by hand. From the repo folder: python -m unittest discover tests"""
import math,sys,unittest; from pathlib import Path; import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import cadforge.ring_light as L
R=L.Ring(up=2.5)
def quad(a,b,c,d): return np.array([[a,b,c],[a,c,d]],float)
def floor(z,h): return quad((-h,-h,z),(h,-h,z),(h,h,z),(-h,h,z))
EYE,LOOK,UPV=np.array([0,0,19.]),np.array([0,0.001,0.]),np.array([0,1.,0])
def draw(T,n=24,gl=False,c=.8,ring=R): N,g=L.faces(T); return L.shade(T,np.full((len(T),3),c),L.paint(np.full(len(T),gl)),N,g,L.lamps(T,N,g,EYE,LOOK,UPV,ring._replace(count=n)),EYE,LOOK,20.,81,81)
class Light(unittest.TestCase):
    def test_brightness_on_a_flat_floor(self):
        got=(draw(floor(0,30))-draw(floor(0,30),c=.4))[40,40,0];      # the difference of two paints leaves out the sheen, which does not depend on the colour
        t=np.linspace(0,2*math.pi,721)[:-1]; E=0                # sum over the ring by hand, straight above the floor
        for r in np.linspace(R.inner,R.outer,101)[:-1]+(R.outer-R.inner)/200:
            d2=(r*np.cos(t))**2+(r*np.sin(t)+R.up)**2+19**2; E+=(19**2/d2**2).mean()*2*math.pi*r*(R.outer-R.inner)/100
        al=L.lin(np.array(.8))-L.lin(np.array(.4)); want=al/math.pi*E*R.glow[0]+al*R.room[0]; self.assertAlmostEqual(got/want,1,delta=.01)
    def test_a_plate_throws_a_shadow_and_only_there(self):
        open_=draw(floor(0,30),8); im=draw(np.concatenate([floor(0,30),floor(3,1.5)]),8); d=im[...,0]/open_[...,0]; self.assertGreater(d[40,40],1.1); self.assertLess(d[53:60,33:48].min(),.9); self.assertGreater(d[5,5],.97)
    def test_every_pixel_is_filled(self):
        T=floor(0,30); N,g=L.faces(T); F,P=L.fill(T,N,g,EYE,LOOK,20.,81,81); self.assertTrue((F>=0).all()); self.assertLess(abs(P[...,2]).max(),1e-6)
    def test_only_glossy_paint_mirrors_the_ring(self):
        a,b=draw(floor(0,30),4),draw(floor(0,30),4,True); self.assertGreater((b-a).max(),.3); self.assertLess((b-a)[40,40].max(),.2)
    def test_a_face_that_runs_behind_the_eye_is_still_drawn(self):
        eye,look=np.array([0,-10.,3]),np.array([0,0,3.]); small=np.concatenate([quad((x,y,0),(x+20,y,0),(x+20,y+20,0),(x,y+20,0)) for x in range(-60,60,20) for y in range(-60,60,20)]); got=[]
        for T in(floor(0,60),floor(0,60)[:,[1,2,0]],small): N,g=L.faces(T); F,P=L.fill(T,N,g,eye,look,20.,81,81); got.append(F>=0); self.assertLess(abs(P[F>=0][:,2]).max(),1e-6)
        self.assertGreater(got[0].mean(),.3); self.assertTrue((got[0]==got[1]).all()); self.assertTrue((got[0]==got[2]).all())
    def test_the_settings_reach_the_picture(self):
        T=floor(0,30); a=draw(T,4); b=draw(T,4,ring=R._replace(glow=(44.,22.,22.),room=(0,0,0))); c=draw(T,4,ring=R._replace(room=(0,0,0))); self.assertAlmostEqual((b/c)[40,40,0],2,places=6); self.assertAlmostEqual((b/c)[40,40,1],1,places=6); self.assertTrue((a>c).all())
    def test_picture_does_the_same_in_one_call(self):
        T=floor(0,30); one=L.picture(T,np.full((2,3),.8),EYE,LOOK,UPV,20.,81,81,ring=R._replace(count=4)); self.assertLess(abs(one-draw(T,4)).max(),1e-4)
    def test_soft_corners_point_out_of_a_ball_and_a_box_stays_sharp(self):
        a,b=np.linspace(0,np.pi,13),np.linspace(0,2*np.pi,25); p=np.stack([np.sin(a)[:,None]*np.cos(b),np.sin(a)[:,None]*np.sin(b),np.cos(a)[:,None]*np.ones(25)],-1); A,B,C,D=p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]
        T=np.concatenate([np.stack([A,B,C],2).reshape(-1,3,3),np.stack([A,C,D],2).reshape(-1,3,3)]); T=T[L.faces(T)[1]]; self.assertGreater((L.soften(T)*T).sum(2).min(),.99); self.assertLess((np.repeat(L.faces(T)[0][:,None],3,1)*T).sum(2).min(),.99)
        e=np.concatenate([floor(0,1),quad((-1,-1,-2),(1,-1,-2),(1,-1,0),(-1,-1,0))]); self.assertLess(abs(L.soften(e)-L.faces(e)[0][:,None]).max(),1e-9)
    def test_soft_changes_nothing_on_a_flat_floor_and_smooths_a_fold(self):
        def two(T,soft): N,g=L.faces(T); return L.shade(T,np.full((len(T),3),.8),L.paint(np.zeros(len(T),bool)),N,g,L.lamps(T,N,g,EYE,LOOK,UPV,R._replace(count=4)),EYE,LOOK,20.,81,81,soft=L.soften(T) if soft else None)
        self.assertLess(abs(two(floor(0,30),True)-two(floor(0,30),False)).max(),1e-9)
        fold=np.concatenate([quad((-9,-30,0),(0,-30,0),(0,30,0),(-9,30,0)),quad((0,-30,0),(9,-30,-6),(9,30,-6),(0,30,0))]); jump=lambda im: abs(np.diff(im[30,30:51,0])).max(); self.assertLess(jump(two(fold,True)),.5*jump(two(fold,False)))
if __name__=='__main__': unittest.main()
