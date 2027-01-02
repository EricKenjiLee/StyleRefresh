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

### The dining room with a corner bench

Asked for on 1 January 2027: four L-shaped padded benches, each in the
corner by the window with a table on one slim post and one pair of Piper
chairs. Six tables go with the benches and with nothing else.

- `render/benches.py` builds them: Article's Rosin, Castlery's Elliot, Wade
  Logan's Chesnee and George Oliver's Nalaya. `SPEC` holds each one's sizes,
  cloth and wood. The Chesnee's size is judged from a photo, and the shape of
  the Nalaya's back is a guess because no photo of it could be opened.
- `POST_TABLES` in `render/pieces.py` holds the six tables, 42 to 48 in wide:
  8 Article's Hendrick, 9 Modway's Lippa in solid wood, 10 Poly & Bark's Marla,
  11 and 12 Modway's round and oval Lippa on a black stem, 13 a 42 in tulip
  table from English Elm. Stem widths are measured from the product photos.
  Seven more are cheap brown settings, not in the app: 14 is a $243 tulip
  with its black stem painted brown, 15 a $258 extending table on a six-sided
  base, 16 the same table pulled out to 58 in, and 17 and 18 that long top on a
  slim tulip stem, black as sold or painted brown. 19 and 20 are Tribesigns' 55 in
  oval on a cone of planks, in light and in rustic brown.
- `scene_dining.py --pick bench=1,table=8,chairs=1,sideboard=1` renders the
  room with bench 1 to 4 and table 8 to 21 (7, the 47 in Alpine on four legs,
  still works). The sideboard, drawing, tree and camera move to make room for
  the bench. `bench=0`, the default, leaves the room as it was. The table is
  placed by its edges: at least `SIT` (24 in) from the face of the bench's
  back and `GAP` (5 in) from the front of its seat, on both sides.
- `render/scene_seated.py` puts average-sized people at that table, to see how
  its base gets on with their knees: a man on the long side of the bench and a
  woman on the end chair, or a side view with the man alone. `--pull` draws the
  table in once they have sat down, and it prints how near his knees and shoes
  come to the base. `render/person.py` makes the two figures with MPFB, whose
  files are not in the repository; its first lines say what to fetch.
- Table 21 is table 18 closed, a 42 in round on the same brown stem. It is as deep closed as open: the leaf only adds width.
- `corner/` is the corner bench as a drag-to-rotate page with the Lippa, the closed oval and the open oval to switch
  between, and the two people to show or hide. `scene_seated.py --turn <folder>` renders its views, an arc from straight
  on (0°) to just past the line of the bench (96°) in steps of 6°, as `p000.jpg` to `p096.jpg` with the people and
  `e000.jpg` to `e096.jpg` without. They go in `corner/views/<table number>/` and are not committed. The distances in
  `corner/data.js` are the `plan:` lines that the script prints, with `--pull 7.5`.
- The two tables that were kept, the Lippa (9) and that oval closed (21) and open (18), stand at the Rosin bench with each
  of the six pairs of chairs, in both pages. `scene_seated.py --sets <folder>` renders them: the first pair in the whole
  picture, the others only in the part of it that chairs can change, and `cornerpack.py` joins the two.
  - Room drafts: `cornerpack.py still` writes `app/render/corner-<lippa|oval-closed|oval-open>.jpg`, six pictures one
    under the other in the order of `DIN_PAIRS`. The reach of each pair in `DIN_POSTS` is the script's `chairs` lines.
  - The walkaround has a fourth room, `#corner-bench`. `cornerpack.py views` writes its files to `viewer/mix-nook/`:
    `set-<table>-<chairs>.<0|1>.webp`, whole views of the same arc as `corner/`, nine to a picture, where table 1 is the
    Lippa, 2 the closed oval and 3 the open one. Nothing is mixed in the browser there.
  - None of these pictures are committed.
- The 24 stills are published as four files, `app/render/nook-<bench>.jpg`,
  each with that bench's six tables one under the other (1440 x 900 each).
  The Room drafts tab shows them under "With a corner bench", with one switch
  for the bench and one for the table. They are not committed.

### Pick pieces

A fifth tab that shows real furniture two at a time, by category (bed
frame, dresser, nightstand, bedroom chair, bedroom desk, sofa, coffee
table, living room chair, dining table, dining chairs, corner dining bench,
table for the corner bench, sideboard).

