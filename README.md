# StyleRefresh

Working out a style for a new home, in two phases.

## Phase 1: rate rooms (in use)

`app/` is a single-page rating tool, published as a private Claude artifact
("StyleRefresh Room Plates", slug `37b94919-0560-4563-bf79-c8d3ce2199e0`).

- Three decks, with a switch between them on the Rate, Rated and Taste
  profile tabs. Living spaces: 148 photos across 18 styles (mid-century, dark
  academia, home library, cabin, Japandi, plant-filled, and so on), plates 1
  to 148. Bedrooms: 110 photos (mid-century, art over the bed, bright and
  airy, earthy, vintage, colorful, boho, blue, green, dark, cabin and so
  on), plates B1 to B110. Dining rooms: 97 photos (mid-century, art by the
  table, traditional, modern, colorful, dark, nooks, round tables and so
  on), plates D1 to D97. Photos are shown one at a time.
- Upvote or downvote each room, tag what you are reacting to, write a note,
  and click any piece in the photo to pin a comment on it ("want this" or
  "not for me").
- Votes, pins and notes are stored in the artifact's database under
  `ratings/<photo id>`, so Claude can read them directly. Without the
  database the page falls back to the browser's local storage and offers a
  "copy my feedback as text" button.

Files:

- `app/index.html` – the whole page (styles and script inline).
- `app/photos.js` – the photo manifest, in display order: file, size, style
  label, photographer and Unsplash page for each photo. Living-space photos
  come first (`p…` ids); bedroom photos follow (`b…` ids, `deck: "bedroom"`),
  then dining rooms (`d…` ids, `deck: "dining"`).
  Keep that order: plate numbers come from it.
- `app/photos/` – the photos, resized to 1100 px on the long edge.

To change the page, edit the files and republish them to the same artifact.

### Where the photos come from

The original idea was to pull from r/malelivingspace, but Reddit refuses
requests from the cloud environment this was built in. The photos are instead
free photos from Unsplash search results (never Unsplash+), used under the
Unsplash License. Each one is credited and linked in the page.

## Phase 2: design the room (draft 1 published)

The "Room draft" tab of the same artifact (`app/room.js`, `app/room.css`).

- Direction: "Daylight naturalist". Bright mid-century room; the warbler
  poster is the one dark object and the focal point. Based on the first 57
  votes: mid-century, cognac leather or moss sofas and orderly gallery walls
  were upvoted; dark, ornate, cabin and plant-heavy rooms were downvoted.
- A scaled front-view sketch of the sofa wall with numbered pieces, and
  switches for sofa (cognac leather / moss) and wall (warm white / pale sage).
- One card per piece with a Yes / Not sure / No verdict and a comment box,
  plus questions about the room. Answers are stored under `design/<key>`
  (`overall`, `choices`, `brief`, and one key per piece).
- Wall art: the poster plus three Cajal drawings from Wikimedia Commons
  (public domain): Purkinje cells of the pigeon cerebellum (1899), cells of
  the chick cerebellum (1905) and the hippocampus. The Commons scans are
  small; print-quality sources are still to find.
- `app/art/warblers-poster.jpg` is published with the artifact but kept out
  of this repository (see `.gitignore`), since it is a copyrighted print.
- A rendered view of the same wall, built in Blender (the `bpy` Python
  module, Cycles) from the sketch's dimensions.
  - `render/scene_real.py` is the current version. It places CC0 furniture
    models (leather sofa from ShareTextures; lounge chair, books, microscope,
    binoculars, vases and plants from Poly Haven) and uses photographed
    wood, plaster, linen and leather textures. The sofa's leather is
    retinted to cognac or moss, and the pillows are inflated with a short
    cloth simulation. The corner plant is a Monstera albo built in the
    script, with leaf textures painted by `render/monstera_tex.py`. `render/fetch_assets.py <assets> <art>` downloads
    everything it needs, about 500 MB, none of it committed. Then
    `python render/scene_real.py --assets <assets> --tex <art> --out room.png --sofa leather --wall sage`.
  - `--orbit-dir <folder>` also renders 25 views on a 96 degree arc around
    the room. `viewer/index.html` is a second artifact that shows them as a
    drag-to-rotate walkaround with a sofa switch and a wall switch. Frames
    go in `viewer/frames/` for cognac leather with the sage wall and in
    `viewer/frames-<sofa>-<wall>/` for the other three combinations; none
    are committed.
  - `render/scene.py` is the first version, with simple hand-built shapes
    and no downloads.
  - The art folder holds the poster, the three Cajal scans and seven
    stand-in photos (`ph1.jpg` to `ph7.jpg`). The four sofa and wall
    combinations are published as `app/render/<sofa>-<wall>.jpg`; they show
    the poster, so they are not committed.

