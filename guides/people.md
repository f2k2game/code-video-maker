# A cartoon person (`person.js`, 2D films)

Every 2D page has `person.js` next to `film.js`. It draws a person who breathes, blinks, walks with planted feet and speaks with the voice. Use it for everyone in a 2D film: hand-made figures easily get loose arms and sliding feet. Everything you need is on this page, you don't have to read the file itself. An older page doesn't have the file: copy it from this skill's `starter/` folder, together with `stage.js`.

```js
import { person, stepTimes } from './person.js';
const MAYA = { skin: '#c98f68', hair: '#2b1b1e', hairStyle: 'bun', top: '#e2694a', legs: '#3b4668', seed: 3 };   // the same all film long

l01: s => { park(s);
  person(s, MAYA, { y: s.H * .82, h: 700, walk: { from: -150, to: 480, start: s.start, end: s.at('stops') }, mood: [['calm', 0], ['shocked', s.at('stops')]], talk: true });
}
```

## Who it is (`look`)
| | |
|---|---|
| Colours | `skin hair top legs shoes brows cheeks:false` |
| `hairStyle` | `short long bob bun ponytail curly spiky bald`, plus `beard: true` or a colour |
| Build | `head` .27 (.36-.42 = a child, .5 = very cute) · `wide` .2 · `thick` 1 (arms and legs) · `belly` 0-.12 |
| Clothes | `sleeves: 'long' / 'short' / 'none'` · `shorts: true` · `skirt: .5` (its length, .9 = to the feet) with `skirtColor` · `coat: '#fff'` · `stripes: '#fff'` · `glasses: true` · `hat: 'cap' / 'beanie' / 'top' / 'crown' / 'helmet'` with `hatColor` |
| Drawing style | no `line` = flat · `line: '#222'` with `lineWidth` .008 = comic outline · `eyes: 'dot' / 'big'` · `shade` 0-.2 · `kind: 'stick'` with `line` and `fill` (the head) = stick figure |
| Your own parts | `draw: { head: (g, R) => {}, body: (g, height, width) => {}, back: g => {} }`: a badge, an apron, wings. 0,0 is the middle of the head or chest |
| `seed` | another number for each person, otherwise they blink together |

**Make it fit the chosen style**, don't use the same look in every video: colours from the style's palette, outline or none, big or small heads. Paper, crayon, print: draw the person on the same texture as the place. People in one film share a drawing style and differ in shape, hair and colour.

## What it does (`act`)
| | |
|---|---|
| `x, y, h` | middle, floor, height in pixels. In a tall video a main person is 600-1100 high |
| `walk` | `{ from, to, start, end }` instead of `x`. It turns and swings its arms by itself and runs when it is fast (`run: true / false` decides). A calm walk covers about half its height each second |
| `face` | -1 left · 0 to us · 1 right |
| `pose` | `stand hips wave point pointUp give shrug cheer think hold phone explain headInHands` |
| `mood` | `calm happy laugh proud sad angry shocked scared worried sleepy thinking serious` |
| changes | a list with seconds: `pose: [['stand', 0], ['point', s.at('there')]]`. The same for `mood` |
| `pose: { far: [x, y] }` | the hand reaches for that place in the picture (`near` and `far`; near = the arm on our side when it is turned; facing us, near is the left one in the picture) |
| `talk: true` | the mouth says the words of this line. Only for the person who is speaking, not for a narrator we don't see |
| `lookAt: [x, y]` | the eyes go there |
| `hold: { far: (g, dir) => {} }` | draws a thing in the hand. 0,0 is the hand and 1 = the height of the person, so a cup is about .05 wide |
| `sit: 1` | sits (0 to 1 = sitting down). Draw the chair first, its seat .2 × `h` above the floor |
| `lift` · `lean` · `tilt` · `turn` · `back: true` | pixels in the air · body forward · head to the side · the whole body turned (falling, lying) · seen from behind |
| `shadow` | a colour, or `false` |

It gives back `{ x, hand: { near, far }, head, headR, seat, walking }`, for example for a speech bubble or something thrown. Sounds of steps: `stepTimes(walk, h).map(t => ({ t, sound: 'click', gain: .25 }))`.

## Good acting
- One clear action for each picture, on the spoken word. The feeling changes just **before** the person moves.
- Turn people to what they talk about or look at. Two people who talk face each other (`face: .6` and `-.6`), and the one who listens reacts.
- Never just standing there: let them hold, carry, reach for or walk to something. A pose lasts 1 to 3 seconds.
- Change the distance: whole body, then from the chest up (`h` 1800, with the floor below the picture), then a detail.
- Small people far away are smaller and higher up in the picture. They all stand on the same ground.
- `vm check` says when a caption covers a face: move the person or the caption.

3D films: this is a flat drawing on top of the 3D picture. Build people there from round shapes instead (`guides/pictures.md`).