- `app/goods.js` lists 146 pieces: name, store, product page, the price of
  the finish in the photo and the range across the finishes in stock. 110 of
  them, ten per category, are as each store listed them on 6 December 2026.
  Twenty more were added on 25 December 2026 (two per category, one each for
  dining tables and dining chairs) and carry `added`. Ten corner dining
  benches (`nook`) were added on 1 January 2027 as a category of their own, and
  so were six tables on a slim post to go with them (`post`). Both carry
  `priced`. The data comes from the public catalogue feeds and product
  pages of stores that allow it. Stores that refuse automated requests are left
  out, except for two benches entered by hand from screenshots and one table
  whose facts came from a web search.
- The product photos (`app/goods/`) are the stores' own. They are published
  privately with the artifact and are not committed. The artifact holds 512
  files at most, so the bed frames and everything added later share sprite
  sheets, `goods/bed.jpg`, `more.jpg` (the twenty), `nook.jpg` (the benches)
  and `post.jpg` (their tables); the rest are a file each. Such an item has `sp` (its corner in the sheet), `w` and `h`, and
  `goodsPic()` in `goods.js` draws it on a canvas.
- A category that was already ranked asks for about four more rounds for each
  added piece (`owed()` in `duel.js`), and until then every pair has a new
  piece in it.
- `app/duel.js` and `app/duel.css` are the view. Each round is saved to the
  artifact's database under `picks/<category>` as
  `{duels: [{a, b, w, t}], votes: {id: 1 | -1}, note, t}`, where `w` is the
  winning side, `tie` or `none`. A downvote takes a piece out of the
  running. The ranking is an Elo rating replayed over the rounds.

### Rooms rebuilt from the picks

All eleven categories were ranked, and the three rooms now hold the pieces
that came first to fifth. Each kind of piece has its own switch, so any of them
can stand with any other.

- `render/pieces.py` builds the 52 ranked pieces (and the twenty added later, below). Eleven of the 52 are the maker's own
  models: Blu Dot publishes a downloads pack with a `.3ds` file on each
  product page (New Standard 92 in sofa, Cursive desk, Open Plan small desk,
  Keeps dining table, Nook bed, Clad dresser, Swole coffee table, Shale
  credenza, Series 11 dresser, Clad nightstand, Open Plan coffee table). `render/tds.py` reads them, since this Blender build has no
  `.3ds` importer. The files are Blu Dot's, so they are not committed and
  `fetch_assets.py` does not fetch them: put them in `<assets>/bludot/`.
  The other 41 pieces are modelled from the stores' photos and listed
  sizes. They are likenesses.
- Each scene has a slot for each kind of piece and takes `--pick slot=rank,...` (0 leaves a slot empty).
  `--a 1..5 --b 1..5` still set several slots at once.
  - Living room (`scene_real.py`): `sofa` (New Standard / Kendra / Thuma Classic / Kano / Kirby), `coffee`
    (Iris / Beam / Swole / Sino / Open Plan), `chair` (Eim / Addie / Thuma Classic lounge chair / Lala). Walls
    are white.
  - Bedroom (`scene_bedroom.py`): `bed` (Marcel / Thuma Classic / Nook / Lyra / Leif platform), `nightstand`
    (Leif / Avocado / Atten / Tromso / Clad), `dresser` (Stadium / Marcel / Clad / Stanley / Series 11), `chair`
    (Adalyn / Ridge / Thuma Classic club chair / Lunet), `desk` (Cursive / Open Plan / Kendall / Render). A pair
    of nightstands replaces the nightstand and round table, the desk stands under the window where the bookshelf
    was, and the dresser moved past the foot of the bed. The Leif platform is wider than the mattress, so beside
    it the nightstands stand further out, and the bed stands far enough from the dresser wall for that.
  - Dining room (`scene_dining.py`): `table` (Keeps, 100 in / Danu, 84 in / Adira, 87 in / Alpine, 63 in /
    Pillar, 80 in), `chairs` (Piper / Studio / Malone / Dinah / Nora), `sideboard` (Plank / Render / Shale /
    Harlan / Emilia). Six chairs: three along each side, or two along each side and one at each end of the 63 in
    table.
