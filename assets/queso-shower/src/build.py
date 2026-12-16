"""Build the Queso Shower identity as clean vector files.

Everything is constructed from circles, rectangles and one shared drip, with
true boolean geometry (skia-pathops), so every version is a set of filled
paths with no strokes, masks, effects or live text:

  symbol      the mirror ball under a queso shower, in shades
  symbol-sm   the same mark redrawn for 48 px and below (fewer, heavier parts)
  wordmark    QUESO SHOWER in Unbounded Black, outlined, with a queso drip for the Q's tail
  lockups     horizontal and stacked
  drip edge   the queso shower as a border, for the SoundCloud header, flyers and stories

Each mark is described once, as layers painted in order. The one-colour
versions are worked out from those layers, so they can't drift from the
colour version: ink = every dark layer minus the light layers painted over
it; reversed (white) = the light areas left over.

usage: python3 build.py <Unbounded[wght].ttf> <outdir>
Writes SVGs to <outdir>/svg and geometry.json (for the brand sheet).
"""
import json, math, os, sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from pathops import LineCap, LineJoin, Path, PathOp, op

# ---------------------------------------------------------------- palette
INK = '#1b0d2a'       # outline, shades, wordmark
QUESO = '#ffc53d'     # the cheese, primary colour
QUESO_LT = '#ffe27a'  # highlight on the cheese
MIRROR = '#cdc8ea'    # the mirror ball
SPARK = '#ffffff'     # a tile catching the light
GLOW = '#ff5fa2'      # LED eyes behind the shades, accent
NIGHT = '#2a0f4a'     # background
GRID = '#7f76b8'      # the mirror's tile lines (counts as dark in one-colour versions)
LIGHT = {QUESO, QUESO_LT, MIRROR, SPARK, GLOW}
K = 0.5522847498      # cubic handle length for a quarter circle

# ---------------------------------------------------------------- path helpers
def copy(p):
    q = Path(); p.draw(q.getPen()); return q

def U(*ps):
    out = Path()
    for p in ps:
        out = op(out, p, PathOp.UNION)
    return out

def D(a, *bs):
    for b in bs:
        a = op(a, b, PathOp.DIFFERENCE)
    return a

def I(a, b):
    return op(a, b, PathOp.INTERSECTION)

