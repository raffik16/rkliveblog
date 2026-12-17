"""Make every sung guide for Voice Changer v2: python3 -I guides.py [ids...]   (writes ../vocals/guides)"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from voices import Takes, VOCALS  # noqa: E402

# the sung ids that go to Voice Changer v2, with each song's beat and the vibrato. The village's women in
# Parmigiano's chorus (p1.chv) and Mimolette's deadpan robot (m5.*) are used as their guides: in a crowd of
# forty, and as a robot, a guide is the sound we want, and it costs nothing
STS = {'p1.v1': (138, 0.25), 'p1.ch': (138, 0.25), 'p1.v2': (138, 0.25), 'p1.v3': (138, 0.25),
       'r2.ch': (84, 0.3), 'r2.br': (84, 0.3),
       'e3.hook': (96, 0.15), 'e3.hookb': (96, 0.15),
       'b4.v1': (120, 0.12), 'b4.pre': (120, 0.12), 'b4.ch': (120, 0.12), 'b4.chm': (120, 0.12), 'b4.v2': (120, 0.12)}

if __name__ == '__main__':
    T = Takes()
    for id_ in sys.argv[1:] or STS:
        bpm, vib = STS[id_]
        t = time.time()
        meta = T.make_guides(id_, 60 / bpm, os.path.join(VOCALS, 'guides'), vib_depth=vib, tail=0.2, lead=0.18)
        print(f'{id_:9} {len(meta)} lines  {sum(m["seconds"] for m in meta):5.1f} s  pitch error (cents, median/p90 per line): '
              + ' '.join(f'{m["cents"]:.0f}/{m["cents90"]:.0f}' for m in meta) + f'   {time.time() - t:.0f} s', flush=True)
