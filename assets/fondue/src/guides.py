"""Make every sung guide for Voice Changer v2: python3 -I guides.py [ids...]   (writes ../vocals/guides)"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from voices import Takes, VOCALS  # noqa: E402

# the sung ids that go to Voice Changer v2, with the song's tempo and the vibrato
STS = {'f1.hook': (98, 0.18), 'f1.yo': (98, 0.1)}

if __name__ == '__main__':
    T = Takes()
    for id_ in sys.argv[1:] or STS:
        bpm, vib = STS[id_]
        t = time.time()
        meta = T.make_guides(id_, 60 / bpm, os.path.join(VOCALS, 'guides'), vib_depth=vib, tail=0.2, lead=0.18)
        print(f'{id_:9} {len(meta)} lines  {sum(m["seconds"] for m in meta):5.1f} s  pitch error (cents, median/p90 per line): '
              + ' '.join(f'{m["cents"]:.0f}/{m["cents90"]:.0f}' for m in meta) + f'   {time.time() - t:.0f} s', flush=True)
