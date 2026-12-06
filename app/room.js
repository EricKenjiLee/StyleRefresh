/* Room drafts view: the living room, the bedroom and the dining room, one shown at a time.
   Reads window.SR ({h, dbReady}) and window.PHOTOS from the main page.
   Verdicts and answers are stored one document per card under design/<key>; bedroom keys start with "bed-", dining keys with "din-". */
(() => {
'use strict';
const LS_KEY = 'stylerefresh.design.v1', ROOM_KEY = 'stylerefresh.room';
const VERDICTS = [['yes', 'Yes'], ['maybe', 'Not sure'], ['no', 'No']];
const SOFAS = { leather: 'Cognac leather', moss: 'Moss green fabric' };
const WALLS = { white: 'Warm white', sage: 'Pale sage behind the sofa' };
const BRIEF = [
  ['room', 'Which room is this, and is it a studio, one-bedroom or larger?', 'e.g. living room of a one-bedroom'],
  ['size', 'Rough size of the room, and of the longest clear wall', 'e.g. about 12 × 15 ft, 11 ft wall'],
  ['light', 'Where are the windows, and which way do they face?', 'e.g. one big window, faces west'],
  ['poster', 'Size of the warbler poster', 'the sketch assumes 18 × 24 in'],
  ['budget', 'Budget for the whole room', 'a range is fine'],
  ['keep', 'Furniture you already own and are keeping', 'e.g. desk, TV, nothing'],
  ['paint', 'Can you paint, or is it a rental with white walls?', ''],
];

const PIECES = [
  { key: 'poster', n: 1, title: 'The warbler poster, framed',
    spec: 'A thin walnut frame and no mat, since the poster already has its own white border. Hung left of center above the sofa.',
    why: 'It is the only dark object in a light room, so the eye lands on it first. Everything else on the wall is paler and smaller.' },
  { key: 'cajal', n: 2, title: 'Cajal’s bird-brain drawings',
    spec: 'Three ink drawings in thin black frames with cream mats: Purkinje cells from a pigeon’s cerebellum (1899), cells of the chick cerebellum (1905), and the hippocampus.',
    why: 'Cajal drew bird brains. Two of these three come from birds, so the neuroscience on your wall is about your other subject. The scans shown are small public-domain copies; I would find print-quality ones in the next round.' },
  { key: 'photos', n: 3, title: 'Your own photos, mixed in',
    spec: 'Six frames in pale oak between the prints, shown here as colored blocks: birding trips, people, and one image from your own research.',
    why: 'Your pin on plate 13: “I want this interspersed with more personal pictures.” They also bring the color you missed on plate 42.' },
  { key: 'sofa', n: 4, title: 'Sofa',
    spec: 'About 84 inches, low arms, loose cushions, on a visible wood base. Either cognac leather or a moss-green weave. Use the switch above the sketch to compare.',
    why: 'You upvoted both: cognac leather on plates 5, 22, 27 and 54, moss green on 14, 28 and 32. Leather would be the most expensive thing in the room, so a used one is the budget route.' },
  { key: 'pillows', n: 5, title: 'Pillows',
    spec: 'Four, in colors taken from the poster: sage, slate blue, warbler yellow and one rust.',
    why: 'Your pin on plate 31: “cohesive but contrasting pillows.” Pulling their colors from the poster ties the sofa to the wall, which is what you praised on plates 40 and 55.' },
  { key: 'rug', n: 6, title: 'Rug',
    spec: 'Flat-woven wool, ivory with a faint pattern, about 6 × 9 feet. No pile.',
    why: '“Hate shag rugs!” You liked the flat rug on plate 17, and plate 1 had “too many lines”, so no stripes either.' },
  { key: 'table', n: 7, title: 'Coffee table',
    spec: 'Walnut, rectangular, tapered legs, a slatted shelf underneath, about 48 inches long.',
    why: 'The table from plates 28 and 32. It stays well away from the turned-stump tables you disliked on plate 50.' },
  { key: 'chair', n: 8, title: 'Lounge chair',
    spec: 'A wood frame with a curved arm and ochre cushions, low and slightly reclined.',
    why: 'Plate 32 has a chair like it, and on plate 29 you liked “the curve of the chairs with the lamp and all the wood tones”. Nothing like the carved side chairs on plate 58.' },
  { key: 'lamp', n: 9, title: 'Arc floor lamp',
    spec: 'Matte black with a dome shade that reaches over the end of the sofa. Warm bulbs throughout the room.',
    why: 'Plates 14, 28 and 32 all have one, and you singled out the lighting on plate 30.' },
  { key: 'bookcase', n: 10, title: 'Bookcase',
    spec: 'Open walnut shelving, about 36 inches wide and 72 tall. Two-thirds books, one-third objects, with some gaps left empty.',
    why: 'You loved the shelving on plate 15. Keeping it part empty avoids the “messy bookstore” of plate 25, and there are no pipe brackets (plate 49).' },
  { key: 'objects', n: 11, title: 'Scientific objects on the shelves',
    spec: 'A few real tools rather than curios: your binoculars on a stack of field guides, a vintage student microscope, one anatomical brain model.',
    why: 'This is where the room could tip into the castle study you called disgusting, so the rule is three objects on plain shelves and nothing under glass.' },
  { key: 'plants', n: 12, title: 'Plants',
    spec: 'Two. A tall bird of paradise beside the sofa and one small plant on a shelf.',
    why: '“Wayyy too many plants” on plate 12, but you liked the leather against greenery on plate 22. One big plant gives that contrast.' },
  { key: 'tape', n: 13, title: 'A taped strip of field notes', hidden: true,
    spec: 'Not in the sketch. A changing row of 4 × 6 prints held up with paper tape near the door or a desk: recent sightings, postcards, a figure you like.',
    why: 'Your pin on plate 31: “The taped on photos with carpentry tape I sort of love.”' },
  { key: 'walls', n: 14, title: 'Walls',
    spec: 'Warm white, or one pale sage wall behind the sofa. Use the switch above the sketch to compare.',
    why: 'You liked colored walls behind a sofa on plates 17, 22 and 55 but found plate 4 too dark, so the green here is pale. White needs no landlord.' },
];

const EVIDENCE = [
  [32, '“This one is sublime… Best I’ve seen in the deck so far.”'],
  [27, '“This again is the type of photo arrangement I love.”'],
  [22, '“Love the couch color and contrast with the greenery.”'],
  [17, '“I love the wall and sofa contrast with a flat rug.”'],
];

const HEADBOARDS = { wood: 'Walnut panel', cream: 'Cream upholstered' };
const THROWS = { rust: 'Poppy-orange throw', none: 'No throw' };
const BED_BRIEF = [
  ['size', 'Rough size of the bedroom, and which wall the bed goes on', 'e.g. about 11 × 12 ft, bed opposite the door'],
  ['headboard', 'The headboard you already have: what is it made of, what color, how tall?', 'e.g. oak slats, 48 in high'],
  ['bed', 'Bed size', 'the draft assumes a queen'],
  ['light', 'Where is the window, and do you need the room dark to sleep?', 'e.g. east window, yes'],
  ['keep', 'Other bedroom furniture you already own and are keeping', 'e.g. dresser, nothing'],
  ['budget', 'Budget for this room', 'a range is fine'],
];
const BED_PIECES = [
  { key: 'bed-paintings', n: 1, title: 'Two California landscapes',
    imgs: [['art/redmond-poppy-field.jpg', 'Granville Redmond, California poppy field, 1915'], ['art/redmond-afternoon.jpg', 'Granville Redmond, Afternoon (Study), 1917']],
    spec: 'Two paintings by Granville Redmond: “California poppy field” (1915) on the left and “Afternoon (Study)” (1917) on the right. Printed on canvas at 24 × 20 inches each, in plain gilt frames, hung side by side 3 inches apart with the bottom edge about 7 inches above the headboard.',
    why: 'On B12 you pinned “The paintings with these pillows is absolutely sublime”, and on B14 “Great painting. It’s a focal piece that really brightens the room.” So the room starts from a pair of paintings and takes its colors from them: oak green, dry-grass gold and poppy orange. Both are in the public domain. The originals are small (12 × 18 and 11 × 14 inches) and not the same shape, so the poppy field is cropped to the shape of the other and loses about a sixth of its width on the left.' },
  { key: 'bed-bed', n: 2, title: 'Bed and headboard',
    spec: 'Queen, on a low frame. The headboard in the picture is a stand-in for the one you already own. The switch above the picture shows a walnut panel or a cream upholstered one, both about 41 inches high.',
    why: 'You wrote on B21 that you already have a headboard, so I am not choosing one. Tell me what yours is in the questions below and I will model it. Of the two stand-ins, walnut follows your pin on B1 (“Like the wood”), and cream is what the bed on B12 has.' },
  { key: 'bed-bedding', n: 3, title: 'Bedding',
    spec: 'Plain white cotton: duvet, sheets and two sleeping pillows. Optionally one poppy-orange knit throw folded across the foot. Use the switch above the picture to compare.',
    why: 'White bedding is what lets the pillows and paintings carry the color on B12. You disliked the patterned bedspread on B10 and the paisley pillow on B7, so nothing here has a print. The throw comes from your pin on B6, “A couple of high contrast bed pieces is nice”, and its color is the poppies in the left painting.' },
  { key: 'bed-pillows', n: 4, title: 'Pillows',
    spec: 'Two 20-inch squares in mustard linen, two in deep green velvet, and one long mustard velvet pillow in front.',
    why: 'Your pin on B12: “I adore the contrasting pillows that match the paintings.” The green is the oaks and the mustard is the hills in the two paintings. If you change the paintings, these change with them.' },
  { key: 'bed-lamps', n: 5, title: 'Green dome lamps',
    spec: 'A pair of small table lamps in dark green glaze with a dome shade and brass fittings, about 14 inches high. One on the nightstand, one on the dresser. Warm bulbs.',
    why: 'Your pin on B12: “The choice of lamp is incredible too.” This is that lamp. The second one puts light on the other side of the room, since B15 and B32 were too dark for you.' },
  { key: 'bed-nightstands', n: 6, title: 'Nightstand and side table',
    spec: 'On the window side, a walnut nightstand about 20 inches wide with a drawer over an open shelf. On the other side, a small round table with a pale stone top on thin black legs.',
    why: 'B12 does the same thing: a wooden nightstand on one side and a small round table on the other. The unmatched pair keeps the wall from looking like a hotel, and the small table leaves room for the dresser.' },
  { key: 'bed-bench', n: 7, title: 'Bench at the foot of the bed',
    spec: 'Walnut with a woven seat, about 48 inches long and 18 inches high.',
    why: 'Your pin on B5: “I like a seat at the foot of the bed.” A bench does that in very little floor space, and it is somewhere to put on shoes.' },
  { key: 'bed-chair', n: 8, title: 'Reading chair',
    spec: 'A low lounge chair in cognac leather on a walnut frame, in the corner between the window and the bed, turned toward the room.',
    why: 'On B3 you wrote that the couch “should be replaced by lounging chair for reading”. It sits by the window for daylight and next to the bookshelf. Cognac leather was a favorite of yours in the living-room deck, and here it sits close to the orange of the poppies.' },
  { key: 'bed-bookshelf', n: 9, title: 'Low bookshelf',
    spec: 'Walnut, about 55 inches long, 29 inches high and 13 inches deep, on splayed legs. Open shelves for two thirds of its length and one door at the end. It stands under the window.',
    why: 'On B21 you pinned the headboard with built-in cubbies: “Maybe repurposing the style for a bookshelf?” This takes its open compartments, flat front and angled legs. It is low enough to sit under a window sill, so it costs no wall space.' },
  { key: 'bed-plants', n: 10, title: 'Plants',
    spec: 'Two on the bookshelf, in the window light: one leafy plant in a terracotta pot and a small succulent in a white pot. A few cut leaves in a white vase on the dresser.',
    why: 'On B19 you wrote “A little too white but I like the plants”. In the living-room deck a crowd of plants was too much for you, so this stops at two pots.' },
  { key: 'bed-rug', n: 11, title: 'Rug',
    spec: 'Flat-woven wool in ochre with a narrow cream border, about 7 × 8 feet, under the lower half of the bed and the bench.',
    why: 'B12 has a rug in this color, and it answers “A little too white” on B19 by warming the whole floor. It is flat because of what you said about shag rugs in the first deck.' },
  { key: 'bed-dresser', n: 12, title: 'Dresser',
    spec: 'Walnut, six drawers, about 55 inches wide, brass pulls, tapered legs, on the wall opposite the window. On top: the second green lamp, the vase and a short stack of books.',
    why: 'B12 and B9 both have a wooden dresser with a few things on top. This one is the same walnut as the nightstand, bench and bookshelf, so the wood reads as one set.' },
  { key: 'bed-cajal', n: 13, title: 'One Cajal drawing',
    imgs: [['art/cajal-purkinje-pigeon.jpg', 'Cajal’s drawing of Purkinje cells in the pigeon cerebellum']],
    spec: 'Cajal’s Purkinje cells of the pigeon cerebellum, printed at about 9 × 13 inches in a wide mat and a thin gilt frame, 18 × 22 inches overall, above the dresser.',
    why: 'B12 has a small sepia print of a tree in a wide mat and a gilt frame. A Purkinje cell has the same branching shape and the subject is yours, so the room keeps one piece of neurobiology. The birds stay in the living room. If you miss them here, the two Audubon plates from the first draft would fit this spot or the wall beside the window.' },
  { key: 'bed-shade', n: 14, title: 'Window shade',
    spec: 'A white roller shade fitted inside the window frame. A blackout version looks the same from inside.',
    why: 'You pinned “I don’t like curtains like this” on B10, and B12 has a plain roller shade. It also leaves the wall under the window free for the bookshelf.' },
  { key: 'bed-walls', n: 15, title: 'Walls',
    spec: 'Warm white on all four walls. No accent wall.',
    why: 'The room you called perfect has white walls, and you voted down the gray, blue, green and teal ones. B9, with its terracotta walls, is the one colored room you upvoted, so say so on this card if you want to try that instead. The pale sage option from the first draft is gone. White needs no landlord.' },
];
const TABLES = { long: 'Long, seats six', compact: 'Compact, seats four' };
const SEATS = { cream: 'Cream fabric seats', leather: 'Cognac leather seats' };
const DIN_BRIEF = [
  ['size', 'Is the dining area its own room or part of the living room or kitchen? Rough size?', 'e.g. end of the living room, about 9 × 10 ft'],
  ['seats', 'How many people eat there on a normal day, and how many when friends come?', 'e.g. 2 most days, 6 a few times a year'],
  ['work', 'Will the table double as a desk?', 'e.g. yes, laptop most mornings'],
  ['ceiling', 'Is there a ceiling light where the table would go?', 'e.g. yes, an old flush light / no'],
  ['keep', 'Dining furniture you already own and are keeping', 'e.g. four chairs, nothing'],
  ['budget', 'Budget for this room', 'a range is fine'],
];
const DIN_PIECES = [
  { key: 'din-drawing', n: 1, title: 'One large Cajal',
    imgs: [['art/cajal-hippocampus.jpg', 'Cajal’s drawing of the hippocampus']],
    spec: 'Cajal’s drawing of the hippocampus, printed large in a wide cream mat and a thin oak frame, 42 × 33 inches overall, centered over the sideboard with its bottom edge about 14 inches above the top.',
    why: 'The first draft had four frames in this room. You voted down eight of the nine rooms labelled “art by the table”, including the grid of frames on D24, and the rooms you upvoted have one quiet picture or a single wall hanging (D51, D62, D74, D31). So this is one piece, in ink on cream, in a wood frame instead of black or gilt. This drawing is also in the living-room gallery at a small size. If you would rather not see it twice, say so on this card and I will pick another Cajal.' },
  { key: 'din-table', n: 2, title: 'Dining table',
    spec: 'Solid walnut, or any warm mid-brown wood: a top 1¾ inches thick on square legs at the corners. Long is 80 × 36 inches and seats six along the sides, eight if you add a chair at each end. Compact is 60 × 34 inches and seats four, six with the ends. Use the switch above the picture to compare.',
    why: 'Your pin on D77: “I do like a sturdy long wooden table but I don’t know I have the space.” Eighteen of the 22 rooms you upvoted have a rectangular table, nearly all of them wood, and the glass and white marble tops went down (D36, D37, D84), so the round option is gone. The switch is now the question you raised. The long one needs a clear space of about 12 × 9 feet to pull chairs out on both sides. The compact one needs about 10 × 9.' },
  { key: 'din-chairs', n: 3, title: 'Low-backed chairs',
    spec: 'Walnut frames, no arms. The back is one curved wooden rail on two posts that stops about an inch above the tabletop, 30 inches from the floor, with open space under it. Only the seat is padded, in cream fabric or cognac leather.',
    why: 'Your pins: “These low backed chairs without upholstered backs is what I like” on D67, “I like these chairs and all the wood” on D51, and “I do also like these chairs” on D74. All three are low, show their wooden frame and have an open back. The chairs you voted down are the opposite: padded shells and tall upholstered backs (D6, D24, D36, D49, D82). Cream seats are what D51 and D77 have. Leather is the alternative because it repeats the living-room sofa and wipes clean.' },
  { key: 'din-sideboard', n: 4, title: 'Sideboard',
    spec: 'Walnut, 72 inches long, 17 inches deep and 30 inches high, on tapered legs. A door at each end, three drawers between them, brass pulls.',
    why: 'D51, D52 and D55 all have a wooden sideboard against the wall by the table. It holds plates and glasses, is a place to put dishes down during a meal, and is the same walnut and brass as the bedroom dresser.' },
  { key: 'din-pendant', n: 5, title: 'Light over the table',
    spec: 'One opal glass globe pendant on a thin stem, centered over the table, with its underside about 3 feet above the tabletop. Warm bulb, on a dimmer if the wiring allows.',
    why: 'The lights in the rooms you upvoted are plain: globes on D31, D51 and D77, simple cones on D55. The crystal chandeliers went down (D10, D12, D34, D80). If there is no ceiling light where the table goes, an arc floor lamp like the living room’s does the same job with no wiring.' },
  { key: 'din-lamp', n: 6, title: 'Green dome lamp',
    spec: 'The small dark green table lamp with a dome shade and brass fittings from the bedroom, at the window end of the sideboard.',
    why: 'Your pin on B12: “The choice of lamp is incredible too.” D51 also has a lamp at the end of its sideboard. It gives the room a low, warm light for when the pendant is too much.' },
  { key: 'din-plate', n: 7, title: 'One small Audubon, leaning',
    imgs: [['art/audubon-395.jpg', 'Audubon’s plate 395, three warblers']],
    spec: 'Audubon’s plate 395, with Audubon’s, Hermit and Black-throated Gray warblers, in a 12 × 16 inch oak frame, standing on the sideboard and leaning against the wall.',
    why: 'This keeps a bird in the room without adding a second thing to the wall. D51 and D52 both have a small frame standing on the sideboard. The warblers tie it to the poster in the living room. Mark it No if one drawing is enough.' },
  { key: 'din-tree', n: 8, title: 'Money tree',
    spec: 'A money tree (Pachira), about 5 feet tall, in a plain cream ceramic pot, in the corner between the window and the sideboard.',
    why: 'The rooms you upvoted have a plant on the floor, a vase of branches, or both, and no more (D1, D31, D48, D81). One tall plant fills the corner and softens the end of the sideboard.' },
  { key: 'din-floor', n: 9, title: 'Bare floor, no rug',
    spec: 'The wood floor is left bare under the table. Felt pads under the chair and table legs.',
    why: 'The moss rug from the first draft is gone. Most of the rooms you upvoted have a bare floor under the table (D1, D31, D51, D52, D77), and “all the wood” on D51 includes the floor. Bright and patterned rugs went down (D17, D63). If the real floor is tile or carpet, say so on this card and I will look again.' },
  { key: 'din-objects', n: 10, title: 'On the table and sideboard',
    spec: 'One white vase with a few large leaves or branches on the table. On the sideboard: a low wooden bowl of pears and two books.',
    why: 'A vase of branches is the centerpiece on D77, D81, D83 and D51. The bowl of lemons from the first draft is gone, since every room labelled colorful went down.' },
  { key: 'din-shade', n: 11, title: 'Window shade',
    spec: 'A white roller shade fitted inside the window frame, as in the bedroom.',
    why: 'You pinned “I don’t like curtains like this” on B10. The rooms you upvoted here have bare windows or thin white sheers, and the heavy drapes went down (D4, D65, D92).' },
  { key: 'din-walls', n: 12, title: 'Walls',
    spec: 'Warm white on all four walls.',
    why: 'Most of the rooms you upvoted are white, and all six rooms labelled dark went down. The exception is D51, which has sage green walls, and it is one of the rooms you pinned. If you want to try sage here, say so on this card. White needs no landlord.' },
];
const DIN_EVIDENCE = [
  ['D51', '“I like these chairs and all the wood.”'],
  ['D67', '“These low backed chairs without upholstered backs is what I like.”'],
  ['D77', '“I do like a sturdy long wooden table but I don’t know I have the space.”'],
  ['D74', '“I do also like these chairs.”'],
];
const BED_EVIDENCE = [
  ['B12', '“This is the look of cohesiveness that this process should aspire to.”'],
  ['B20', '“Another view of the perfect room!”'],
  ['B5', '“I like a seat at the foot of the bed.”'],
  ['B3', '“…the couch should be replaced by lounging chair for reading.”'],
  ['B21', '“Maybe repurposing the style for a bookshelf?”'],
  ['B6', '“A couple of high contrast bed pieces is nice.”'],
];

/* ---------- the sketch: front view of the sofa wall, 10 units to the inch ---------- */
const WOOD = '#8a5a3c', WOOD_DK = '#6e452c', OAK = '#c9a36f', INK = '#1b1d1c';
function frame(x, y, w, h, color, mat, inner) {
  const b = 5;
  return `<rect x="${x}" y="${y + 4}" width="${w}" height="${h}" fill="rgba(0,0,0,.13)"/>` +
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}"/>` +
    `<rect x="${x + b}" y="${y + b}" width="${w - 2 * b}" height="${h - 2 * b}" fill="#f3ecdb"/>` +
    inner(x + b + mat, y + b + mat, w - 2 * (b + mat), h - 2 * (b + mat));
}
const pic = (href, fit) => (x, y, w, h) => `<image href="${href}" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid ${fit || 'slice'}"/>`;
const scene = (sky, land, sun) => (x, y, w, h) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${sky}"/>` +
  (sun ? `<circle cx="${x + w * 0.7}" cy="${y + h * 0.36}" r="${Math.min(w, h) * 0.11}" fill="${sun}"/>` : '') +
  `<path d="M${x} ${y + h * 0.62} Q${x + w * 0.3} ${y + h * 0.4} ${x + w * 0.55} ${y + h * 0.6} T${x + w} ${y + h * 0.5} V${y + h} H${x} Z" fill="${land}"/>`;
function gallery() {
  const gx = 390, gy = 150, at = (x, y, w, h, c, m, inner) => frame(gx + x, gy + y, w, h, c, m, inner);
  return [
    at(0, 0, 130, 160, OAK, 14, scene('#9fb7c4', '#5f7f5a')),
    at(0, 185, 130, 95, OAK, 10, scene('#e7c98a', '#b9673f', '#f6e7b8')),
    at(0, 305, 130, 95, OAK, 10, scene('#c9d6cf', '#3f5b4c')),
    at(155, 0, 190, 250, WOOD_DK, 0, pic('art/warblers-poster.jpg')),
    at(155, 275, 190, 125, INK, 10, pic('art/cajal-cerebellum-chick.jpg')),
    at(370, 0, 160, 200, INK, 16, pic('art/cajal-purkinje-pigeon.jpg')),
    at(370, 225, 160, 175, OAK, 16, scene('#23302b', '#7fb069', '#e8c23f')),
    at(555, 0, 225, 130, INK, 10, pic('art/cajal-hippocampus.jpg')),
    at(555, 155, 100, 120, OAK, 10, scene('#d8c7a5', '#7b6a4f')),
    at(680, 155, 100, 120, OAK, 10, scene('#a9c1d6', '#e3b83a')),
    at(555, 300, 225, 100, OAK, 10, scene('#f0d9b0', '#6f8f62', '#e07a4f')),
  ].join('');
}
function plant() {
  const leaves = [[-30, 300], [-16, 420], [-4, 520], [9, 470], [22, 380], [35, 290]];
  let s = '';
  leaves.forEach(([a, len], i) => {
    const r = a * Math.PI / 180, tx = Math.sin(r) * len, ty = -Math.cos(r) * len;
    const cx = Math.sin(r) * len * 0.74, cy = -Math.cos(r) * len * 0.74;
    s += `<path d="M0 0 Q${tx * 0.2} ${ty * 0.55} ${tx} ${ty}" stroke="#3f6b3c" stroke-width="7" fill="none"/>` +
      `<ellipse cx="${cx}" cy="${cy}" rx="46" ry="${len * 0.29}" transform="rotate(${a} ${cx} ${cy})" fill="${i % 2 ? '#4f8a4a' : '#3f7541'}"/>` +
      `<path d="M${Math.sin(r) * len * 0.47} ${-Math.cos(r) * len * 0.47} L${tx} ${ty}" stroke="#2f5a33" stroke-width="3"/>`;
  });
  return `<g transform="translate(182 880)">${s}</g>` +
    `<path d="M112 868 H252 L238 972 H126 Z" fill="#e6dccb"/><path d="M112 868 H252 L250 884 H114 Z" fill="#d5c8b2"/>`;
}
function books(x, base, list) {
  let s = '';
  for (const [w, h, c] of list) { s += `<rect x="${x}" y="${base - h}" width="${w}" height="${h}" fill="${c}"/>`; x += w + 2; }
  return s;
}
function bookcase() {
  const x = 1390, w = 360, top = 240, shelves = [240, 375, 510, 645, 780, 915];
  const B = ['#c9b68f', '#7c8c7a', '#b45f3c', '#e3d8c0', '#51626b', '#d9a441', '#8a9a86', '#3d4a45', '#c8beab', '#9c6b4a'];
  const row = (n, off) => Array.from({ length: n }, (_, i) => [15 + (i * 7 + off) % 9, 84 + (i * 13 + off * 5) % 34, B[(i + off) % B.length]]);
  let s = `<rect x="${x}" y="${top}" width="12" height="720" fill="${WOOD}"/><rect x="${x + w - 12}" y="${top}" width="12" height="720" fill="${WOOD}"/>`;
  // bay 1: books and the small plant
  s += books(x + 22, 375, row(9, 0)) + `<path d="M${x + 262} 375 h56 l-6 -42 h-44 Z" fill="#d9cdb8"/>` +
    `<path d="M${x + 290} 333 q-34 -30 -52 -8 M${x + 290} 333 q4 -46 -18 -62 M${x + 290} 333 q28 -44 54 -22 M${x + 290} 333 q40 -8 46 22" stroke="#4f8a4a" stroke-width="9" fill="none" stroke-linecap="round"/>`;
  // bay 2: microscope, field guides with binoculars
  s += `<g fill="#2a2d2b"><rect x="${x + 40}" y="498" width="74" height="12" rx="3"/><rect x="${x + 96}" y="420" width="10" height="80"/><rect x="${x + 52}" y="470" width="50" height="6"/>` +
    `<rect x="${x + 62}" y="398" width="16" height="66" rx="3" transform="rotate(-14 ${x + 70} 431)"/><rect x="${x + 80}" y="414" width="24" height="10"/></g>` +
    `<rect x="${x + 190}" y="494" width="124" height="16" fill="#51626b"/><rect x="${x + 198}" y="478" width="110" height="16" fill="#d9a441"/><rect x="${x + 194}" y="462" width="118" height="16" fill="#e3d8c0"/>` +
    `<g fill="#2a2d2b"><rect x="${x + 222}" y="428" width="26" height="34" rx="6"/><rect x="${x + 256}" y="428" width="26" height="34" rx="6"/><rect x="${x + 244}" y="438" width="16" height="10"/></g>`;
  // bay 3: books with a gap
  s += books(x + 22, 645, row(6, 3)) + books(x + 214, 645, row(5, 6));
  // bay 4: brain model, a few books
  s += `<rect x="${x + 70}" y="766" width="60" height="14" rx="3" fill="${WOOD_DK}"/><rect x="${x + 96}" y="748" width="8" height="20" fill="${WOOD_DK}"/>` +
    `<ellipse cx="${x + 100}" cy="716" rx="56" ry="38" fill="#e2b9a0"/><path d="M${x + 56} 712 q22 -22 44 -4 t44 -6 M${x + 62} 730 q20 -14 40 0 t38 -4 M${x + 100} 680 v20" stroke="#b98670" stroke-width="4" fill="none"/>` +
    books(x + 200, 780, row(6, 1));
  // bay 5: two boxes
  s += `<rect x="${x + 24}" y="812" width="146" height="103" fill="#d9cdb8"/><rect x="${x + 190}" y="812" width="146" height="103" fill="#d9cdb8"/>` +
    `<rect x="${x + 80}" y="832" width="34" height="8" rx="4" fill="#b7a98f"/><rect x="${x + 246}" y="832" width="34" height="8" rx="4" fill="#b7a98f"/>`;
  for (const y of shelves) s += `<rect x="${x}" y="${y}" width="${w}" height="12" fill="${WOOD}"/>`;
  s += `<rect x="${x + 6}" y="927" width="12" height="33" fill="${WOOD_DK}"/><rect x="${x + w - 18}" y="927" width="12" height="33" fill="${WOOD_DK}"/>`;
  return s;
}
function sofa() {
  const pillow = (x, y, s, rot, v) => `<rect x="${x}" y="${y}" width="${s}" height="${s}" rx="20" fill="var(${v})" transform="rotate(${rot} ${x + s / 2} ${y + s / 2})"/>`;
  return `<g>` +
    `<rect x="400" y="630" width="760" height="230" rx="22" fill="var(--sofa-dk)"/>` +
    `<rect x="412" y="640" width="364" height="170" rx="18" fill="var(--sofa)"/><rect x="784" y="640" width="364" height="170" rx="18" fill="var(--sofa)"/>` +
    `<rect x="360" y="712" width="62" height="184" rx="20" fill="var(--sofa)"/><rect x="1138" y="712" width="62" height="184" rx="20" fill="var(--sofa)"/>` +
    `<rect x="418" y="786" width="360" height="66" rx="16" fill="var(--sofa-lt)"/><rect x="782" y="786" width="360" height="66" rx="16" fill="var(--sofa-lt)"/>` +
    `<rect x="400" y="848" width="760" height="48" fill="var(--sofa-dk)"/>` +
    `<rect x="372" y="894" width="816" height="14" fill="${WOOD}"/>` +
    `<path d="M384 908 h22 l-5 52 h-12 Z M1174 908 h22 l-5 52 h-12 Z M770 908 h22 l-5 52 h-12 Z" fill="${WOOD_DK}"/>` +
    pillow(432, 648, 158, -7, '--p1') + pillow(556, 672, 136, 6, '--p2') + pillow(1008, 650, 150, 6, '--p3') + pillow(906, 676, 130, -8, '--p4') + `</g>`;
}
const table = () => `<g><rect x="610" y="950" width="150" height="12" fill="#51626b"/><rect x="622" y="938" width="126" height="12" fill="#e3d8c0"/>` +
  `<path d="M880 962 q46 -34 92 0 Z" fill="#e6dccb"/>` +
  `<rect x="548" y="962" width="504" height="18" rx="4" fill="${WOOD}"/>` +
  `<path d="M574 980 h20 l-12 118 h-10 Z M1006 980 h20 l2 118 h-10 Z" fill="${WOOD_DK}"/>` +
  `<rect x="590" y="1046" width="420" height="7" fill="${WOOD}"/><rect x="590" y="1060" width="420" height="7" fill="${WOOD}"/></g>`;
const lamp = () => `<g><ellipse cx="1296" cy="962" rx="56" ry="9" fill="${INK}"/>` +
  `<path d="M1296 958 V470 C1296 250 1262 232 1230 296" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>` +
  `<path d="M1172 356 a58 62 0 0 1 116 0 Z" fill="${INK}"/><ellipse cx="1230" cy="357" rx="58" ry="7" fill="#f4e3b0"/></g>`;
const chair = () => `<g stroke-linecap="round"><path d="M1736 1062 L1702 934 L1744 762" stroke="${WOOD}" stroke-width="16" fill="none"/>` +
  `<path d="M1516 1062 L1532 880" stroke="${WOOD}" stroke-width="16" fill="none"/>` +
  `<path d="M1658 772 l58 8 l-20 150 l-52 -10 Z" fill="var(--chair)"/><path d="M1522 894 l172 14 v44 l-172 -10 Z" fill="var(--chair)"/>` +
  `<path d="M1530 946 L1702 954" stroke="${WOOD}" stroke-width="14"/><path d="M1516 876 Q1620 842 1732 858" stroke="${WOOD}" stroke-width="16" fill="none"/></g>`;
const rug = () => `<path d="M250 986 H1470 L1580 1112 H140 Z" fill="#efe8d8"/><path d="M286 1000 H1436 L1516 1098 H204 Z" fill="none" stroke="#d6cab2" stroke-width="5"/>` +
  [[420, 1050], [640, 1068], [1120, 1066], [1330, 1048], [300, 1078], [1420, 1082]].map(([x, y]) => `<path d="M${x} ${y - 9} l16 9 l-16 9 l-16 -9 Z" fill="#d6cab2"/>`).join('');
function spots() {
  const P = { 1: [735, 152], 2: [920, 152], 3: [520, 152], 4: [780, 742], 5: [448, 652], 6: [240, 1066], 7: [1052, 970], 8: [1752, 770], 9: [1300, 520], 10: [1756, 246], 11: [1500, 446], 12: [96, 420], 14: [70, 70] };
  return Object.entries(P).map(([n, [x, y]]) => `<g class="spot" data-n="${n}" tabindex="0" role="button" aria-label="Piece ${n}"><circle cx="${x}" cy="${y}" r="25"/><text x="${x}" y="${y + 8}" text-anchor="middle">${n}</text></g>`).join('');
}
const sketch = () => `<svg id="sketch" viewBox="0 0 1840 1130" role="img" aria-label="Front view of the sofa wall: a framed gallery of the warbler poster, three Cajal drawings and personal photos above a sofa, with a plant on the left and an arc lamp, bookcase and lounge chair on the right">
  <rect width="1840" height="960" fill="var(--wall)"/>
  <rect y="924" width="1840" height="36" fill="#f4efe4"/><rect y="922" width="1840" height="3" fill="rgba(0,0,0,.08)"/>
  <rect y="960" width="1840" height="170" fill="#c8a47a"/><path d="M0 1010 H1840 M0 1066 H1840" stroke="rgba(90,60,30,.18)" stroke-width="2"/>
  ${rug()}${gallery()}${plant()}${bookcase()}${sofa()}${lamp()}${table()}${chair()}${spots()}
</svg>`;

/* ---------- the bedroom plan: seen from above, bed wall at the top, same scale. Positions are in metres, as in render/scene_bedroom.py ---------- */
function bedPlan() {
  const U = 393.7, W = 3.9624, D = 3.8, BX = 2.44, GREEN = '#2f4a33', MUSTARD = '#c2932f', BRASS = '#b48a45', LEAF = '#5f9a55';
  const n = v => Math.round(v * U);
  const rect = (x0, y0, x1, y1, fill, more) => `<rect x="${n(x0)}" y="${n(-y1)}" width="${n(x1 - x0)}" height="${n(y1 - y0)}" fill="${fill}" ${more || ''}/>`;   // y0 is the edge nearer the viewer
  const disc = (x, y, r, fill, more) => `<circle cx="${n(x)}" cy="${n(-y)}" r="${n(r)}" fill="${fill}" ${more || ''}/>`;
  const lamp = (x, y) => disc(x, y, 0.14, GREEN) + disc(x, y, 0.035, BRASS);
  const leaves = (x, y, r) => [0, 60, 120, 180, 240, 300].map(a => `<ellipse cx="${n(x)}" cy="${n(-y) - n(r * 0.55)}" rx="${n(r * 0.3)}" ry="${n(r * 0.55)}" fill="${LEAF}" transform="rotate(${a + 15} ${n(x)} ${n(-y)})"/>`).join('');
  const room = `<rect x="-36" y="-36" width="${n(W) + 72}" height="${n(D) + 72}" fill="#f4efe4"/>` + rect(0, -D, W, 0, '#c8a47a') +
    [0.5, 1, 1.5, 2, 2.5, 3, 3.5].map(x => `<path d="M${n(x)} 0 V${n(D)}" stroke="rgba(90,60,30,.16)" stroke-width="2"/>`).join('') +
    `<rect x="-36" y="${n(1.2)}" width="36" height="${n(1.8)}" fill="#bcd3e0"/><rect x="-14" y="${n(1.2)}" width="8" height="${n(1.8)}" fill="#fbf9f3"/>` +
    `<text x="-48" y="${n(2.1)}" transform="rotate(-90 -48 ${n(2.1)})" text-anchor="middle" class="plan-label">window</text>` +
    `<text x="${n(W / 2)}" y="${n(D) + 76}" text-anchor="middle" class="plan-label">the picture above looks in from this side</text>`;
  const art = rect(BX - 0.72, 0.012, BX - 0.04, 0.062, '#c9a24c') + rect(BX + 0.04, 0.012, BX + 0.72, 0.062, '#c9a24c') + rect(W + 0.012, -2.355, W + 0.062, -1.905, '#c9a24c');
  const rug = rect(BX - 1.05, -3.4, BX + 1.05, -0.9, '#ddd3bd') + rect(BX - 0.98, -3.33, BX + 0.98, -0.97, '#b8923f');
  const pillow = (x, y, w, d, fill, rot) => `<rect x="${n(x - w / 2)}" y="${n(-y - d / 2)}" width="${n(w)}" height="${n(d)}" rx="22" fill="${fill}" stroke="rgba(0,0,0,.18)" stroke-width="2" transform="rotate(${rot} ${n(x)} ${n(-y)})"/>`;
  const bed = rect(BX - 0.862, -0.09, BX + 0.862, -0.01, 'var(--head)', 'rx="6"') +
    rect(BX - 0.80, -2.11, BX + 0.80, -0.09, '#f1eee6', 'rx="26" stroke="rgba(0,0,0,.16)" stroke-width="2"') +
    `<path d="M${n(BX - 0.80)} ${n(0.98)} H${n(BX + 0.80)}" stroke="rgba(0,0,0,.12)" stroke-width="3"/>` +
    rect(BX - 0.82, -2.0, BX + 0.82, -1.56, '#b4552d', 'rx="12" opacity="var(--throw-o)"') +
    pillow(BX - 0.37, -0.33, 0.68, 0.40, '#fbfaf6', 0) + pillow(BX + 0.37, -0.33, 0.68, 0.40, '#fbfaf6', 0) +
    pillow(BX - 0.28, -0.50, 0.48, 0.30, MUSTARD, -4) + pillow(BX + 0.28, -0.50, 0.48, 0.30, MUSTARD, 5) +
    pillow(BX - 0.33, -0.70, 0.48, 0.30, GREEN, 6) + pillow(BX + 0.33, -0.70, 0.48, 0.30, GREEN, -5) +
    pillow(BX - 0.02, -0.90, 0.62, 0.24, MUSTARD, -2);
  const bench = rect(BX - 0.61, -2.632, BX + 0.61, -2.252, WOOD, 'rx="6"') + rect(BX - 0.57, -2.60, BX + 0.57, -2.285, '#dccba2', 'rx="4"');
  const nightstand = rect(1.118, -0.43, 1.618, -0.03, WOOD, 'rx="4"') + lamp(1.30, -0.21) + disc(1.50, -0.30, 0.05, '#dfe5e2', 'stroke="#7e908c" stroke-width="4"');
  const sidetable = disc(3.487, -0.30, 0.215, '#dcd7cb', `stroke="${INK}" stroke-width="5"`) + rect(3.41, -0.36, 3.55, -0.26, '#b45f3c');
  const chair = `<g transform="translate(${n(0.60)} ${n(0.72)}) rotate(-52)"><rect x="-150" y="-158" width="300" height="316" rx="18" fill="${WOOD}"/>` +
    `<rect x="-122" y="-150" width="244" height="92" rx="24" fill="#a95f33"/><rect x="-122" y="-64" width="244" height="212" rx="26" fill="#b5683a"/>` +
    `<rect x="-150" y="-70" width="24" height="210" rx="8" fill="${WOOD_DK}"/><rect x="126" y="-70" width="24" height="210" rx="8" fill="${WOOD_DK}"/></g>`;
  const shelf = rect(0.015, -2.82, 0.335, -1.42, WOOD, 'rx="4"') + disc(0.175, -1.72, 0.14, '#c0683f') + leaves(0.175, -1.72, 0.30) +
    disc(0.175, -2.34, 0.10, '#f3f0e8') + leaves(0.175, -2.34, 0.13) + disc(0.175, -2.64, 0.09, '#9a6a48', `stroke="${WOOD_DK}" stroke-width="4"`);
  const dresser = rect(W - 0.475, -2.75, W - 0.015, -1.35, WOOD, 'rx="4"') + lamp(W - 0.21, -1.59) + disc(W - 0.225, -2.10, 0.07, '#f3f0e8') + leaves(W - 0.225, -2.10, 0.16) +
    rect(W - 0.33, -2.61, W - 0.15, -2.47, '#51626b') + rect(W - 0.31, -2.59, W - 0.17, -2.48, '#c9b68f');
  const P = { 1: [BX, 0.04], 2: [BX + 0.70, -0.05], 3: [BX + 0.30, -1.30], 4: [BX, -0.62], 5: [1.30, -0.21], 6: [3.487, -0.52], 7: [BX, -2.44], 8: [0.60, -0.72], 9: [0.175, -2.05], 10: [0.175, -1.50],
    11: [BX - 0.86, -3.12], 12: [W - 0.245, -1.86], 13: [W + 0.03, -2.13], 14: [-0.02, -1.36], 15: [3.55, -3.84] };
  const spots = Object.entries(P).map(([k, [x, y]]) => `<g class="spot" data-n="${k}" tabindex="0" role="button" aria-label="Piece ${k}"><circle cx="${n(x)}" cy="${n(-y)}" r="27"/><text x="${n(x)}" y="${n(-y) + 8}" text-anchor="middle">${k}</text></g>`).join('');
  return `<svg id="sketch" class="plan" viewBox="-96 -72 ${n(W) + 168} ${n(D) + 190}" role="img" aria-label="Floor plan of the bedroom: the bed against the top wall with two paintings above it, a nightstand and a reading chair on the window side, a small round table on the other side, a bench at the foot of the bed on an ochre rug, a low bookshelf under the window on the left wall and a dresser on the right wall">
  <rect x="-96" y="-72" width="${n(W) + 168}" height="${n(D) + 190}" fill="#fbf9f3"/>
  ${room}${rug}${art}${shelf}${dresser}${nightstand}${sidetable}${bed}${bench}${chair}${spots}
</svg>`;
}

/* ---------- the dining room plan: seen from above, sideboard wall at the top. Positions are in metres, as in render/scene_dining.py ---------- */
function dinPlan() {
  const U = 393.7, W = 3.9624, D = 3.5, TX = W / 2, TY = -1.95, GREEN = '#2f4a33', BRASS = '#b48a45', LEAF = '#5f9a55';
  const n = v => Math.round(v * U);
  const rect = (x0, y0, x1, y1, fill, more) => `<rect x="${n(x0)}" y="${n(-y1)}" width="${n(x1 - x0)}" height="${n(y1 - y0)}" fill="${fill}" ${more || ''}/>`;   // y0 is the edge nearer the viewer
  const disc = (x, y, r, fill, more) => `<circle cx="${n(x)}" cy="${n(-y)}" r="${n(r)}" fill="${fill}" ${more || ''}/>`;
  const leaves = (x, y, r, k) => Array.from({ length: k }, (_, i) => i * 360 / k).map(a => `<ellipse cx="${n(x)}" cy="${n(-y) - n(r * 0.55)}" rx="${n(r * 0.26)}" ry="${n(r * 0.5)}" fill="${LEAF}" transform="rotate(${a + 12} ${n(x)} ${n(-y)})"/>`).join('');
  // a chair seen from above: yaw is the scene's, 0 when the chair faces the viewer with its back to the top wall
  const chair = (x, y, yaw) => `<g transform="translate(${n(x)} ${n(-y)}) rotate(${-yaw})"><rect x="-88" y="-84" width="176" height="168" rx="20" fill="${WOOD}"/>` +
    `<rect x="-74" y="-58" width="148" height="132" rx="16" fill="var(--seat)"/><path d="M-84 -76 Q0 -100 84 -76" stroke="${WOOD_DK}" stroke-width="16" fill="none" stroke-linecap="round"/></g>`;
  const room = `<rect x="-36" y="-36" width="${n(W) + 72}" height="${n(D) + 72}" fill="#f4efe4"/>` + rect(0, -D, W, 0, '#c8a47a') +
    [0.5, 1, 1.5, 2, 2.5, 3, 3.5].map(x => `<path d="M${n(x)} 0 V${n(D)}" stroke="rgba(90,60,30,.16)" stroke-width="2"/>`).join('') +
    `<rect x="-36" y="${n(1.1)}" width="36" height="${n(1.8)}" fill="#bcd3e0"/><rect x="-14" y="${n(1.1)}" width="8" height="${n(1.8)}" fill="#fbf9f3"/>` +
    `<text x="-48" y="${n(2.0)}" transform="rotate(-90 -48 ${n(2.0)})" text-anchor="middle" class="plan-label">window</text>` +
    `<text x="${n(W / 2)}" y="${n(D) + 76}" text-anchor="middle" class="plan-label">the picture above looks in from this side</text>`;
  const art = rect(TX - 0.533, 0.012, TX + 0.533, 0.062, OAK);
  const sideboard = rect(TX - 0.915, -0.452, TX + 0.915, -0.012, WOOD, 'rx="4"') +
    disc(TX - 0.745, -0.21, 0.14, GREEN) + disc(TX - 0.745, -0.21, 0.035, BRASS) +
    disc(TX - 0.12, -0.25, 0.13, '#9a6a48', `stroke="${WOOD_DK}" stroke-width="4"`) + disc(TX - 0.15, -0.23, 0.04, '#cdbf7a') + disc(TX - 0.08, -0.27, 0.04, '#cdbf7a') +
    rect(TX + 0.07, -0.34, TX + 0.25, -0.20, '#51626b') + rect(TX + 0.09, -0.33, TX + 0.23, -0.22, '#c9b68f') +
    rect(TX + 0.72 - 0.152, -0.085, TX + 0.72 + 0.152, -0.035, OAK, 'stroke="rgba(0,0,0,.3)" stroke-width="2"');
  const tree = leaves(0.50, -0.50, 0.46, 9) + disc(0.50, -0.50, 0.17, '#e2dbcc', 'stroke="rgba(0,0,0,.2)" stroke-width="3"') + disc(0.50, -0.50, 0.05, '#6b4a30');
  const vase = leaves(TX - 0.12, TY + 0.03, 0.20, 3) + disc(TX - 0.12, TY + 0.03, 0.07, '#f3f0e8');
  const lampRing = `<circle cx="${n(TX)}" cy="${n(-TY)}" r="${n(0.26)}" fill="none" stroke="${INK}" stroke-width="5" stroke-dasharray="14 12"/>`;
  const top = (hw, hd) => rect(TX - hw, TY - hd, TX + hw, TY + hd, WOOD, 'rx="6" stroke="rgba(0,0,0,.25)" stroke-width="3"');
  const sL = 0.457 + 0.085, sC = 0.432 + 0.085;
  const longSet = `<g opacity="var(--long-o)">` + chair(TX - 0.61, TY + sL, 3) + chair(TX + 0.01, TY + sL + 0.01, -2) + chair(TX + 0.62, TY + sL + 0.02, -4) +
    chair(TX - 0.62, TY - sL, 177) + chair(TX - 0.01, TY - sL - 0.02, 182) + chair(TX + 0.60, TY - sL - 0.11, 188) + top(1.016, 0.457) + `</g>`;
  const compactSet = `<g opacity="var(--compact-o)">` + chair(TX - 0.34, TY + sC, 3) + chair(TX + 0.35, TY + sC + 0.02, -4) +
    chair(TX - 0.35, TY - sC, 177) + chair(TX + 0.33, TY - sC - 0.10, 188) + top(0.762, 0.432) + `</g>`;
  const P = { 1: [TX, 0.04], 2: [TX + 0.50, TY - 0.14], 3: [TX - 0.47, TY + 0.66], 4: [TX + 0.40, -0.38], 5: [TX + 0.26, TY + 0.22], 6: [TX - 0.745, -0.21], 7: [TX + 0.72, -0.19], 8: [0.50, -0.50],
    9: [0.55, -3.0], 10: [TX - 0.12, TY + 0.03], 11: [-0.02, -1.26], 12: [3.56, -3.2] };
  const spots = Object.entries(P).map(([k, [x, y]]) => `<g class="spot" data-n="${k}" tabindex="0" role="button" aria-label="Piece ${k}"><circle cx="${n(x)}" cy="${n(-y)}" r="27"/><text x="${n(x)}" y="${n(-y) + 8}" text-anchor="middle">${k}</text></g>`).join('');
  return `<svg id="sketch" class="plan" viewBox="-96 -72 ${n(W) + 168} ${n(D) + 190}" role="img" aria-label="Floor plan of the dining room: a sideboard against the top wall with one large framed drawing above it and a small frame standing on it, a rectangular table with chairs along its two long sides in the middle of a bare wood floor under a pendant light, and a tall plant in the corner by the window on the left wall">
  <rect x="-96" y="-72" width="${n(W) + 168}" height="${n(D) + 190}" fill="#fbf9f3"/>
  ${room}${art}${sideboard}${tree}${longSet}${compactSet}${vase}${lampRing}${spots}
</svg>`;
}

/* ---------- the rooms ---------- */
const WALK = 'https://claude.ai/artifact/FWLSbBs6fcMZpkB6W5CfWZ';
// Bedroom stills that are published. A combination not listed here shows the first one, with a note.
const BED_SHOTS = ['wood-rust', 'wood-none', 'cream-rust', 'cream-none'];
const DIN_SHOTS = ['long-cream', 'compact-cream', 'long-leather', 'compact-leather'];
const ROOMS = {
  living: {
    name: 'Living room', pre: '', pieces: PIECES, brief: BRIEF, evidence: EVIDENCE, sketch,
    toggles: [['sofa', SOFAS, 'Sofa'], ['wall', WALLS, 'Walls']], defaults: { sofa: 'leather', wall: 'white' },
    eyebrow: 'Draft 1, from your first 57 votes', title: 'Daylight naturalist',
    lead: 'Your votes describe a bright mid-century room: warm wood, a cognac or moss sofa, a tidy wall of frames, a flat rug, a couple of plants. They also reject the usual home for bird prints and neuron drawings, the dark ornate study. So this draft keeps the naturalist’s subjects and drops the gloom. The room stays light, and your warbler poster is the one dark thing in it.',
    on: 'Mid-century shapes (6 of 7 upvoted). Leather against greenery. Frames hung close and orderly. Wood tones. Rooms that feel lived in.',
    off: 'Dark walls and moody light. Cabins, castles and anything Japanese-inspired. Shag, macramé, antlers, pipe shelving. Crowds of plants. Bare minimal rooms.',
    sec: 'The sofa wall', walk: true,
    renderCap: 'A 3D model of this layout, built from real furniture models and photographed materials and lit by an assumed window on the left with afternoon sun. It follows the two switches above. The pieces are free library models close to each spec, not the exact products you would buy, and the landscapes in the oak frames stand in for your own photos. ',
    sketchCap: 'A flat front view, drawn to scale at an assumed 15-foot wall. Numbers match the cards below; click one to jump to it. A floor plan comes once I know the room’s size.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#b5683a', 'Cognac'], ['#6f8250', 'Moss'], ['#172019', 'Poster black-green'], ['#dcae3c', 'Warbler yellow'], ['#5d7482', 'Slate blue'], ['#c35f3a', 'Rust']],
    summaryHead: 'StyleRefresh living room draft 1, my answers', about: 'About the room:',
    shot: c => ({ src: 'render/' + c.sofa + '-' + c.wall + '.jpg',
      alt: 'Rendered view of the sofa wall: ' + (c.sofa === 'leather' ? 'cognac leather' : 'moss green') + ' sofa against a ' + (c.wall === 'sage' ? 'pale sage' : 'warm white') + ' wall' }),
    vars: c => { const leather = c.sofa === 'leather'; return {
      '--wall': c.wall === 'sage' ? '#b9c7ae' : '#f2ede2',
      '--sofa': leather ? '#b5683a' : '#6f8250', '--sofa-dk': leather ? '#9a5630' : '#5c6e42', '--sofa-lt': leather ? '#c0744a' : '#7b8f5a',
      '--p1': leather ? '#8fa37f' : '#c8683f', '--p2': leather ? '#5d7482' : '#ecdfc6', '--p3': '#dcae3c', '--p4': leather ? '#c35f3a' : '#5d7482', '--chair': '#d7a23f' }; },
  },
  bedroom: {
    name: 'Bedroom', pre: 'bed-', pieces: BED_PIECES, brief: BED_BRIEF, evidence: BED_EVIDENCE, sketch: bedPlan,
    toggles: [['headboard', HEADBOARDS, 'Headboard'], ['throw', THROWS, 'Throw']], defaults: { headboard: 'wood', throw: 'rust' },
    eyebrow: 'Draft 2, from your 46 bedroom votes', title: 'White room, two paintings',
    lead: 'You rated 46 bedrooms and upvoted 12. Two of the 12 are the same room, plates B12 and B20, and you called it “the look of cohesiveness that this process should aspire to”. So this draft drops the first one and starts from what you pinned there: a pair of paintings that set the colors, pillows that repeat them, and the green lamp. Then it adds what you asked for on other plates: a seat at the foot of the bed, a chair for reading, a bookshelf in the style of the B21 headboard, and a few plants.',
    rate: 'Rate more bedrooms', rateDeck: 'bedroom',
    on: 'White walls, with the color carried by paintings, pillows and a rug. Walnut. One strong pair of paintings as the focal point. A couple of high-contrast pieces on the bed. Somewhere to sit and read.',
    off: 'Gray rooms and gray tufted headboards. Blue, green and teal walls. Dark rooms. Printed bedspreads and paisley. Pale pink and all-pastel schemes. Curtains. Anything that looks expensive for its own sake.',
    sec: 'The room', walk: true, walkNote: ' to see it from other angles (choose Bedroom at the top of that page).', sketchClass: 'narrow',
    renderCap: 'A 3D model of this layout, lit by an assumed window on the left with afternoon sun. It follows the two switches above. The bed, nightstand, bench, bookshelf, dresser and lamps were modelled for this draft to the specs below. The reading chair, plants and small objects are free library models. None of them are the exact products you would buy, and the headboard stands in for the one you own. ',
    sketchCap: 'A floor plan, drawn to scale for an assumed room of 13 × 12½ feet with the window on the left wall. The gold bars on the walls are the framed pieces. Numbers match the cards below; click one to jump to it. I will redraw it once I know the real room.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#2f4a33', 'Oak green'], ['#c2932f', 'Mustard'], ['#b4552d', 'Poppy orange'], ['#b8923f', 'Ochre'], ['#b5683a', 'Cognac'], ['#c9a24c', 'Gilt']],
    summaryHead: 'StyleRefresh bedroom draft 2, my answers', about: 'About the bedroom:',
    shot: c => { const want = c.headboard + '-' + c.throw, k = BED_SHOTS.includes(want) ? want : BED_SHOTS[0], [headboard, thr] = k.split('-');
      const says = (headboard === 'cream' ? 'a cream upholstered' : 'a walnut') + ' headboard' + (thr === 'rust' ? ' and a poppy-orange throw' : ' and no throw');
      return { src: 'render/bed-' + k + '.jpg',
        alt: 'Rendered view of the bedroom: white bedding with mustard and green pillows under two landscape paintings, with ' + says,
        pending: k === want ? '' : 'The picture for this combination is still rendering, so this one shows ' + says + '. The plan below follows the switches.' }; },
    vars: c => ({ '--head': c.headboard === 'cream' ? '#d9d0bc' : '#8a5a3c', '--throw-o': c.throw === 'rust' ? '1' : '0' }),
  },
  dining: {
    name: 'Dining room', pre: 'din-', pieces: DIN_PIECES, brief: DIN_BRIEF, evidence: DIN_EVIDENCE, sketch: dinPlan,
    toggles: [['table', TABLES, 'Table'], ['seat', SEATS, 'Chairs']], defaults: { table: 'long', seat: 'cream' },
    eyebrow: 'Draft 2, from your 97 dining room votes', title: 'A long wooden table and low chairs',
    lead: 'You upvoted 22 of the 97 dining rooms, and they agree with each other more than the other two decks did. Most of them are a rectangular wooden table on a bare floor in a bright room with very little on the walls. Your four pins are about wood and about chairs with low, open backs. So this draft drops the round table, the rug, the lemons and three of the four frames from the first one. It keeps the walnut, the sideboard, the globe pendant, the green lamp and the tree, and it adds the kind of chair you pinned. What is left for you to decide is how long a table the room can take.',
    rate: 'Rate dining rooms', rateDeck: 'dining',
    on: 'A sturdy rectangular wooden table. Low chairs with open wooden backs and padded seats only. Wood on wood, with a bare floor. Big windows and daylight. One quiet picture. A plain pendant. A sideboard. One plant, or branches in a vase.',
    off: 'Padded shell chairs and tall upholstered backs. Round and pedestal tables. Glass, marble and black tabletops. Chandeliers. Walls of frames and bright abstract art. Colored rugs. Dark rooms. Heavy drapes and formal, traditional rooms. Banquettes and nooks.',
    sec: 'The room', walk: false, walkNote: ' to see it from other angles (choose Dining room at the top of that page).', sketchClass: 'narrow',
    renderCap: 'A 3D model of this layout, lit by an assumed window on the left with afternoon sun. It follows the two switches above. The table, chairs and sideboard were modelled for this draft to the specs below. The pendant, plants, bowl and fruit are free library models. None of them are the exact products you would buy. The Pick pieces tab is where you choose those. ',
    sketchCap: 'A floor plan, drawn to scale for an assumed room of 13 × 11½ feet with the window on the left wall. The pale bar on the top wall is the Cajal and the short one on the sideboard is the leaning Audubon. The dashed ring is the pendant overhead. Numbers match the cards below; click one to jump to it. I will redraw it once I know the real room.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#d3c7ad', 'Cream seat'], ['#a2582f', 'Cognac'], ['#c9a36f', 'Oak frame'], ['#2f4a33', 'Lamp green'], ['#5f9a55', 'Leaf green']],
    summaryHead: 'StyleRefresh dining room draft 2, my answers', about: 'About the dining room:',
    shot: c => { const want = c.table + '-' + c.seat, k = DIN_SHOTS.includes(want) ? want : DIN_SHOTS[0], [table, seat] = k.split('-');
      const says = (table === 'compact' ? 'a compact walnut table with four low-backed chairs' : 'a long walnut table with six low-backed chairs') + ' with ' + (seat === 'leather' ? 'cognac leather' : 'cream fabric') + ' seats';
      return { src: 'render/din2-' + k + '.jpg',
        alt: 'Rendered view of the dining room: ' + says + ' on a bare wood floor, in front of a walnut sideboard under one large framed drawing',
        pending: k === want ? '' : 'The picture for this combination is still rendering, so this one shows ' + says + '. The plan below follows the switches.' }; },
    vars: c => ({ '--long-o': c.table === 'compact' ? '0' : '1', '--compact-o': c.table === 'compact' ? '1' : '0', '--seat': c.seat === 'leather' ? '#a2582f' : '#d3c7ad' }),
  },
};
let room = 'living';
try { if (ROOMS[localStorage.getItem(ROOM_KEY)]) room = localStorage.getItem(ROOM_KEY); } catch (e) { /* storage may be unavailable */ }