def circle(cx, cy, r):
    p = Path(); k = K * r
    p.moveTo(cx + r, cy)
    p.cubicTo(cx + r, cy + k, cx + k, cy + r, cx, cy + r)
    p.cubicTo(cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    p.cubicTo(cx - r, cy - k, cx - k, cy - r, cx, cy - r)
    p.cubicTo(cx + k, cy - r, cx + r, cy - k, cx + r, cy)
    p.close(); return p

def rect(x0, y0, x1, y1):
    p = Path(); p.moveTo(x0, y0); p.lineTo(x1, y0); p.lineTo(x1, y1); p.lineTo(x0, y1); p.close(); return p

def rrect(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0):
    """Rectangle with its own radius on each corner (y down)."""
    p = Path()
    p.moveTo(x0 + tl, y0); p.lineTo(x1 - tr, y0)
    if tr: p.cubicTo(x1 - tr + K * tr, y0, x1, y0 + tr - K * tr, x1, y0 + tr)
    p.lineTo(x1, y1 - br)
    if br: p.cubicTo(x1, y1 - br + K * br, x1 - br + K * br, y1, x1 - br, y1)
    p.lineTo(x0 + bl, y1)
    if bl: p.cubicTo(x0 + bl - K * bl, y1, x0, y1 - bl + K * bl, x0, y1 - bl)
    p.lineTo(x0, y0 + tl)
    if tl: p.cubicTo(x0, y0 + tl - K * tl, x0 + tl - K * tl, y0, x0 + tl, y0)
    p.close(); return p

def stroked(points, width, closed=False, curve=None):
    """A polyline (or one quadratic curve) turned into a filled outline with round ends."""
    p = Path(); p.moveTo(*points[0])
    if curve:
        p.quadTo(*curve, *points[1])
    else:
        for pt in points[1:]: p.lineTo(*pt)
    if closed: p.close()
    p.stroke(width, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4)
    p.convertConicsToQuads()
    return U(p)

def grow(p, d):
    """Offset a filled shape outward by d."""
    s = copy(p); s.stroke(2 * d, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); s.convertConicsToQuads()
    return U(p, s)

def shrink(p, d):
    s = copy(p); s.stroke(2 * d, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4); s.convertConicsToQuads()
    return D(p, s)

def teardrop(x, y, s):
    """A falling drop, round end down, tip up; (x, y) is the centre of the round end."""
    p = Path()
    p.moveTo(x, y - 1.75 * s)
    p.cubicTo(x + 0.25 * s, y - 1.2 * s, x + s, y - 0.75 * s, x + s, y)
    p.cubicTo(x + s, y + K * s, x + K * s, y + s, x, y + s)
    p.cubicTo(x - K * s, y + s, x - s, y + K * s, x - s, y)
    p.cubicTo(x - s, y - 0.75 * s, x - 0.25 * s, y - 1.2 * s, x, y - 1.75 * s)
    p.close(); return p

def drip(xc, y_end, w, edge, rb=None, f=None, clip=None):
    """The one drip used everywhere: a stem of width w hanging from an edge, a round bead
    at the end, and concave fillets where it leaves the edge. edge(x) gives the edge's y."""
    rb = rb or 0.62 * w
    f = f or 0.55 * w
    parts = [rect(xc - w / 2, edge(xc) - w, xc + w / 2, y_end), circle(xc, y_end, rb)]
    for side in (-1, 1):
        xo = xc + side * (w / 2 + f)              # centre of the fillet circle
        yj = edge(xo)                             # where the fillet meets the edge
        x0, x1 = sorted((xc + side * w / 2, xo))
        fil = D(rect(x0, yj - f, x1, yj + f), circle(xo, yj + f, f))
        parts.append(I(fil, clip) if clip else fil)   # near the rim, keep the fillet on the ball
    return U(*parts)

def svg_d(p):
    pen = SVGPathPen(None, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    p.draw(pen); return pen.getCommands()

def bounds(*ps):
    bs = [p.bounds for p in ps if p.bounds != (0, 0, 0, 0)]
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))

# ---------------------------------------------------------------- the symbol
R = 400.0                  # ball radius; every measure below is a fraction of it
TILT = math.radians(22)    # the ball leans its top toward you
CONSTRUCTION = {}          # measurements for the brand sheet's construction drawing

def project(lat, lon):
    """A point on the ball, tilted, in screen coordinates (y down)."""
    x, y, z = math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)
    y, z = y * math.cos(TILT) - z * math.sin(TILT), y * math.sin(TILT) + z * math.cos(TILT)
    return R * x, -R * y, z

def smooth(points, closed=False):
    """A smooth curve through points (Catmull-Rom as cubic Beziers)."""
    p = Path(); n = len(points); p.moveTo(*points[0])
    for i in range(n - 1):
        p0 = points[i - 1] if i > 0 else points[i]
        p1, p2 = points[i], points[i + 1]
        p3 = points[i + 2] if i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        p.cubicTo(*c1, *c2, *p2)
    return p


