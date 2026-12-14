import csv
from pathlib import Path
from statistics import median, quantiles

from math3d import identity
from mesh import gear
from render import render


def benchmark():
    path = Path(__file__).resolve().parent/'results'/'frames.csv'
    path.parent.mkdir(exist_ok=True)
    with path.open('w',newline='',encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        writer.writerow(['seed','layers','triangles','width','height','frames','median_ms','p95_ms'])
        for layers in (1,4,8,16):
            mesh = gear(19,layers)
            frames = []
            for i in range(25):
                frame = render(mesh,identity(),25+i*5,23,1,38,(-38,-100,-15),
                               (-38,100,95),(-130,150,230),640,400)
                if i:
                    frames.append(frame['ms'])
            mid = median(frames)
            p95 = quantiles(frames,n=20,method='inclusive')[18]
            writer.writerow([19,layers,len(mesh[1]),640,400,len(frames),round(mid,3),round(p95,3)])
            print(f'Слоёв {layers:2d} | граней {len(mesh[1]):3d} | медиана {mid:.2f} мс')
    print(path)


if __name__=='__main__':
    benchmark()