/* ---------- data ---------- */
const { h, dbReady } = window.SR;
const PHOTOS = window.PHOTOS || [];
const BEDS = PHOTOS.filter(p => p.deck === 'bedroom'), DINS = PHOTOS.filter(p => p.deck === 'dining');
// living-room plates are numbers, bedroom plates are 'B' and a number, dining plates 'D' and a number
const photoOf = plate => (typeof plate === 'string' ? (plate[0] === 'D' ? DINS : BEDS)[Number(plate.slice(1)) - 1] : PHOTOS[plate - 1]);
let data = {}, db = null, failed = false, root = null;
const text = (v, n) => String(v == null ? '' : v).slice(0, n);
function clean(key, r) {
  if (!r || typeof r !== 'object') return null;
  const t = Number(r.t) || 0, R = Object.values(ROOMS).find(x => x.pre && key.startsWith(x.pre)) || ROOMS.living, base = key.slice(R.pre.length);
  if (base === 'choices') { const o = { t }; for (const [f, opts] of R.toggles) o[f] = opts[r[f]] ? r[f] : R.defaults[f]; return o; }
  if (base === 'brief') { const o = { t }; for (const [k] of R.brief) o[k] = text(r[k], 300); return o; }
  return { verdict: VERDICTS.some(v => v[0] === r.verdict) ? r.verdict : '', comment: text(r.comment, 2000), t };
}
const KEYS = Object.values(ROOMS).flatMap(R => [R.pre + 'overall', R.pre + 'choices', R.pre + 'brief', ...R.pieces.map(p => p.key)]);
function get(key) {
  if (!data[key]) data[key] = clean(key, {});
  return data[key];
}
function saveLocal() { try { localStorage.setItem(LS_KEY, JSON.stringify(data)); } catch (e) { /* storage may be unavailable */ } }
const writers = new Map(), timers = new Map();
function push(key) {
  if (!db) return;
  const w = writers.get(key) || { busy: false, dirty: false };
  writers.set(key, w);
  if (w.busy) { w.dirty = true; return; }
  w.busy = true;
  db.doc('design/' + key).set(JSON.parse(JSON.stringify(data[key]))).then(() => { failed = false; }, () => { failed = true; })
    .finally(() => { w.busy = false; if (w.dirty) { w.dirty = false; push(key); } status(); });
}
function save(key) { clearTimeout(timers.get(key)); get(key).t = Date.now(); saveLocal(); push(key); status(); }
function saveSoon(key) { clearTimeout(timers.get(key)); get(key).t = Date.now(); saveLocal(); timers.set(key, setTimeout(() => save(key), 700)); }
function status() {
  const el = document.getElementById('room-status'); if (!el) return;
  el.textContent = !db ? 'Your answers are saved in this browser only. Use the copy button at the bottom to send them to Claude.'
    : failed ? 'The last change did not save. It is kept in this browser and will be retried on your next change.'
    : 'Your answers save as you go. Claude reads them from here.';
}
async function connect() {
  const d = await dbReady;
  if (!d) { status(); return; }
  try {
    const snap = await d.collection('design').limit(100).get();
    db = d;
    const remote = {};
    for (const doc of snap.docs) if (KEYS.includes(doc.id)) { const c = clean(doc.id, doc.data()); if (c) remote[doc.id] = c; }
    for (const [k, r] of Object.entries(remote)) if (!data[k] || r.t >= data[k].t) data[k] = r;
    saveLocal();
    for (const k of KEYS) if (data[k] && data[k].t && (!remote[k] || data[k].t > remote[k].t)) push(k);
    if (root) build();
  } catch (e) { db = null; }
  status();
}