def symbol(small=False):
    """Layers of the mark, bottom to top, as (path, colour)."""
    L = R * (0.10 if small else 0.075)     # outline weight
    g = R * (0.06 if small else 0.034)     # inner line weight: grid and gaps
    t = R * 0.04                           # how thick the queso sits on top
    # The queso's lower edge: one big arc, low in the middle and high at the sides,
    # with a slow wave so it sags like something poured, not a shell.
    ec_r = 1.52 * R; ec_y = -0.12 * R - ec_r
    edge = lambda x: ec_y + math.sqrt(max(0.0, ec_r ** 2 - x ** 2)) + R * 0.032 * math.sin(x / R * 5.2 + 0.9)
    ball = circle(0, 0, R)
    above = smooth([(x, edge(x)) for x in [R * (i / 20 - 1.2) for i in range(49)]])
    above.lineTo(R * 1.2, -R * 2); above.lineTo(-R * 1.2, -R * 2); above.close()
    def lid(th):        # angle from the top; thickness t on top, none from about 60 degrees down
        r = R + t * max(0.0, (math.cos(th) - 0.45) / 0.55) ** 2
        return (r * math.sin(th), -r * math.cos(th))
    outer = smooth([lid(math.radians(a)) for a in range(-180, 181, 4)]); outer.close()
    cap = I(U(outer), U(above))           # flush with the ball at the sides: no lip
    if not small:
        CONSTRUCTION.update(edge_circle=(0, ec_y, ec_r), lid=t, line=L, grid=g, tilt=22, grid_step=18)
    w = R * (0.15 if small else 0.115)       # drip width
    # (x, where the bead ends). One runs down over the shades: the shower lands on him.
    # (x, where the bead ends): mixed lengths read as liquid. Each drip either stops well
    # clear of the shades or plainly runs over them, never just touching.
    spec = ([(-0.58, 0.40), (0.12, 0.30), (0.80, 0.56)] if small else
            [(-0.84, 0.02), (-0.58, 0.38), (-0.17, -0.03), (0.12, 0.30), (0.40, -0.06), (0.81, 0.58)])
    drips = [drip(R * x, R * y, w, edge, f=w * (0.32 if y < 0.05 else 0.55), clip=ball) for x, y in spec]
    if not small:
        CONSTRUCTION.update(drip_w=w, drips=[(R * x, R * y) for x, y in spec], shades=(R * 0.70, R * 0.16))
    queso = U(cap, *drips)

    # the hanger: a little silver cap and its string
    hang_cap = rrect(-R * 0.13, -R * 1.13, R * 0.13, -R * 0.94, R * 0.04, R * 0.04, 0, 0)
    string = stroked([(0, -R * 1.10), (0, -R * (1.38 if small else 1.46))], L * 0.8)

    # shades: a brow bar and two lenses, LED eyes glowing behind them
    yT, h = R * 0.16, R * (0.29 if small else 0.26)
    xi, xo = R * 0.05, R * 0.66
    def lens(s):                           # the outer bottom corner is the rounder one
        a, b = sorted((s * xi, s * xo))
        br, bl = (R * 0.16, R * 0.10) if s > 0 else (R * 0.10, R * 0.16)
        return rrect(a, yT, b, yT + h, 0, 0, br, bl)
    bar = rrect(-R * 0.70, yT - R * 0.035, R * 0.70, yT + R * 0.07, R * 0.03, R * 0.03, R * 0.03, R * 0.03)
    shades = U(bar, lens(-1), lens(1))
    ew = R * (0.07 if small else 0.055)
    eyes = U(*[stroked([(s * R * 0.45, yT + h * 0.52), (s * R * 0.27, yT + h * 0.52)], ew) for s in (-1, 1)])
    smirk = stroked([(-R * 0.15, R * 0.64), (R * 0.22, R * 0.59)], L * (1.15 if small else 1.0), curve=(R * 0.03, R * 0.76))
    face = U(shades, smirk)

    # the shower: one drop falling from the long drip
    drop = None if small else teardrop(R * 0.87, R * 1.06, R * 0.085)
    whole = U(ball, queso, hang_cap, *([drop] if drop else []))

    layers = [(U(grow(whole, L), string), INK), (ball, MIRROR)]
    if not small:
        def tile(la0, la1, lo0, lo1):
            pts = [project(math.radians(a), math.radians(o))[:2] for a, o in
                   [(la0, lo0), (la0, lo1), (la1, lo1), (la1, lo0)]]
            p = Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]; p.close(); return I(p, ball)
        # two tiles catch the light, upper left
        layers += [(tile(0, -18, -90, -72), SPARK), (tile(-18, -36, -72, -54), SPARK), (tile(-36, -54, 54, 72), SPARK)]
        lines = []
        for lat in range(54, -73, -18):
            pts = [project(math.radians(lat), math.radians(o)) for o in range(-100, 101, 2)]
            pts = [p[:2] for p in pts if p[2] > 0]
            if len(pts) > 1: lines.append(stroked(pts, g))     # some lines sit wholly on the back
        for lon in range(-72, 73, 18):
            pts = [project(math.radians(a), math.radians(lon)) for a in range(-90, 61, 2)]
            pts = [p[:2] for p in pts if p[2] > 0]
            if len(pts) > 1: lines.append(stroked(pts, g))
        layers.append((I(U(*lines), ball), GRID))
    # clear the grid away from the face so it reads as a face, not a cage
    # clear the grid well away from the face: it frames the face instead of caging it
    clear = U(grow(shades, g * 3.2), grow(smirk, g * 3.6),
              rrect(-R * 0.30, yT + h, R * 0.36, R * 0.70, 0, 0, R * 0.2, R * 0.2))
    layers += [(I(clear, ball), MIRROR), (shades, INK), (eyes, GLOW), (smirk, INK)]
    # the queso, outlined, over everything on the ball
    layers += [(I(grow(queso, g * 1.2), grow(ball, L)), INK), (queso, QUESO)]
    layers += [(grow(hang_cap, g * 1.2), INK), (hang_cap, MIRROR)]
    if not small:
        hl = I(D(circle(0, -t, R * 0.86), circle(R * 0.13, R * 0.13 - t, R * 0.86)), shrink(cap, R * 0.07))
        hl = I(hl, rect(-R * 2, -R * 2, R * 0.30, -R * 0.30))
        layers += [(hl, QUESO_LT), (grow(drop, L), INK), (drop, QUESO),
                   (circle(R * 0.84, R * 1.06, R * 0.026), QUESO_LT)]
        for (x, y) in spec:   # a glint on every bead
            layers.append((circle(R * x - R * 0.024, R * y - R * 0.024, R * 0.02), QUESO_LT))
    return layers


