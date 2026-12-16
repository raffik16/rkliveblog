# quesoshower.com

The landing page: one self-contained `index.html` (logo, album art and a 30-second
preview of the album are inside it) and `og.jpg`, the image link previews show.

- The mascot hangs from the drip edge and swings under mirror-ball light.
- **The album in 30 seconds**: every hook, Friday 5:59 pm to Saturday 6:10 am. While
  it plays, the page's sky follows each song's time of day, the tracklist lights up,
  and the ball pulses to the kick.
- Links: SoundCloud, Instagram, TikTok, and Bookings (an Instagram DM).
- The album: cover, story and tracklist.
- Title, description, Open Graph and Twitter tags, a MusicGroup JSON-LD block that
  ties the socials to the site for search engines, and an SVG favicon.
- Works without the fonts or the audio, follows reduced motion, and is keyboard
  accessible.

| File | What it does |
|---|---|
| `template.html` | The page, with `{{PLACEHOLDERS}}` for what gets inlined. |
| `build.cjs` | Inlines the logo SVGs, the cover (720 px JPEG) and the preview (112 kbps MP3, under -1 dBTP), and renders `og.jpg` (1200 × 630). |

## Build

```sh
node build.cjs "<identity kit>" <album art PNGs> <medley dir> <out>
```

The identity kit comes from `../src/render.cjs`; the medley dir from
`../launch/medley_audio.py`. Changing a link means editing `template.html`, or
the built `index.html` directly: search for `soundcloud.com`, `instagram.com`,
`tiktok.com` or `ig.me`.
