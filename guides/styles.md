# Styles

Two free collections are downloaded to `VideoMaker/engine/`. Read them there, they are not copied into this skill.

| Collection | Look here | Good to know |
|---|---|---|
| lemo-opuscar | `engine/lemo-opuscar/styles/README.md` (index), then `styles/<folder>/STYLE.md` and its `demo/` | painted, paper, print, news, 3D and many more. Demos are wide (1920x1080): build the layout new for tall videos, never crop |
| explainer-video | `engine/explainer-video/styles/INDEX.md`, then `styles/<folder>/STYLE.md` | explainers, data, maps, science, products |

Gallery to show the user: https://lemomo-ai.github.io/lemo-opuscar/ and https://doorlessai.github.io/explainer-video/

## Choosing
1. What does this script need? A place and people → a living scene. How something works → a model or a drawing that comes apart. Numbers → one chart that changes. A journey → a map. A fact with a punch → big moving type.
2. Read the index of both, take the 3 best, read their STYLE.md. They must differ in what people see at first glance (for example cut paper, a 3D model town, big moving letters), not only in colour. One plain sentence each: what it looks like and why it fits.
3. Skip styles that need real footage, photos or an image generator, unless the user has them.
4. Start from `memory/style.md`: what they love, what they turned down before, what their `refs` look like. New video, new look, unless the user wants one fixed channel style. Then write that in `style.md` and offer that style first.

## Trying three styles
`vm style <video> 1 --2d` gives a small page in `styles/1/`. Replace its `film.js` with one scene called `'*'`, which is used for every line:
`film({ scenes: { '*': s => { … } } })`. Draw one strong moment of this video, the same moment in all three, so the user compares the look and not the content. It is a try-out: one good picture, about 40 to 80 lines of code. `vm styles <video> 1 2 3 --at 4.2` chooses the second. The user chose one: `vm page <video> --style 2` starts the film with it. Then give every line its own scene and take `'*'` out.

## Using a style
- Also read `engine/lemo-opuscar/DIRECTOR.md` and `TECHNIQUE.md` once per video: they explain directing and building for this engine.
- Take the look: colours, shapes, type, light, movement. Not the demo's story, text, characters, logos, photos, voice or music.
- People in a 2D style: `person.js` (`guides/people.md`), changed to fit this style's colours, lines and shapes. A stick-figure style: `kind: 'stick'`.
- Rebuild it on this skill's page (`stage.js`). Don't start from the demo's own page: timing, captions and checks belong to ours. Drawing code from a demo may be reused where its licence allows (`guides/credits.md`).
- Some styles are named after famous channels or brands. Describe the look in your own words, never put those names or characters in the video.
