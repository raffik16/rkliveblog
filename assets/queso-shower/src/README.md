# Queso Shower identity

A mirror ball caught in a queso shower, in shades, with a QUESO SHOWER
wordmark whose Q drips. Everything is built in code from circles, rectangles
and one drip recipe, so it redraws exactly and every version matches.

| File | What it does |
|---|---|
| `build.py` | Builds every logo file as clean vector paths (no strokes, masks or live text) with true boolean geometry. Writes `svg/*.svg` and `geometry.json`. |
| `brand.html` | The identity guide, the profile picture, the SoundCloud header and the app icons, drawn from those SVGs. `?dir=<build dir>&mode=sheet\|avatar\|header\|icon&size=` |
| `render.cjs` | Renders the deliverable: PNGs of every SVG, the profile picture, the SoundCloud header, app icons, favicons and the guide as a PDF. |

## Build

```sh
pip install fonttools uharfbuzz skia-pathops
# Unbounded variable font (SIL Open Font License), from github.com/google/fonts, ofl/unbounded
python3 build.py "Unbounded[wght].ttf" out
node render.cjs out "Queso Shower identity"
```

The guide loads Unbounded and Inter from Google Fonts, so rendering it needs
the network.

## The files

- `symbol-*`: the mark, in `colour`, `ink`, `white` and `queso` (one colour).
- `symbol-sm-*`: the mark redrawn for 48 px and below: no grid, no drop, three
  drips, heavier lines.
- `wordmark-*`, `wordmark-stacked-*`: the name in outlined Unbounded Black.
  The E stem is straightened, U–E is opened up and the Q's tail is a drip.
- `lockup-horizontal-*`, `lockup-stacked-*`: symbol and name, in colour (for
  light), `colour-dark` (for night), `ink` and `white`.
- `drip-edge-*`: the symbol's queso as a border, 2480 wide: the SoundCloud
  header, and the top of flyers and story frames.

Every logo file includes clear space of half the cap height on each side.

Colours: queso `#ffc53d`, ink `#1b0d2a`, night `#2a0f4a`, mirror `#cdc8ea`,
glow `#ff5fa2` (accent), queso light `#ffe27a` (inside the symbol only).
