# Queso Shower mascot and logo

A mirror ball in shades with queso poured over the top, dripping off it: the
Queso Shower. Everything is drawn in code in `mascot.html`, so it renders the
same every time (the random tile shades use a fixed seed).

| Query | What |
|---|---|
| `?kind=mark` | the mascot alone, transparent |
| `?kind=avatar&bg=dark` | profile picture: night background, circle-safe |
| `?kind=lockup` | mascot over the QUESO SHOWER wordmark (Unbounded 900, SIL Open Font License) |
| `&bg=dark` | adds the night background and confetti |
| `&face=a` | a softer face with eyes instead of shades |

Colours: queso `#ffc53d` (light `#ffe27a`, deep `#ff9f1c`), ink `#1b0d2a`,
night `#2a0f4a`, pink `#ff5fa2`.

## Render

```sh
node render.cjs <outdir>        # mascot.png (3000), mascot.svg, profile-picture.png (2000), logo.png (3000x3750), logo-dark.png
ffmpeg -i <outdir>/profile-picture.png -q:v 2 "Profile picture.jpg"
ffmpeg -i <outdir>/logo-dark.png -q:v 2 "Logo on dark.jpg"
```

The wordmark font loads from Google Fonts, so rendering the lockup needs the network.