# ---------------------------------------------------------------- the wordmark
def wordmark(font_path):
    vf = TTFont(font_path)
    font = instantiateVariableFont(vf, {'wght': 900}, inplace=False)
    gs, order = font.getGlyphSet(), font.getGlyphOrder()
    cap_h = font['OS/2'].sCapHeight
    blob = hb.Blob.from_file_path(font_path)
    hbf = hb.Font(hb.Face(blob)); hbf.set_variations({'wght': 900})

    def glyph(name, dx):
        p = Path(); gs[name].draw(TransformPen(p.getPen(), (1, 0, 0, -1, dx, 0))); p = U(p)
        if name == 'E':   # Unbounded Black points the E's stem; a logo wants it straight
            x0, y0, _, y1 = p.bounds
            p = U(p, rect(x0, y0, x0 + 160, y1))
        return p

    def q_with_drip(dx):
        """Q = the O bowl with a queso drip where the tail would be."""
        o = glyph('O', dx)
        xc, w = dx + 690, 186
        def edge(x):   # the bowl's outer bottom edge at x (y down), by bisection
            lo, hi = 400.0, -120.0          # outside below, inside the bottom stroke
            for _ in range(40):
                mid = (lo + hi) / 2
                if o.contains((x, mid)): hi = mid
                else: lo = mid
            return (lo + hi) / 2
        return U(o, drip(xc, 272, w, edge, rb=110, f=84))

    PAIRS = {('U', 'E'): 46, ('W', 'E'): 10}     # optical spacing: opened where shapes crowd

    def line(text, track=6, space=250):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
        hb.shape(hbf, buf, {'kern': True, 'liga': False})
        x, parts, prev = 0, [], None
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = order[info.codepoint]
            x += PAIRS.get((prev, name.split('.')[0]), 0); prev = name.split('.')[0]
            if name == 'space':
                x += space; continue
            # heavy weights swap in an alternate Q (Q.BRACKET.varAlt01); replace any of them
            parts.append(q_with_drip(x + pos.x_offset) if name.split('.')[0] == 'Q' else glyph(name, x + pos.x_offset))
            x += pos.x_advance + track
        return U(*parts)

    return {'cap': cap_h, 'one': line('QUESO SHOWER'), 'queso': line('QUESO'), 'shower': line('SHOWER')}

