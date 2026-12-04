# StyleRefresh

Working out a style for a new home, in two phases.

## Phase 1: rate rooms (done, in use)

`app/` is a single-page rating tool, published as a private Claude artifact
("StyleRefresh Room Plates", slug `37b94919-0560-4563-bf79-c8d3ce2199e0`).

- 148 room photos across 18 styles (mid-century, dark academia, home library,
  cabin, Japandi, plant-filled, and so on), shown one at a time.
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
  label, photographer and Unsplash page for each photo.
- `app/photos/` – the photos, resized to 1100 px on the long edge.

To change the page, edit the files and republish them to the same artifact.

### Where the photos come from

The original idea was to pull from r/malelivingspace, but Reddit refuses
requests from the cloud environment this was built in. The photos are instead
free photos from Unsplash search results (never Unsplash+), used under the
Unsplash License. Each one is credited and linked in the page.

## Phase 2: design the room (next)

Once enough rooms are rated, Claude reads the ratings and drafts a room: a
layout, a palette and specific furniture, each piece open to comment.

Brief so far:

- A naturalist's room. Birds and neurobiology are the two subjects.
- Focal point: a "Warblers of North America" poster (59 numbered species on
  a near-black green ground, white border, portrait format).
- Scientific art alongside it, in particular Santiago Ramón y Cajal's
  drawings of neurons.
