# StyleRefresh

Working out a style for a new home, in two phases.

## Phase 1: rate rooms (in use)

`app/` is a single-page rating tool, published as a private Claude artifact
("StyleRefresh Room Plates", slug `37b94919-0560-4563-bf79-c8d3ce2199e0`).

- Two decks, with a switch between them on the Rate, Rated and Taste profile
  tabs. Living spaces: 148 photos across 18 styles (mid-century, dark
  academia, home library, cabin, Japandi, plant-filled, and so on), plates 1
  to 148. Bedrooms: 110 photos (mid-century, art over the bed, bright and
  airy, earthy, vintage, colorful, boho, blue, green, dark, cabin and so
  on), plates B1 to B110. Photos are shown one at a time.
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
  come first (`p…` ids); bedroom photos follow (`b…` ids, `deck: "bedroom"`).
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

### Bedroom draft

The Room drafts tab has a switch between the living room and a bedroom in
the same direction.

- A walnut platform bed with ivory or moss linen bedding, two nightstands
  with ceramic lamps, linen curtains, a dresser on the side wall with a
  taped strip of small prints above it, one plant. Switches for bedding
  (ivory / moss) and wall (warm white / pale sage). Answers are stored
  under `design/bed-<key>`.
- Over the bed, three public-domain prints from Wikimedia Commons:
  Audubon's plate 425 ("Columbian Humming Bird"), plate 395 (Audubon's,
  Hermit and Black-throated Gray warblers), and Cajal's section through the
  optic tectum of a sparrow (1905). The Cajal scan is 323 px wide; a
  print-quality source is still to find.
- `render/scene_bedroom.py` renders it with the helpers, materials and light
  of `scene_real.py`. The furniture is built in the script and the bedding
  is draped with a cloth simulation; the alarm clock, basket, plant, vase
  and books are Poly Haven models. Same arguments as `scene_real.py`, with
  `--bedding ivory|moss` in place of `--sofa`. Stills are published as
  `app/render/bed-<bedding>-<wall>.jpg` and walkaround frames go in
  `viewer/frames-bed-<bedding>-<wall>/`; neither is committed.
- The walkaround artifact has a room switch as well.
- This bedroom is a starting point drawn from the living-room votes. The
  next draft is to be built from the bedroom deck's ratings.

Next: read the verdicts, then turn approved pieces into real products with
prices, sized to the room, and add a floor plan once dimensions are known.