# ---------------------------------------------------------------- the drip edge
def drip_edge(W=2480.0):
    """The queso shower as a border: a band poured along the top of a strip W wide, with
    drips from the symbol's recipe. Mixed lengths, nothing evenly spaced, two drops falling.
    Sized for the SoundCloud header (2480 x 520); it scales with W."""
    s = W / 2480
    w = 46 * s                                   # the symbol's drip width at R = 400
    L = 15 * s                                   # ink outline under the queso
    edge = lambda x: s * (60 + 18 * math.sin(x / W * 2 * math.pi * 1.7 + 0.9) + 6 * math.sin(x / W * 2 * math.pi * 4.3))
    pts = [(x, edge(x)) for x in [-120 * s + i * 40 * s for i in range(int((W + 240 * s) / (40 * s)) + 1)]]
    band = smooth(pts)
    band.lineTo(pts[-1][0], -200 * s); band.lineTo(pts[0][0], -200 * s); band.close()
    # (centre as a fraction of W, end of the drip in px at W = 2480, falling drop centre or None)
    spec = [(0.045, 142, None), (0.135, 248, None), (0.212, 106, None), (0.305, 192, None),
            (0.392, 116, None), (0.482, 346, 446), (0.566, 150, None), (0.652, 268, None),
            (0.722, 100, None), (0.806, 212, 298), (0.889, 128, None), (0.958, 230, None)]
    parts, beads, drops = [band], [], []
    for fx, y, d in spec:
        x, y = fx * W, y * s
        f = w * (0.32 if y - edge(x) < 1.6 * w else 0.55)
        parts.append(drip(x, y, w, edge, f=f))
        beads.append((x, y))
        if d:
            drops.append(teardrop(x, d * s, 0.62 * w))
    queso = U(*parts)
    rb = 0.62 * w
    glints = [circle(x - 0.34 * rb, y - 0.34 * rb, 0.28 * rb) for x, y in beads]
    layers = [(U(grow(queso, L), *[grow(d, L) for d in drops]), INK), (queso, QUESO)]
    layers += [(d, QUESO) for d in drops] + [(g, QUESO_LT) for g in glints]
    H = max(y for _, y in beads) + rb + 60 * s
    H = max(H, max(d * s for _, _, d in spec if d) + 0.62 * w + L + 24 * s)
    return layers, U(queso, *drops), W, math.ceil(H)


# ---------------------------------------------------------------- output
def place(p, sx, dx, dy):
    q = Path(); p.draw(TransformPen(q.getPen(), (sx, 0, 0, sx, dx, dy))); return q

def flatten(layers):
    """Ink-only and white-only versions from the painted layers."""
    ink = Path(); light = Path()
    for p, colour in layers:
        if colour in LIGHT:
            ink = D(ink, p); light = U(light, p)
        else:
            ink = U(ink, p); light = D(light, p)
    return ink, light

def svg(w, h, body, bg=None):
    rect_ = f'<rect width="{w:.0f}" height="{h:.0f}" fill="{bg}"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}">'
            f'{rect_}{body}</svg>\n')

def paths(items):
    return ''.join(f'<path d="{svg_d(p)}" fill="{c}"/>' for p, c in items if p.bounds != (0, 0, 0, 0))

