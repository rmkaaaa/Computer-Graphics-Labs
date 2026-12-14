import unittest
from math import radians, sin, cos

import numpy as np

from math3d import apply, around, determinant, identity, look_at, multiply, perspective, rodrigues, scaling, translation
from mesh import gear, letter, measures, topology
from render import camera, screen, clip_line, clip_polygon, paint, render


class LabTests(unittest.TestCase):
    def assertPoint(self, actual, expected):
        np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-8)

    def test_letter(self):
        v,f,edges,_ = letter()
        self.assertEqual(len(edges),24)
        self.assertEqual(topology(v,f),dict(v=16,e=42,f=28,euler=2,closed=True))
        self.assertAlmostEqual(measures([p[:3] for p in v],f)[1],40608)

    def test_seed_topology(self):
        counts = set()
        for seed in range(120):
            v,f,_,p = gear(seed,4)
            t = topology(v,f)
            counts.add((p['n'],p['m']))
            self.assertTrue(t['closed'],seed)
            self.assertEqual(t['euler'],0,seed)
            self.assertGreater(measures([a[:3] for a in v],f)[2],0,seed)
            size = len(v)//5
            angle = radians(p['twist'])
            x,y,z,_ = v[0]
            rear = (p['taper']*(x*cos(angle)-y*sin(angle)),
                    p['taper']*(x*sin(angle)+y*cos(angle)),p['height'],1)
            self.assertPoint(v[4*size],rear)
        self.assertEqual(len(counts),16)
        self.assertEqual(gear(19,8),gear(19,8))
        self.assertNotEqual(gear(19,8)[0],gear(20,8)[0])

    def test_axis_outside_origin(self):
        p1,p2 = (2,1,0),(2,1,3)
        m = around(p1,p2,90)
        self.assertPoint(apply(m,(*p1,1)),(*p1,1))
        self.assertPoint(apply(m,(*p2,1)),(*p2,1))
        self.assertPoint(apply(m,(3,1,1,1)),(2,2,1,1))

    def test_order_and_reflection(self):
        r = rodrigues((0,0,1),90)
        t = translation((30,0,0))
        self.assertPoint(apply(multiply(r,t),(1,0,0,1)),(0,31,0,1))
        self.assertPoint(apply(multiply(t,r),(1,0,0,1)),(30,1,0,1))
        v,f,_,_ = letter()
        m = scaling((-1,1,1))
        self.assertEqual(determinant(m),-1)
        _,a,vol = measures([p[:3] for p in v], f)
        _,a1,vol1 = measures([apply(m,p)[:3] for p in v],f)
        self.assertAlmostEqual(a,a1)
        self.assertAlmostEqual(vol,-vol1)
        args = (0,0,1,38,(-38,-100,-15),(-38,100,95),(20,120,200),220,160)
        plain = render(letter(),identity(),*args)
        mirror = render(letter(),m,*args)
        self.assertEqual(plain['drawn'],mirror['drawn'])
        self.assertGreater(plain['drawn'],0)

    def test_projection(self):
        view = look_at((0,0,10),(0,0,0))
        self.assertPoint(apply(view,(0,0,0,1)),(0,0,-10,1))
        pr = perspective(90,1,1,20)
        a,b = [apply(pr,(1,0,z,1)) for z in (-2,-4)]
        self.assertAlmostEqual(a[0]/a[3],.5)
        self.assertAlmostEqual(b[0]/b[3],.25)
        a,b = apply(pr,(0,0,-1,1)),apply(pr,(0,0,-20,1))
        self.assertAlmostEqual(a[2]/a[3],-1)
        self.assertAlmostEqual(b[2]/b[3],1)
        self.assertPoint(clip_line((-2,0,0,1),(0,0,0,1))[0],(-1,0,0,1))
        self.assertEqual(len(clip_polygon([(-2,0,0,1),(0,1,0,1),(0,-1,0,1)])),4)

    def test_depth_order(self):
        def draw(near_first):
            rgb = np.zeros((12,12,4),dtype=np.uint8)
            depth = np.full((12,12),np.inf)
            z_and_color = [(.7,(255,0,0,255)),(-.2,(0,255,0,255))]
            for z,color in reversed(z_and_color) if near_first else z_and_color:
                paint(rgb,depth,(1,1,z),(10,1,z),(1,10,z),color)
            self.assertAlmostEqual(depth[3,3],-.2)
            self.assertPoint(rgb[3,3],(0,255,0,255))
            self.assertTrue(np.isinf(depth[11,11]))
            return rgb
        np.testing.assert_array_equal(draw(True),draw(False))

    def test_hole_and_light(self):
        mesh = gear(19,1)
        kwargs = dict(yaw=0,pitch=0,zoom=1,fov=38,p1=(0,0,0),p2=(0,0,100),
                      light=(0,100,200),width=240,height=180)
        a = render(mesh,identity(),**kwargs)
        kwargs['light'] = (0,-150,-150)
        b = render(mesh,identity(),**kwargs)
        self.assertNotEqual(a['image'],b['image'])
        self.assertEqual(a['area'],b['area'])
        from base64 import b64decode
        from io import BytesIO
        from PIL import Image
        image = np.array(Image.open(BytesIO(b64decode(a['image']))))
        _,vp,_ = camera([p[:3] for p in mesh[0]],0,0,1,38,240/180)
        x,y = mesh[3]['offset']
        px,py,_ = screen(apply(vp,(x,y,0,1)),240,180)
        self.assertEqual(image[int(py),int(px),3],0)
        self.assertGreater(np.count_nonzero(image[:,:,3]),100)


if __name__=='__main__':
    unittest.main(verbosity=2)
