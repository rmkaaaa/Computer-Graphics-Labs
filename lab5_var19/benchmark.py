import csv
from pathlib import Path
from statistics import median
from time import perf_counter
import numpy as np
from spatial import Quad, generate

OUT = Path(__file__).resolve().parent/'results'


def measure():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    OUT.mkdir(exist_ok=True)
    rows = []
    for extent in (4000,2000,1000):
        data = generate(500000,extent,19)
        for depth in (0,2,4,6,8):
            start = perf_counter()
            tree = Quad(data,extent,depth)
            build = perf_counter()-start
            times,counts = [],[]
            for i in range(31):
                x,y = 150*np.cos(i*.21),150*np.sin(i*.21)
                start = perf_counter()
                found = tree.visible((x-50,y-50,x+50,y+50))
                if i:
                    times.append((perf_counter()-start)*1000)
                    counts.append(len(found))
            rows.append((depth,500000/(2*extent)**2,build,median(times),median(counts)))
    with (OUT/'tree.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(('depth','segments_per_unit2','build_s','median_clip_ms','median_visible'))
        writer.writerows(rows)
    fig,axes = plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for density in sorted(set(r[1] for r in rows)):
        group = [r for r in rows if r[1]==density]
        axes[0].plot([r[0] for r in group],[r[3] for r in group],'.-',label=f'ρ = {density:.3f}')
    for depth in (0,2,4,6,8):
        group = [r for r in rows if r[0]==depth]
        axes[1].plot([r[1] for r in group],[r[3] for r in group],'.-',label=f'Глубина {depth}')
    for ax,label in zip(axes,('Глубина дерева','Плотность, отрезков / ед.²')):
        ax.set(xlabel=label,ylabel='Время отсечения, мс',yscale='log')
        ax.legend(fontsize=8)
        ax.grid(alpha=.25)
    fig.savefig(OUT/'tree.png',dpi=150)
    plt.close(fig)


if __name__=='__main__':
    measure()