def main(font_path, out):
    os.makedirs(os.path.join(out, 'svg'), exist_ok=True)
    geo = {'palette': dict(INK=INK, QUESO=QUESO, QUESO_LT=QUESO_LT, MIRROR=MIRROR, GLOW=GLOW, NIGHT=NIGHT)}

    def write(name, w, h, body, bg=None):
        with open(os.path.join(out, 'svg', name + '.svg'), 'w') as fh:
            fh.write(svg(w, h, body, bg))

    # symbols: centred in a square artboard with a margin of a quarter radius
    sym = {}
    for small in (False, True):
        layers = symbol(small)
        x0, y0, x1, y1 = bounds(layers[0][0])
        m = R * 0.25
        side = max(x1 - x0, y1 - y0) + 2 * m
        dx, dy = side / 2 - (x0 + x1) / 2, side / 2 - (y0 + y1) / 2
        moved = [(place(p, 1, dx, dy), c) for p, c in layers]
        ink, light = flatten(moved)
        key = 'symbol-sm' if small else 'symbol'
        sym[key] = dict(layers=moved, ink=ink, light=light, side=side, box=(x0 + dx, y0 + dy, x1 + dx, y1 + dy),
                        ball=(dx, dy))
        write(f'{key}-colour', side, side, paths(moved))
        write(f'{key}-ink', side, side, paths([(ink, INK)]))
        write(f'{key}-white', side, side, paths([(light, '#ffffff')]))
        write(f'{key}-queso', side, side, paths([(light, QUESO)]))
        geo[key] = dict(side=side, box=sym[key]['box'], ball=(dx, dy), R=R)

    wm = wordmark(font_path)
    cap = wm['cap']
    # wordmark, one line: artboard is cap height plus the drip, margin of half the cap height
    def wordmark_files(key, p, name):
        x0, y0, x1, y1 = bounds(p)
        m = cap * 0.5
        w, h = x1 - x0 + 2 * m, y1 - y0 + 2 * m
        q = place(p, 1, m - x0, m - y0)
        for tone, col in (('ink', INK), ('white', '#ffffff'), ('queso', QUESO)):
            write(f'{name}-{tone}', w, h, paths([(q, col)]))
        geo[name] = dict(w=w, h=h)
        return q
    wordmark_files('one', wm['one'], 'wordmark')

    # stacked wordmark: SHOWER under QUESO, centred, the Q's drip clear of SHOWER
    qx0, _, qx1, _ = bounds(wm['queso']); sx0, _, sx1, _ = bounds(wm['shower'])
    lead = cap * 1.66             # room for the Q's drip above SHOWER
    stack = U(place(wm['queso'], 1, -(qx0 + qx1) / 2, 0), place(wm['shower'], 1, -(sx0 + sx1) / 2, lead))
    wordmark_files('stack', stack, 'wordmark-stacked')

    # lockups. Sized and aligned on the ball, not the bounding box: the falling drop
    # would otherwise pull the symbol off centre.
    def lockup(name, word, horizontal):
        s = sym['symbol']; bx0, by0, bx1, by1 = s['box']; cx, cy = s['ball']
        scale = cap * (2.05 if horizontal else 2.4) / (2 * R)       # ball diameter in cap heights
        wx0, wy0, wx1, wy1 = bounds(word)
        if horizontal:
            gap = cap * 0.5
            sdx, sdy = -bx0 * scale, -cy * scale                   # ball centred on y = 0
            wdx, wdy = (bx1 - bx0) * scale + gap - wx0, cap / 2     # cap height centred on y = 0
        else:
            gap = cap * 0.45
            sdx, sdy = -cx * scale, -by1 * scale - gap              # symbol above, centred on x = 0
            wdx, wdy = -(wx0 + wx1) / 2, cap
        parts_c = [(place(p, scale, sdx, sdy), c) for p, c in s['layers']]
        ink_s, light_s = place(s['ink'], scale, sdx, sdy), place(s['light'], scale, sdx, sdy)
        w_ = place(word, 1, wdx, wdy)
        X0, Y0, X1, Y1 = bounds(parts_c[0][0], w_)
        m = cap * 0.5
        W, H = X1 - X0 + 2 * m, Y1 - Y0 + 2 * m
        mv = lambda p: place(p, 1, m - X0, m - Y0)
        variants = {
            'colour': [(mv(p), c) for p, c in parts_c] + [(mv(w_), INK)],
            'colour-dark': [(mv(p), c) for p, c in parts_c] + [(mv(w_), QUESO)],
            'ink': [(mv(ink_s), INK), (mv(w_), INK)],
            'white': [(mv(light_s), '#ffffff'), (mv(w_), '#ffffff')],
        }
        for tone, items in variants.items():
            write(f'{name}-{tone}', W, H, paths(items))
        geo[name] = dict(w=W, h=H)
    lockup('lockup-horizontal', wm['one'], True)
    lockup('lockup-stacked', stack, False)

    # the drip edge: a border for headers, flyers and story frames
    layers, flat, W, H = drip_edge()
    write('drip-edge-colour', W, H, paths(layers))
    write('drip-edge-queso', W, H, paths([(flat, QUESO)]))
    geo['drip-edge'] = dict(w=W, h=H)

    geo['cap'] = cap
    geo['construction'] = CONSTRUCTION
    with open(os.path.join(out, 'geometry.json'), 'w') as fh:
        json.dump(geo, fh, indent=1)
    for f in sorted(os.listdir(os.path.join(out, 'svg'))):
        print(f'{f:36s} {os.path.getsize(os.path.join(out, "svg", f)) / 1000:6.1f} kB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