- Every piece can be swapped on its own, which is far too many combinations to render whole (2,000 in the
  bedroom). So each piece is rendered alone in the room and the page puts the picture together:
  - `--mix <folder> --layer <slots>` renders one layer: the room with only those slots, cropped to the part of
    the picture they can change, and a second picture of the same crop that holds how much of each pixel the
    pieces cover (things standing in front of them cut it away) and how far they are from the camera. With no
    `--layer` it renders the room with every slot empty.
  - `render/mixpack.py <view folder> <out folder>` turns those into what the page loads: `base.jpg`, and for
    each slot a sheet of its layers one under the other, as a `.jpg` (colour) and a `.png` (coverage, depth and
    the shadow the piece throws on the room, kept at a quarter of the size), with `layers.json` saying where
    each crop sits in the picture and in its sheet. Sheets rather than a pair of files per layer because an artifact holds 512 files at most.
  - `app/mix.js` draws the base, darkens it by each chosen piece's shadow, and lays the pieces over it from the
    farthest to the nearest, pixel by pixel. A piece throws its shadow on the room but not on another piece.
  - The layers are `sofa-K`, `coffee-K`, `chair-K` in the living room; `bed-K`, `nightstand-K` (and
    `nightstand-K-w`, placed for the Leif bed), `dresser-K`, `chair-K`, `desk-K` in the bedroom; `set-T-C` (table
    T with chairs C, since the chairs stand where the table puts them) and `sideboard-K` in the dining room. The
    art that hangs by a piece's size (the Cajal over the dresser, the two frames at the sideboard) is in its layer.
  - They are published as `app/render/mix/<liv|bed|din>/` and are not committed.
- The walkaround (`viewer/`) uses the same layers, rendered for its 25 views with `--mix-views orbit` and packed
  by `mixpack.py --strips` into `viewer/mix-<liv|bed|din>/` (not committed). A layer there is four files, to
  stay under the 512-file limit: `<name>.0.webp` to `<name>.2.webp` hold its 25 views side by side, nine to a
  file, with coverage as the alpha channel, and `<name>.png` holds every view's depth (green, at half size) and
  shadow (blue, at quarter size) in a grid; `layers.json` has `"v": 2`. `mix.js` also reads the earlier packing
  (a `.jpg` and a `.png` per group of views). All three rooms
  are done: every piece can be changed on its own from any angle (the Leif platform bed has its own, wider
  nightstand layers, `nightstand-K-w`; in the dining room a table and its chairs are one layer, `set-T-C`, so
  each of the 25 pairs is rendered). A button whose layer is not in `layers.json` is greyed out, and a room
  with no `mix-<room>/layers.json` would fall back to whole renders of the first picks
  (`viewer/frames-pk-<room>-11/`); no room needs either any more.
- On the Room drafts tab the cards for these pieces show the five products (photo, store, price, link) and say
  which are the maker's model and which are likenesses. The sections above describe the earlier drafts, whose
  scene code is in the history of these files.
- Pieces added later (25 December 2026, not ranked yet) are settings 6 and 7 of each slot (6 only for the dining
  table and the dining chairs), marked New on the switches. Living room: `sofa` Souvenir / Huxley, `coffee` Strut /
  Plank, `chair` New Standard lounge / Burr. Bedroom: `bed` Thuma Essential / Ginny, `nightstand` Series 11 / Lyra,
  `dresser` Shale four-drawer / Lyra four-drawer, `chair` Dandy / Kaydan, `desk` Session / Open Plan large. Dining
  room: `table` Second Best 76 in, `chairs` Mabel, `sideboard` Clad two-door / Fortitude. Nine are Blu Dot's own
  models (Souvenir, Strut, New Standard lounge, Series 11 nightstand, Shale dresser, Dandy, Open Plan large desk,
  Second Best, Clad credenza); the rest are likenesses. EQ3 lists no size for the Plank coffee table and Thuma's
  page is not clear on the Essential bed's width, so those two are at sizes estimated from the photos. The Lyra
  dresser is a yard wide and 41 in tall: with it the lamp goes and the drawing hangs beside it.
- To add a round: add the builders to `pieces.py`, one more entry to each tuple of builders in the three
  scenes, one more value to the slot lists, `goods` lists, plan tables and `nth(...)` lists in `app/room.js`,
  and render and pack the new layers. Three categories (bedroom chair, desk, living-room chair) were ranked
  only four deep.

Next: the real room sizes. The 100 in table and the bedroom with a desk
both fill the assumed rooms.
