# Building the pictures (`page/film.js`)

The page draws second `t` whenever it is asked. So **everything comes from `s.t`**: no Math.random (use `rand(seed)`), no Date, no timers, no CSS animation, nothing remembered from the last frame.

## What a scene gets
One function per script line: `scenes: { l01: s => {…}, l02: s => {…} }`

| | |
|---|---|
| `s.t`, `s.u`, `s.k` | second of the film · seconds since the line began · 0..1 through the line |
| `s.at('word')`, `s.at('word', 2)` | the second the word is said (2 = the second time) |
| `s.since('word', .4)` | 0..1 in the 0.4 s after the word |
| `s.g`, `s.W`, `s.H` | the 2D drawing area and its size (in 3D: a layer on top) |
| `s.text(id, words, x, y, {size, color, maxWidth})` | text people must read: always use this, so the checks see it |
| `s.label(id, words, x0, y0, x1, y1, size)` | tells the checks about text drawn on a 3D object |
| helpers | `lerp seg easeOut easeInOut pop clamp rand` |

Several pictures in one line: `if (s.t < s.at('but')) {…} else {…}`. Start each new picture **on a spoken word**.

`sounds: ({ said, L }) => [{ t: said('l02', 'door'), sound: 'click', gain: 1 }]`
Names: whoosh pop click keystroke marker riser impact chime radar_ping paper data_tick glitch shutter stamp, and `silence` (with `dur`: the music stops). Use them for things we see happen.

`caption: { y, size, color, edge, on }` moves or restyles the captions (y = the baseline). Keep them away from faces and important objects.

## What makes it good
Directing (story, rhythm, camera, sound) is explained in the public guide `engine/lemo-opuscar/DIRECTOR.md`: read it before you write the scenes. The basics for this page:
- **Pictures, not slides.** A living place, person or object that changes. No text cards one after another.
- Something is always moving: wind, water, people, light.
- Vary the view: near, far, a detail, another side.
- Near things, the subject, a background: that gives depth. Light and colour fit the time of day and the mood.
- One clear thing to look at. Tall videos: keep the top 6 % and the bottom 18 % free of text, apps put buttons there.
- Charts are honest: right heights, source on screen in readable letters.

## 2D
Canvas drawing: gradients, layers, curves, shadows, grain. **People: use `person.js`, see `guides/people.md`**; animals and other creatures from a few clear shapes with joints that move. Move near layers faster than far ones.

## 3D (three.js)
- Build objects once in `setup`, only move them in the scenes. Hide what isn't used: every scene sets **everything** it needs, including `visible`.
- Round edges (`RoundedBoxGeometry`), groups inside groups for arms and legs, sharp text with a canvas texture (`sign()` in the starter).
- One sun with shadows, a sky light, fog, a full background in every direction the camera looks.
- Many equal parts: `InstancedMesh`. Things that never move: merge them (`BufferGeometryUtils`). It draws much faster.

## Look, fix, look again
`vm shots <video>` for all lines, `vm shots <video> --lines l03,l04` for some, `vm shots <video> 12.4 13.1` for exact moments. Open the pictures. Ask yourself:
Is it clear at once what I see? · Is a face, hand or object cut off or covered by the caption? · Does anything float, overlap or go through a wall? · Does it look empty or flat? · Is it different from the picture before? · Would I keep watching?