/* ---------- view ---------- */
function verdictRow(key, label) {
  const r = get(key);
  const row = h('div', { class: 'verdict', role: 'group', 'aria-label': label });
  for (const [v, name] of VERDICTS) row.append(h('button', { class: 'vbtn', 'data-v': v, 'aria-pressed': r.verdict === v,
    onclick: () => { r.verdict = r.verdict === v ? '' : v; save(key); row.querySelectorAll('.vbtn').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === r.verdict))); } }, name));
  return row;
}
const commentBox = (key, label, placeholder) => h('textarea', { id: 'c-' + key, 'aria-label': label, placeholder,
  oninput: e => { get(key).comment = e.target.value; saveSoon(key); }, onblur: () => { if (timers.get(key)) save(key); } }, get(key).comment);
function applyChoices() {
  const R = ROOMS[room], c = get(R.pre + 'choices'), s = document.getElementById('sketch'); if (!s) return;
  const shot = document.getElementById('render-img');
  if (shot) { const v = R.shot(c); shot.src = v.src; shot.alt = v.alt;
    const note = document.getElementById('render-pending'); if (note) { note.textContent = v.pending || ''; note.hidden = !v.pending; } }
  for (const [k, v] of Object.entries(R.vars(c))) s.style.setProperty(k, v);
}
function toggle(field, options, label) {
  const key = ROOMS[room].pre + 'choices', c = get(key);
  const g = h('div', { class: 'seg2', role: 'group', 'aria-label': label });
  for (const [v, name] of Object.entries(options)) g.append(h('button', { 'data-v': v, 'aria-pressed': c[field] === v,
    onclick: () => { c[field] = v; save(key); applyChoices(); g.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); } }, name));
  return h('div', { class: 'togglerow' }, h('span', { class: 'tl' }, label), g);
}
function summary() {
  const R = ROOMS[room], L = [R.summaryHead, ''];
  const c = get(R.pre + 'choices'); L.push(R.toggles.map(([f, opts, label]) => label + ': ' + opts[c[f]]).join('. ') + '.');
  const line = (name, r) => '- ' + name + ': ' + (r.verdict || 'no verdict') + (r.comment.trim() ? ' / ' + r.comment.trim() : '');
  L.push(line('Overall direction', get(R.pre + 'overall')));
  for (const p of R.pieces) L.push(line(p.n + ' ' + p.title, get(p.key)));
  L.push('', R.about);
  const brief = get(R.pre + 'brief');
  for (const [k, q] of R.brief) if (brief[k].trim()) L.push('- ' + q + ' ' + brief[k].trim());
  return L.join('\n');
}
function build() {
  const R = ROOMS[room], bk = R.pre + 'brief', ok = R.pre + 'overall';
  const sw = ([c, name]) => h('li', null, h('i', { style: 'background:' + c }), name);
  const box = h('textarea', { class: 'copybox', readonly: true, hidden: true, 'aria-label': 'Your answers as text' });
  const copy = h('button', { class: 'ghost', onclick: async () => { const t = summary();
    try { await navigator.clipboard.writeText(t); copy.textContent = 'Copied'; } catch (e) { box.hidden = false; box.value = t; box.select(); copy.textContent = 'Select the text below and copy it'; } } }, 'Copy my answers as text');
  const holder = h('div', { class: 'sketch' + (R.sketchClass ? ' ' + R.sketchClass : '') }); holder.innerHTML = R.sketch();   // static markup written above, no outside data
  const cards = R.pieces.map(p => h('article', { class: 'piece', id: 'piece-' + p.n },
    h('h3', null, h('span', { class: 'pn' }, String(p.n)), p.title),
    p.imgs ? h('div', { class: 'arts' }, p.imgs.map(([src, alt]) => h('img', { src, alt, loading: 'lazy' }))) : null,
    h('p', { class: 'spec' }, p.spec), h('p', { class: 'why' }, p.why),
    verdictRow(p.key, 'Verdict on ' + p.title), commentBox(p.key, 'Comment on ' + p.title, 'What would you change?')));
  const pick = h('div', { class: 'seg2 roomswitch', role: 'group', 'aria-label': 'Room' }, Object.entries(ROOMS).map(([id, r]) =>
    h('button', { 'aria-pressed': id === room, onclick: () => { if (id === room) return; room = id;
      try { localStorage.setItem(ROOM_KEY, id); } catch (e) { /* storage may be unavailable */ } build(); } }, r.name)));
  root.replaceChildren(h('div', { class: 'wrap room' },
    pick,
    h('p', { class: 'eyebrow' }, R.eyebrow),
    h('h2', { class: 'title' }, R.title),
    h('p', { class: 'lead' }, R.lead),
    R.rate && PHOTOS.some(p => p.deck === R.rateDeck) ? h('p', null, h('button', { class: 'ghost', onclick: () => { try { localStorage.setItem('stylerefresh.deck', R.rateDeck); } catch (e) { /* ignore */ } if (window.SR.setDeck) window.SR.setDeck(R.rateDeck); location.hash = 'rate'; } }, R.rate)) : null,
    h('p', { class: 'savenote', id: 'room-status' }),
    h('div', { class: 'evidence' }, R.evidence.map(([plate, quote]) => { const p = photoOf(plate);
      return h('figure', null, p ? h('img', { src: p.file, alt: 'Plate ' + plate, loading: 'lazy' }) : null, h('figcaption', null, quote, h('span', null, 'Plate ' + plate))); })),
    h('section', { class: 'steer' },
      h('div', null, h('h4', null, 'Building on'), h('p', null, R.on)),
      h('div', null, h('h4', null, 'Staying away from'), h('p', null, R.off))),
    h('h3', { class: 'sec' }, R.sec),
    h('div', { class: 'controls' }, R.toggles.map(([f, opts, label]) => toggle(f, opts, label))),
    h('figure', { class: 'render' }, h('img', { id: 'render-img', width: 1600, height: 1000 }),
      h('p', { class: 'savenote', id: 'render-pending', hidden: true }),
      h('figcaption', { class: 'cap' }, R.renderCap,
        R.walk ? h('a', { href: WALK, target: '_blank', rel: 'noopener' }, 'Walk around this room') : null, R.walk ? (R.walkNote || ' to see it from other angles.') : null)),
    holder,
    h('p', { class: 'cap' }, R.sketchCap),
    h('ul', { class: 'swatches' }, R.swatches.map(sw)),
    h('article', { class: 'piece overall' }, h('h3', null, 'The overall direction'),
      h('p', { class: 'spec' }, 'Before the details: is this the right kind of room?'),
      verdictRow(ok, 'Verdict on the overall direction'), commentBox(ok, 'Comment on the overall direction', 'Too safe? Too much? Missing something?')),
    h('h3', { class: 'sec' }, 'The pieces'),
    h('div', { class: 'pieces' }, cards),
    h('h3', { class: 'sec' }, 'What I still need to know'),
    h('p', { class: 'lead small' }, 'These decide sizes and the shopping list. Answer what you can.'),
    h('div', { class: 'brief' }, R.brief.map(([k, q, ph]) => h('div', null, h('label', { for: 'b-' + k }, q),
      h('input', { id: 'b-' + k, type: 'text', value: get(bk)[k], placeholder: ph, oninput: e => { get(bk)[k] = e.target.value; saveSoon(bk); }, onblur: () => { if (timers.get(bk)) save(bk); } })))),
    h('div', { class: 'callout' }, h('p', null, 'When you have gone through the cards, tell Claude in the chat. The next round turns the pieces you approve into real products with prices, sized to your room.'), h('p', null, copy), box)));
  root.querySelectorAll('.spot').forEach(s => { const go = () => { const card = document.getElementById('piece-' + s.dataset.n); if (!card) return;
      card.scrollIntoView({ behavior: 'smooth', block: 'center' }); card.classList.add('flash'); setTimeout(() => card.classList.remove('flash'), 1400); };
    s.addEventListener('click', go); s.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }); });
  applyChoices(); status();
}

try { const raw = JSON.parse(localStorage.getItem(LS_KEY) || '{}') || {}; for (const k of KEYS) { const c = raw[k] ? clean(k, raw[k]) : null; if (c) data[k] = c; } } catch (e) { data = {}; }
window.RoomDraft = { mount(el) { if (root) return; root = el; build(); } };
connect();
})();