### Bedroom draft 2

The Room drafts tab has a switch between the living room and the bedroom.
The first bedroom draft was drawn from the living-room votes. Draft 2
replaces it and is built from the 46 bedroom-deck ratings.

- Starting point: plates B12 and B20, two views of one room that was rated
  "the look of cohesiveness that this process should aspire to". White
  walls and white bedding; the color comes from a pair of paintings and the
  pillows that repeat them.
- Over the bed, two paintings by Granville Redmond from Wikimedia Commons
  (public domain): "California poppy field" (1915) and "Afternoon (Study)"
  (1917), as a matched pair of 24 x 20 inch prints in gilt frames. Over the
  dresser, Cajal's Purkinje cells of the pigeon cerebellum in a wide mat.
- Pillows in mustard and deep green, a pair of dark green dome lamps, a
  walnut nightstand on one side and a small round stone-topped table on the
  other, an ochre flat-woven rug, a white roller shade.
- Added from pins on other plates: a bench at the foot of the bed (B5), a
  cognac leather reading chair by the window (B3), a low walnut bookshelf
  under the window in the style of the B21 headboard, two plants (B19).
- Switches for the headboard (walnut panel / cream upholstered; a stand-in
  for one the owner already has) and a poppy-orange throw (on / off).
  Answers are stored under `design/bed-<key>`.
- The page shows a floor plan in place of the front-view sketch, since the
  pieces are on three walls.
- `render/scene_bedroom.py` renders it with the helpers, materials and light
  of `scene_real.py`. The furniture is built in the script and the bedding
  is draped with a cloth simulation; the reading chair, plants, vase, clock
  and books are Poly Haven models. Same arguments as `scene_real.py`, with
  `--headboard wood|cream --throw none|rust` in place of `--sofa`. Stills
  are published as `app/render/bed-<headboard>-<throw>.jpg` and walkaround
  frames go in `viewer/frames-bed2-<headboard>-<throw>/`; neither is
  committed.

### Dining room draft 2

Draft 1 was built from the living-room and bedroom votes. Draft 2 follows
the 97 dining-room votes (22 up, 75 down) and four pins, which asked for
wood, a sturdy rectangular table and low chairs with open backs:

- A solid walnut table on square legs with chairs along the two long
  sides, six low-backed walnut chairs with padded seats, a bare floor, a
  walnut sideboard, one large Cajal (the hippocampus) in an oak frame over
  it, one small Audubon plate leaning on it, a globe pendant, the green
  lamp and one tall plant. The round table, the rug and three of the four
  frames from draft 1 are gone.
- Switches for the table (long, 80 x 36 in, seats six / compact, 60 x 34
  in, seats four) and the chair seats (cream fabric / cognac leather).
  Answers are stored under `design/din-<key>`.
- `render/scene_dining.py` renders it with the helpers of `scene_real.py`
  and a few pieces from `scene_bedroom.py`. The table, chairs and sideboard
  are built in the script; the pendant, plants, bowl and fruit are Poly
  Haven models. Same arguments as `scene_real.py`, with
  `--table long|compact --seat cream|leather`. Stills are published as
  `app/render/din2-<table>-<seat>.jpg` and walkaround frames as
  `viewer/frames-din2-<table>-<seat>/`; neither is committed. Draft 1 of
  the scene is in the file's history.

### Pick pieces

A fifth tab that shows real furniture two at a time, by category (bed
frame, dresser, nightstand, bedroom chair, bedroom desk, sofa, coffee
table, living room chair, dining table, dining chairs, sideboard).

- `app/goods.js` lists 110 pieces, ten per category: name, store, product
  page, the price of the finish in the photo and the range across the
  finishes in stock, as each store listed them on 6 December 2026. The data
  comes from the public catalogue feeds of stores that publish one. Stores
  that refuse automated requests are left out.
