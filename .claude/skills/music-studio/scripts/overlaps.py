"""Vocal events that cover each other in a rendered song: spoken lines, sung lines and gang shouts.

usage: python3 -I overlaps.py "<render dir>"/*.cues.json [--slack 0.08] [--strict]

Every event is compared by when its voice is actually sounding: a spoken line's words (where forced alignment
put them), a sung line's syllables (from its melody), a gang shout's length. Two events collide when one's
sound runs more than `slack` seconds (default 0.08) into the other's. A sung line's last note may ring 0.35 s
longer (a held note under the next line's first word is how singers phrase). Not reported, because they're
meant:
  - events that start together (within 0.05 s): a duet line, a harmony, a double, a shout on the downbeat;
  - a gang shouting over a sung line, or over its own last shout (a chant), which is a stack (use --strict
    to see those too).
Old cue files without word or syllable times fall back to t to t + dur. A clean arrangement prints 0 overlaps
and exits 0.
"""
import json
import sys

HELD = 0.35            # seconds a sung line's last note may ring under the next event


def spans(c):
    """When an event's voice sounds: [(start, end, allowance)] in song seconds; the allowance is how much
    overlap that span may have without it counting (a sung line's last, held note)"""
    if c['kind'] == 'sung' and c.get('syl'):
        n = len(c['syl'])
        return [(a, b, HELD if i == n - 1 else 0.0) for i, (a, b) in enumerate(c['syl'])]
    if c['kind'] == 'line' and c.get('words'):
        ws = [(w['t'], w['e'], 0.0) for w in c['words'] if w['e'] > w['t']]
        if ws:
            return ws
    return [(c['t'], c['t'] + c['dur'], 0.0)]


def covered(a, b):
    """How far the sound of a runs into the sound of b, in seconds, less what a held last note may ring"""
    worst = 0.0
    for a0, a1, ha in spans(a):
        for b0, b1, hb in spans(b):
            worst = max(worst, min(a1, b1) - max(a0, b0) - ha - hb)
    return worst


def check(path, slack, strict):
    cues = json.load(open(path))['cues']
    ev = sorted((c for c in cues if c['kind'] in ('line', 'sung', 'gang') and 'dur' in c), key=lambda c: c['t'])
    bad = 0
    for i, a in enumerate(ev):
        end_a = max(e for _, e, _ in spans(a))
        for b in ev[i + 1:]:
            if b['t'] > end_a:
                break
            if abs(b['t'] - a['t']) < 0.05:
                continue
            if not strict and {a['kind'], b['kind']} in ({'gang', 'sung'}, {'gang'}):
                continue
            d = covered(a, b)
            if d > slack:
                bad += 1
                print(f"   {a['t']:7.2f} s {a.get('id', a['kind']):14} {a.get('text', '')[:28]:28} and {b['t']:7.2f} s "
                      f"{b.get('id', b['kind']):14} {b.get('text', '')[:28]:28} overlap by {d:.2f} s")
    print(f"{path.split('/')[-1]}: {len(ev)} vocal events, {bad} overlaps")
    return bad


if __name__ == '__main__':
    args = sys.argv[1:]
    slack, strict = 0.08, '--strict' in args
    args = [a for a in args if a != '--strict']
    if '--slack' in args:
        i = args.index('--slack')
        slack = float(args[i + 1])
        del args[i:i + 2]
    if not args:
        raise SystemExit(__doc__)
    total = sum(check(p, slack, strict) for p in args)
    sys.exit(1 if total else 0)