- The product photos (`app/goods/`) are the stores' own. They are published
  privately with the artifact and are not committed.
- `app/duel.js` and `app/duel.css` are the view. Each round is saved to the
  artifact's database under `picks/<category>` as
  `{duels: [{a, b, w, t}], votes: {id: 1 | -1}, note, t}`, where `w` is the
  winning side, `tie` or `none`. A downvote takes a piece out of the
  running. The ranking is an Elo rating replayed over the rounds.

### Rooms rebuilt from the picks

All eleven categories were ranked, and the three rooms now hold the pieces
that came first to fifth. Each further round adds the
next-ranked piece of each category as one more option on the switches.

- `render/pieces.py` builds the 52 pieces. Eleven are the maker's own
  models: Blu Dot publishes a downloads pack with a `.3ds` file on each
  product page (New Standard 92 in sofa, Cursive desk, Open Plan small desk,
  Keeps dining table, Nook bed, Clad dresser, Swole coffee table, Shale
  credenza, Series 11 dresser, Clad nightstand, Open Plan coffee table). `render/tds.py` reads them, since this Blender build has no
  `.3ds` importer. The files are Blu Dot's, so they are not committed and
  `fetch_assets.py` does not fetch them: put them in `<assets>/bludot/`.
  The other 41 pieces are modelled from the stores' photos and listed
  sizes. They are likenesses.
- Each scene takes `--a 1..5 --b 1..5` in place of its old switches: the
  rank of the pieces to show.
  - Living room (`scene_real.py`): a is the sofa (New Standard / Kendra /
    Thuma Classic / Kano / Kirby), b is the lounge chair and coffee table
    (Eim and Iris / Addie and Beam / Thuma Classic lounge chair and Swole /
    Lala and Sino / Eim again and Open Plan). Walls are white.
  - Bedroom (`scene_bedroom.py`): a is the bed (Marcel / Thuma Classic /
    Nook / Lyra / Leif platform), b is everything else (Stadium dresser, Leif nightstands,
    Adalyn chair and Cursive desk / Marcel dresser, Avocado nightstands,
    Ridge chair and Open Plan desk / Clad dresser, Atten nightstands, Thuma
    Classic club chair and Kendall desk / Stanley dresser, Tromso
    nightstands, Lunet chair and Render desk / Series 11 dresser, Clad
    nightstands, Adalyn chair and Cursive desk again). A pair of nightstands
    replaces the nightstand and round table, the desk stands under the
    window where the bookshelf was, and the dresser moved past the foot of
    the bed. The Leif platform is wider than the mattress, so that bed
    stands 13 cm further from the dresser wall.
  - Dining room (`scene_dining.py`): a is the table (Keeps, 100 in / Danu,
    84 in / Adira, 87 in / Alpine, 63 in / Pillar, 80 in), b is the chairs
    and sideboard (Piper and Plank / Studio and Render / Malone and Shale /
    Dinah and Harlan / Nora and Emilia). Six chairs: three along each side, or two along each side and
    one at each end of the 63 in table.
- Stills are published as `app/render/pk-<liv|bed|din>-<a><b>.jpg` and
  walkaround frames as `viewer/frames-pk-<liv|bed|din>-<a><b>/`; neither is
  committed. `SHOTS` and `WALKS` in `app/room.js`, and `ready` in
  `viewer/index.html`, list what has been rendered and published. A
  combination that is not there yet shows the nearest one that is. The
  matched sets (11, 22, 33, 44, 55) are rendered first.
- On the Room drafts tab the cards for these pieces show the five products
  (photo, store, price, link) and say which are the maker's model and which
  are likenesses. The sections above describe the earlier drafts, whose
  scene code is in the history of these files.
- To add a round: add the builders to `pieces.py`, one more entry to each
  tuple of builders in the three scenes, one more value to the toggle maps,
  `goods` lists, plans and `nth(...)` lists in `app/room.js`, and to
  `opts`, `ready` and the plan in `viewer/index.html`. Three categories
  (bedroom chair, desk, living-room chair) were ranked only four deep, so
  from the fifth round on their setting shows the first-ranked piece again.

Next: the real room sizes. The 100 in table and the bedroom with a desk
both fill the assumed rooms.
