/* Room drafts view: the living room, the bedroom and the dining room, one shown at a time.
   Reads window.SR ({h, dbReady}) and window.PHOTOS from the main page.
   Verdicts and answers are stored one document per card under design/<key>; bedroom keys start with "bed-", dining keys with "din-".
   The furniture is what was ranked on the Pick pieces tab. Each room has a list of slots (the sofa, the coffee table, ...),
   and each slot a switch whose values '1' to '5' are the first- to fifth-ranked pieces (three categories were ranked four deep).
   The choices are stored under design/<pre>choices, one field per slot. The picture is put together by mix.js from pieces
   rendered one at a time, so every combination can be shown. A slot is [field, label, {value: name}, old], where old is
   the switch ('a' or 'b') that held it when each room had two switches: an answer saved then still reads.
   A card with `goods: [first id, second id, ...]` shows those products from goods.js. */
(() => {
'use strict';
const LS_KEY = 'stylerefresh.design.v1', ROOM_KEY = 'stylerefresh.room';
const VERDICTS = [['yes', 'Yes'], ['maybe', 'Not sure'], ['no', 'No']];
const LIV_SLOTS = [
  ['sofa', 'Sofa', { 1: 'New Standard, toffee', 2: 'Kendra, cognac', 3: 'Classic, ivory', 4: 'Kano, cognac', 5: 'Kirby, olive velvet', 6: 'New: Souvenir', 7: 'New: Huxley, cognac' }, 'a'],
  ['coffee', 'Coffee table', { 1: 'Iris', 2: 'Beam', 3: 'Swole', 4: 'Sino', 5: 'Open Plan', 6: 'New: Strut', 7: 'New: Plank' }, 'b'],
  ['chair', 'Lounge chair', { 1: 'Eim', 2: 'Addie', 3: 'Classic', 4: 'Lala', 6: 'New: New Standard', 7: 'New: Burr' }, 'b'],
];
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
  { key: 'sofa', n: 4, title: 'Sofa', goods: ['sofa-0', 'sofa-9', 'sofa-3', 'sofa-8', 'sofa-7'],
    spec: 'Your first pick is Blu Dot’s New Standard 92-inch sofa in toffee leather on black legs. Your second is Mid in Mod’s Kendra 84-inch sofa in cognac vegan leather, with a channel-stitched back. Your third is Thuma’s Classic sofa in ivory on a walnut frame, 80 inches wide. Your fourth is Mid in Mod’s Kano sofa in cognac leather, about 86 inches wide, with a button-tufted back and arms. Your fifth is Mid in Mod’s Kirby sofa in olive green velvet, 85 inches wide, with square arms and a bolster at each end. Use the Sofa switch above the picture to compare. The New Standard in the picture is Blu Dot’s own 3D model of the product. The Kendra, the Classic, the Kano and the Kirby are models I built from the stores’ photos and listed sizes.',
    why: 'You ranked these first to fifth of the ten sofas. Three of the five are the cognac leather you upvoted on plates 5, 22, 27 and 54, and the New Standard is the longest of them. In this leather it is also the most expensive piece in the three rooms. The Classic is the odd one out: pale fabric, not leather, at under a third of the price. The Kano is the only tufted one. The Kirby is the green alternative: your votes also favored moss sofas.' },
  { key: 'pillows', n: 5, title: 'Pillows',
    spec: 'Four, in colors taken from the poster: sage, slate blue, warbler yellow and one cream. On the ivory Classic sofa the cream one is rust instead.',
    why: 'Your pin on plate 31: “cohesive but contrasting pillows.” Pulling their colors from the poster ties the sofa to the wall, which is what you praised on plates 40 and 55. The rust pillow of the first draft is now cream, because rust disappears against toffee leather.' },
  { key: 'rug', n: 6, title: 'Rug',
    spec: 'Flat-woven wool, ivory with a faint pattern, about 6 × 9 feet. No pile.',
    why: '“Hate shag rugs!” You liked the flat rug on plate 17, and plate 1 had “too many lines”, so no stripes either.' },
  { key: 'table', n: 7, title: 'Coffee table', goods: ['coffee-3', 'coffee-5', 'coffee-2', 'coffee-4', 'coffee-1'],
    spec: 'Your first pick is Medley’s Iris oval coffee table in deep walnut, with a shelf under the top. Your second is Thuma’s Beam coffee table in walnut: two boards held apart by a block. Your third is Blu Dot’s Swole coffee table in walnut, a rounded top on four fat legs, 52 × 32 inches. Your fourth is Medley’s Sino large rectangular coffee table, 54 × 30 inches: a white stone top on a walnut box, with an open shelf under one end. Your fifth is Blu Dot’s Open Plan coffee table in walnut, 45 inches square, with a shelf under the top. Use the Coffee table switch above the picture to compare. The Swole and the Open Plan in the picture are Blu Dot’s own 3D models of the products. The other three are models I built from the stores’ photos. The Iris and the Beam are at sizes I estimated from them (about 54 × 28 inches and 48 × 24).',
    why: 'First to fifth of the six coffee tables you left in the running. The first three are plain walnut, like the table on plates 28 and 32, the Sino adds a stone top, and none is near the turned-stump tables you disliked on plate 50. The Open Plan is by far the deepest, so it stands about a foot further from the sofa, and the Swole a little further.' },
  { key: 'chair', n: 8, title: 'Lounge chair', goods: ['livingchair-3', 'livingchair-2', 'livingchair-5', 'livingchair-4'],
    spec: 'Your first pick is Medley’s Eim accent chair: a wood frame with spindles down the sides and loose cushions, shown in a mustard weave. Your second is EQ3’s Addie lounge chair in rust, with bent wood arms. Your third is Thuma’s Classic lounge chair in ivory, with wide flat wooden arms. Your fourth is Medley’s Lala chair in a green weave: an armchair upholstered all over, on tapered wooden legs, 33 inches wide and 37 deep. Use the Lounge chair switch above the picture to compare. All four in the picture are models I built from the stores’ photos.',
    why: 'All four of the lounge chairs you left in the running, in your order. The first three are low and show their wooden frame, like the chair on plate 32, and on plate 29 you liked “the curve of the chairs with the lamp and all the wood tones”. The Lala is the exception: upholstered all over and the largest of the four, so it stands a little further out.' },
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
    spec: 'Two. A tall variegated monstera (Monstera albo) beside the sofa, which you asked for in place of the bird of paradise, and one small plant on a shelf.',
    why: '“Wayyy too many plants” on plate 12, but you liked the leather against greenery on plate 22. One big plant gives that contrast.' },
  { key: 'tape', n: 13, title: 'A taped strip of field notes', hidden: true,
    spec: 'Not in the sketch. A changing row of 4 × 6 prints held up with paper tape near the door or a desk: recent sightings, postcards, a figure you like.',
    why: 'Your pin on plate 31: “The taped on photos with carpentry tape I sort of love.”' },
  { key: 'walls', n: 14, title: 'Walls',
    spec: 'Warm white on every wall.',
    why: 'The first draft offered a pale sage wall behind the sofa as an alternative. Your bedroom and dining-room votes then came out firmly for white walls, so this draft keeps to white in all three rooms. Say so on this card if you want the sage back. White needs no landlord.' },
];

const EVIDENCE = [
  [32, '“This one is sublime… Best I’ve seen in the deck so far.”'],
  [27, '“This again is the type of photo arrangement I love.”'],
  [22, '“Love the couch color and contrast with the greenery.”'],
  [17, '“I love the wall and sofa contrast with a flat rug.”'],
];

const BED_SLOTS = [
  ['bed', 'Bed', { 1: 'Marcel', 2: 'Classic', 3: 'Nook', 4: 'Lyra', 5: 'Leif platform', 6: 'New: Essential', 7: 'New: Ginny' }, 'a'],
  ['nightstand', 'Nightstands', { 1: 'Leif', 2: 'Avocado', 3: 'Atten', 4: 'Tromso', 5: 'Clad', 6: 'New: Series 11', 7: 'New: Lyra' }, 'b'],
  ['dresser', 'Dresser', { 1: 'Stadium', 2: 'Marcel', 3: 'Clad', 4: 'Stanley', 5: 'Series 11', 6: 'New: Shale', 7: 'New: Lyra' }, 'b'],
  ['chair', 'Reading chair', { 1: 'Adalyn', 2: 'Ridge', 3: 'Classic club', 4: 'Lunet', 6: 'New: Dandy', 7: 'New: Kaydan' }, 'b'],
  ['desk', 'Desk', { 1: 'Cursive', 2: 'Open Plan', 3: 'Kendall', 4: 'Render', 6: 'New: Session', 7: 'New: Open Plan large' }, 'b'],
];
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
  { key: 'bed-bed', n: 2, title: 'Bed', goods: ['bed-2', 'bed-4', 'bed-0', 'bed-6', 'bed-7'],
    spec: 'Queen. Your first pick is EQ3’s Marcel bed in walnut with the solid panel headboard. Your second is Thuma’s Classic bed in walnut with its wooden headboard. Your third is Blu Dot’s Nook bed in moss velvet: a low padded platform with a headboard that wraps round at the ends. Your fourth is Edloe Finch’s Lyra bed: a headboard and a low footboard of woven cane panels in a wooden frame. Your fifth is Edloe Finch’s Leif platform bed in oak veneer: a low platform wider than the mattress, 75 inches across, with a plain headboard. Use the Bed switch above the picture to compare. The Nook in the picture is Blu Dot’s own 3D model of the product. The other four are models I built from the stores’ photos. The store lists no assembled size for the Lyra, so I drew it as a standard queen frame with a 46-inch headboard.',
    why: 'You ranked these first to fifth of the ten beds. On B21 you wrote that you already have a headboard, and all five come with their own. The Lyra is the only one with a footboard, and the duvet hangs over it. The Leif’s platform is 15 inches wider than the mattress, so with it the nightstands stand against the edge of the platform, about 4 inches further out than beside the other beds. The Nook’s platform is 8 inches off the floor, so its mattress sits about 3 inches lower than on the others, and it is the one piece of colored upholstery in a room you wanted white. If yours is staying, say so on this card and I will look at the same frames without one.' },
  { key: 'bed-bedding', n: 3, title: 'Bedding',
    spec: 'Plain white cotton: duvet, sheets and two sleeping pillows. One poppy-orange knit throw folded across the foot.',
    why: 'White bedding is what lets the pillows and paintings carry the color on B12. You disliked the patterned bedspread on B10 and the paisley pillow on B7, so nothing here has a print. The throw comes from your pin on B6, “A couple of high contrast bed pieces is nice”, and its color is the poppies in the left painting. Mark this card No if you would rather leave it off.' },
  { key: 'bed-pillows', n: 4, title: 'Pillows',
    spec: 'Two 20-inch squares in mustard linen, two in deep green velvet, and one long mustard velvet pillow in front.',
    why: 'Your pin on B12: “I adore the contrasting pillows that match the paintings.” The green is the oaks and the mustard is the hills in the two paintings. If you change the paintings, these change with them.' },
  { key: 'bed-lamps', n: 5, title: 'Green dome lamps',
    spec: 'Three small table lamps in dark green glaze with a dome shade and brass fittings, about 14 inches high. One on each nightstand and one on the dresser. Warm bulbs.',
    why: 'Your pin on B12: “The choice of lamp is incredible too.” This is that lamp. The one on the dresser puts light on the other side of the room, since B15 and B32 were too dark for you.' },
  { key: 'bed-nightstands', n: 6, title: 'Nightstands', goods: ['nightstand-6', 'nightstand-7', 'nightstand-4', 'nightstand-9', 'nightstand-1'],
    spec: 'A matching pair, one on each side of the bed. Your first pick is Edloe Finch’s Leif nightstand in oak veneer: an open shelf over one drawer. The store lists it as 16 inches wide and 25½ deep, which I have read the other way round, 25½ across the front, to match its photo. Your second is Avocado’s Mid-Century Modern nightstand in walnut. Your third is Medley’s Atten nightstand in walnut, 20 inches square and 26 high, with an open shelf over a drawer. Your fourth is Mid in Mod’s Tromso nightstand in walnut, with two drawers and brass pulls, 23 inches wide and 22 high. Your fifth is Blu Dot’s Clad nightstand: two walnut drawers in a dark steel wrap, 24 inches wide and 23 high. Use the Nightstands switch above the picture to compare. The Clad in the picture is Blu Dot’s own 3D model of the product. The other four are models I built from the stores’ photos.',
    why: 'First to fifth of the ten nightstands. The last draft had a nightstand on one side and a small round table on the other. You ranked nightstands and no side table, so this one has a pair. The Leif is oak, paler than the walnut bed.' },
  { key: 'bed-bench', n: 7, title: 'Bench at the foot of the bed',
    spec: 'Walnut with a woven seat, about 48 inches long and 18 inches high.',
    why: 'Your pin on B5: “I like a seat at the foot of the bed.” A bench does that in very little floor space, and it is somewhere to put on shoes.' },
  { key: 'bed-chair', n: 8, title: 'Reading chair', goods: ['bedchair-3', 'bedchair-1', 'bedchair-2', 'bedchair-4'],
    spec: 'In the corner between the window and the bed, turned toward the room. Your first pick is Edloe Finch’s Adalyn lounge chair in the pale “Swan” fabric, on an angled wood frame. Your second is Medley’s Ridge accent chair, shown in gray. Your third is Thuma’s Classic club chair in ivory on walnut, which at 35 inches wide is the bulkiest of the four. Your fourth is Mid in Mod’s Lunet accent chair in faux leather, shown in olive green, with a thick wooden arch for each arm. Use the Reading chair switch above the picture to compare. All are models I built from the stores’ photos.',
    why: 'All four of the bedroom chairs you left in the running, in your order. On B3 you wrote that the couch “should be replaced by lounging chair for reading”. It sits by the window for daylight.' },
  { key: 'bed-desk', n: 9, title: 'Desk', goods: ['desk-0', 'desk-1', 'desk-4', 'desk-9'],
    spec: 'Against the window wall, under the window. Your first pick is Blu Dot’s Cursive desk in walnut, 64 inches wide, with a drawer pedestal at one end. Your second is Blu Dot’s Open Plan small desk in walnut, 42 inches wide. Your third is EQ3’s Kendall desk, a walnut-veneer top on a thin black steel frame, 54 × 30 inches. Your fourth is Mid in Mod’s Render writing desk, shown in an oak finish, 39½ inches wide and 23 deep, with two drawers and a raised shelf along the back. Use the Desk switch above the picture to compare. The two Blu Dot desks in the picture are Blu Dot’s own 3D models of the products, so their sizes are exact. The Kendall and the Render are models I built from the stores’ photos and listed sizes. The chair at the desk is a Piper dining chair, your first pick for the dining room.',
    why: 'You ranked bedroom desks, so the low bookshelf of the last draft has made way for one, and the books can go on the living-room shelves. In the assumed room the Cursive leaves a little under 3 feet between its edge and the bed. The Open Plan leaves about 3½ feet. The Kendall is the deepest of the four at 30 inches and leaves about 2¾ feet. The Render is the smallest and leaves about 3⅓ feet.' },
  { key: 'bed-plants', n: 10, title: 'Plants',
    spec: 'One small plant in a white pot on the desk, in the window light. A few cut leaves in a white vase on the dresser.',
    why: 'On B19 you wrote “A little too white but I like the plants”. In the living-room deck a crowd of plants was too much for you, so this stops at one pot.' },
  { key: 'bed-rug', n: 11, title: 'Rug',
    spec: 'Flat-woven wool in ochre with a narrow cream border, about 7 × 8 feet, under the lower half of the bed and the bench.',
    why: 'B12 has a rug in this color, and it answers “A little too white” on B19 by warming the whole floor. It is flat because of what you said about shag rugs in the first deck.' },
  { key: 'bed-dresser', n: 12, title: 'Dresser', goods: ['dresser-4', 'dresser-3', 'dresser-0', 'dresser-9', 'dresser-1'],
    spec: 'On the wall opposite the window, past the foot of the bed. Your first pick is EQ3’s Stadium double dresser in the oak finish, with woven cane set into the drawer fronts. Your second is EQ3’s Marcel double dresser in walnut, from the same range as the Marcel bed. Your third is Blu Dot’s Clad 4 drawer dresser: walnut drawers in a dark steel wrap on steel legs, 72 inches wide. Your fourth is Mid in Mod’s Stanley six-drawer dresser in walnut, with reeded drawer fronts, 56 inches wide and 33 high. Your fifth is Blu Dot’s Series 11 six-drawer dresser in walnut on a black steel base, also 56 inches wide. On top: a green lamp, the vase and a short stack of books. Use the Dresser switch above the picture to compare. The Clad and the Series 11 in the picture are Blu Dot’s own 3D models of the products. The other three are models I built from the stores’ photos. The Stadium and the Marcel are at widths I estimated from them (about 63 and 66 inches).',
    why: 'First to fifth of the ten dressers. With the Leif nightstands, the Stadium brings a second, paler wood into the room. If you would rather all the wood matched, the other four are walnut. The Stanley and the Series 11 are the narrowest, and the Stanley is the tallest. The Clad is the widest, and in the assumed room its near end reaches about 10 inches past the foot of the bed, with about 9 inches between them.' },
  { key: 'bed-cajal', n: 13, title: 'One Cajal drawing',
    imgs: [['art/cajal-purkinje-pigeon.jpg', 'Cajal’s drawing of Purkinje cells in the pigeon cerebellum']],
    spec: 'Cajal’s Purkinje cells of the pigeon cerebellum, printed at about 9 × 13 inches in a wide mat and a thin gilt frame, 18 × 22 inches overall, above the dresser. It hangs centered on whichever dresser is chosen.',
    why: 'B12 has a small sepia print of a tree in a wide mat and a gilt frame. A Purkinje cell has the same branching shape and the subject is yours, so the room keeps one piece of neurobiology. The birds stay in the living room. If you miss them here, the two Audubon plates from the first draft would fit this spot or the wall beside the window.' },
  { key: 'bed-shade', n: 14, title: 'Window shade',
    spec: 'A white roller shade fitted inside the window frame. A blackout version looks the same from inside.',
    why: 'You pinned “I don’t like curtains like this” on B10, and B12 has a plain roller shade. It also leaves the wall under the window free for the desk.' },
  { key: 'bed-walls', n: 15, title: 'Walls',
    spec: 'Warm white on all four walls. No accent wall.',
    why: 'The room you called perfect has white walls, and you voted down the gray, blue, green and teal ones. B9, with its terracotta walls, is the one colored room you upvoted, so say so on this card if you want to try that instead. The pale sage option from the first draft is gone. White needs no landlord.' },
];
const DIN_SLOTS = [
  ['table', 'Table', { 1: 'Keeps, 100 in', 2: 'Danu, 84 in', 3: 'Adira, 87 in', 4: 'Alpine, 63 in', 5: 'Pillar, 80 in', 6: 'New: Second Best, 76 in' }, 'a'],
  ['chairs', 'Chairs', { 1: 'Piper', 2: 'Studio', 3: 'Malone', 4: 'Dinah', 5: 'Nora', 6: 'New: Mabel' }, 'b'],
  ['sideboard', 'Sideboard', { 1: 'Plank', 2: 'Render', 3: 'Shale', 4: 'Harlan', 5: 'Emilia', 6: 'New: Clad', 7: 'New: Fortitude' }, 'b'],
];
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
    spec: 'Cajal’s drawing of the hippocampus, printed large in a wide cream mat and a thin oak frame, 42 × 33 inches overall, centered over the sideboard with its bottom edge about 19 inches above the top.',
    why: 'The first draft had four frames in this room. You voted down eight of the nine rooms labelled “art by the table”, including the grid of frames on D24, and the rooms you upvoted have one quiet picture or a single wall hanging (D51, D62, D74, D31). So this is one piece, in ink on cream, in a wood frame instead of black or gilt. This drawing is also in the living-room gallery at a small size. If you would rather not see it twice, say so on this card and I will pick another Cajal.' },
  { key: 'din-table', n: 2, title: 'Dining table', goods: ['dtable-0', 'dtable-3', 'dtable-7', 'dtable-9', 'dtable-4'],
    spec: 'Your first pick is Blu Dot’s Keeps dining table in walnut, at the 100-inch length its card showed. Your second is Medley’s Danu table in deep walnut at 84 inches, with rounded corners and splayed legs. Your third is Mid in Mod’s Adira table in walnut, 87 × 39 inches, a plain top on four tapered legs. Your fourth is Mid in Mod’s Alpine large table in walnut, 63 × 35 inches, on four tapered legs that lean outward. Your fifth is Thuma’s Pillar table in walnut at 80 inches, a plain top on two wide slab legs. Use the Table switch above the picture to compare. The Keeps in the picture is Blu Dot’s own 3D model of the product, 100 × 45 inches. The Danu, the Adira, the Alpine and the Pillar are models I built from the stores’ photos.',
    why: 'Your pin on D77: “I do like a sturdy long wooden table but I don’t know I have the space.” You then ranked a 100-inch table first, and ruled out all four round ones. In the assumed 13 × 11½ foot room the 100-inch Keeps fits with three chairs along each side. That leaves about 28 inches at each end, and about 3 feet between the table and the sideboard and the same on the other side, which is snug. The Alpine is the short one: at 63 inches it takes two chairs along each side and one at each end, with nearly 4 feet from each end of the table to the wall. Blu Dot also makes the Keeps at 76 inches and publishes a model of that one too, so say so on this card if you want to see it.' },
  { key: 'din-chairs', n: 3, title: 'Dining chairs', goods: ['dchair-8', 'dchair-4', 'dchair-7', 'dchair-6', 'dchair-5'],
    spec: 'Six: three along each side of the table, or two along each side and one at each end of the 63-inch Alpine. Your first pick is Mid in Mod’s Piper dining chair in walnut, sold in pairs, with a curved back panel and a wooden seat. Your second is Thuma’s Studio dining chair in walnut. Your third is Mid in Mod’s Malone arm chair in dark walnut, sold in pairs, with a padded seat and a padded back rest in gray. Your fourth is Mid in Mod’s Dinah wishbone chair in walnut, sold in pairs, with a bent rail that is back and arms in one and a padded seat. Your fifth is Edloe Finch’s Nora chair, sold in pairs: a cantilevered frame of chromed steel tube with a white bouclé seat and a cane back. Use the Chairs switch above the picture to compare. All five are models I built from the stores’ photos.',
    why: 'First to fifth of the six dining chairs you left in the running. The first two are low, all wood and open under the back, which is what you pinned on D51, D67 and D74, and neither has a padded seat. The Malone is open under the back too, but its seat and back are padded and it has arms, so it is 2 to 3 inches wider and 3 to 5 deeper than the first two. The Dinah is open-backed like the first two, has a padded seat, and is the widest at nearly 23 inches. The Nora is the only one on a steel frame.' },
  { key: 'din-sideboard', n: 4, title: 'Sideboard', goods: ['sideboard-3', 'sideboard-8', 'sideboard-1', 'sideboard-7', 'sideboard-6'],
    spec: 'Your first pick is EQ3’s Plank dining sideboard in walnut at the standard width, with a slatted sliding door over one half and open shelves in the other. Your second is Mid in Mod’s Render sideboard, with four fluted doors, about 71 inches wide. Your third is Blu Dot’s Shale credenza in walnut, with four drawers and one door, 52 inches wide and 36 high. Your fourth is Mid in Mod’s Harlan sideboard in walnut, 67 inches wide: an oval with reeded doors round its ends and a slatted door in the middle. Your fifth is Medley’s Emilia two-door cabinet in walnut, 40 inches wide and 29 high. Use the Sideboard switch above the picture to compare. The Shale in the picture is Blu Dot’s own 3D model of the product. The other four are models I built from the stores’ photos. I estimated the Plank at about 48 inches wide and 32 high.',
    why: 'First to fifth of the ten sideboards. D51, D52 and D55 all have a wooden sideboard against the wall by the table. The Plank and the Shale are narrower and taller than the Render, so with them the two books come off the top and the small frame stands nearer the middle. The Shale is the tallest, so the drawing hangs 4 to 6 inches higher than over the others. The Harlan is nearly as long and as low as the Render, so it keeps the books. The Emilia is the narrowest of the five, so the lamp, the bowl and the small frame fill its top.' },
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
    spec: 'One white vase with a few large leaves or branches on the table. On the sideboard: a low wooden bowl of pears and, on the longer Render, two books.',
    why: 'A vase of branches is the centerpiece on D77, D81, D83 and D51. The bowl of lemons from the first draft is gone, since every room labelled colorful went down.' },
  { key: 'din-shade', n: 11, title: 'Window shade',
    spec: 'A white roller shade fitted inside the window frame, as in the bedroom.',
    why: 'You pinned “I don’t like curtains like this” on B10. The rooms you upvoted here have bare windows or thin white sheers, and the heavy drapes went down (D4, D65, D92).' },
  { key: 'din-walls', n: 12, title: 'Walls',
    spec: 'Warm white on all four walls.',
    why: 'Most of the rooms you upvoted are white, and all six rooms labelled dark went down. The exception is D51, which has sage green walls, and it is one of the rooms you pinned. If you want to try sage here, say so on this card. White needs no landlord.' },
  { key: 'din-bench', n: 13, title: 'Corner bench instead of some chairs', goods: ['nook-0', 'nook-10', 'nook-17'], plain: true,
    spec: 'An L-shaped padded bench in the corner by the window, with a table on one slim post in front of it (see the next card) and one pair of chairs on the open sides, your first-ranked Piper unless you switch them. The table stands about 24 to 26 inches from the back cushion and at least 5 inches clear of the seat, so a person can sit down and slide along. With the two tables you kept it is drawn in to 16½ inches, where it would be once someone is sitting there. The four you asked to see are in the second picture above: the Rosin in green, the Elliot in cream, the Chesnee in beige and the Nalaya in olive. The Nalaya has no photo here because Wayfair does not let a program open its pages.',
    why: 'You said you love the Rosin nearly exactly as it is: upholstered, with wood, and a match for the walnut and cognac in the other rooms. A bench this size seats about four, so one pair of chairs is enough and the corner takes up less of the room than chairs all round.' },
  { key: 'din-post', n: 14, title: 'Table for the corner bench', goods: ['post-1', 'post-0', 'post-2', 'post-3', 'post-4', 'post-5'], plain: true,
    spec: 'The two you kept are Modway’s Lippa, a 48-inch round in solid mango wood, and a pull-out oval: a 42-inch round that opens to 58 inches on a slim metal stem, painted brown here to match the legs of the Rosin. Both can be seen beside the Rosin with each of the six pairs of chairs in the second picture above. The oval has no photo on this card, but the link below shows it. It is sold without a maker’s name, for about $300 to $370 where I saw a price, with a black stem. Both are for the corner benches only, like the five below. The Hendrick, the Lippa and the Marla are wood from top to foot, Article’s in smoked oak and Poly & Bark’s in black walnut. The other three have a walnut-colored top on a black metal stem. The stems are about 2 to 3¼ inches thick at the narrowest, measured from the photos. The five can be switched in beside each bench too, with the Piper chairs.', more: ['See the pull-out oval at Walmart', 'https://www.walmart.com/ip/57-87-Walnut-Round-Extendable-Dining-Table-4-6-Modern-Dining-Table-Tulip-Table-MDF-Tabletop-Metal-Pedestal-Modern-Oval-Dining-Table-Mid-Century-Coffe/21762124177'],
    why: 'You asked for posts that are narrow and leave the seats easy to reach. Four corner legs stand exactly where you slide in, and so does a wide wooden cone or drum, so those are out. What is left on the floor here is a flat round foot, 20 to 27 inches across, under the middle of the table. The Hendrick is the one that appears to be in your photo of the Rosin. You were worried that the Lippa sticks out too far into the room: it goes 13 inches past the short side of the Rosin, and the pull-out oval 7, closed or open, because it only grows sideways. Of all of them the Lippa oval is the shallowest at 27½ inches.' },
];
// the corner benches asked for on 1 January 2027, each rendered whole with each of six tables on a slim post and a pair of
// Piper chairs. render/nook-<bench>.jpg holds a bench's six pictures one under the other, 1440 x 900 each: `row` in DIN_POSTS.
// The two tables kept on 2 January are rendered with the Rosin and all six pairs of chairs: render/corner-<table>.jpg holds a
// table's six pictures, in the order of DIN_PAIRS. `set` names the file, `far` is how far the table and each pair of chairs
// reach, in inches: out from the wall behind the bench, and along it from the window wall (the lines scene_seated.py prints)
const DIN_BENCHES = {
  1: ['Rosin', 'Article’s Rosin in Welsh green on smoked oak', 'built from your photo and Article’s listed size, 75 × 57 inches'],
  2: ['Elliot', 'Castlery’s Elliot in cream chenille on blonde oak', 'built from Castlery’s photos and listed size, 77 × 55 inches'],
  3: ['Chesnee', 'Wade Logan’s Chesnee in beige with buttoned backs', 'built from your screenshot. I could not find its size, so it is drawn at about 67 × 67 inches, judged from the photo'],
  4: ['Nalaya', 'George Oliver’s Nalaya in olive green chenille', 'built from Wayfair’s listed size, 74 × 53 inches, its tapered oak legs and its fabric. I could not open a photo of it, so the shape of its back and cushions is my guess'],
};
const LIPPA = 'Modway’s Lippa in solid mango wood, walnut finish', OVAL = 'the store’s photos and listed size, with the black stem painted brown';
const DIN_POSTS = [   // button, name in the caption, what the model was built from
  { name: 'Lippa wood', full: LIPPA, from: 'Modway’s photos and listed size', row: 1, set: 'lippa', far: [[85, 94], [84, 92], [90, 99], [88, 96], [85, 93], [88, 97]] },
  { name: 'Pull-out oval, closed', full: 'the pull-out oval closed to a 42-inch round', from: OVAL, set: 'oval-closed', far: [[79, 88], [78, 87], [84, 93], [82, 90], [79, 87], [82, 91]] },
  { name: 'Pull-out oval, open', full: 'the pull-out oval opened to 58 inches', from: OVAL, set: 'oval-open', far: [[80, 103], [79, 102], [85, 108], [83, 106], [80, 103], [83, 106]] },
  { name: 'Hendrick', full: 'Article’s Hendrick table, smoked oak from top to foot', from: 'the photo you sent and Article’s listed size', row: 0 },
  { name: 'Marla', full: 'Poly & Bark’s Marla table in black walnut with a brass ring', from: 'Poly & Bark’s photo and listed size', row: 2 },
  { name: 'Lippa round', full: 'Modway’s round Lippa, a solid wood top on a black stem', from: 'Modway’s photos and listed size', row: 3 },
  { name: 'Lippa oval', full: 'Modway’s oval Lippa, walnut veneer on a black stem', from: 'Modway’s photos and listed size', row: 4 },
  { name: 'Tulip 42', full: 'English Elm’s 42-inch tulip table, a walnut-finish top on a black stem', from: 'the store’s photo and listed width; its height is my guess', row: 5 },
];
const DIN_PAIRS = ['Piper', 'Studio', 'Malone', 'Dinah', 'Nora', 'Mabel'];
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
function bedPlan(c) {
  const U = 393.7, W = 3.9624, D = 3.8, BX = 2.31, GREEN = '#2f4a33', MUSTARD = '#c2932f', BRASS = '#b48a45', LEAF = '#5f9a55';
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
  const spot = (k, x, y) => `<g class="spot" data-n="${k}" tabindex="0" role="button" aria-label="Piece ${k}"><circle cx="${n(x)}" cy="${n(-y)}" r="27"/><text x="${n(x)}" y="${n(-y) + 8}" text-anchor="middle">${k}</text></g>`;
  const art = rect(BX - 0.72, 0.012, BX - 0.04, 0.062, '#c9a24c') + rect(BX + 0.04, 0.012, BX + 0.72, 0.062, '#c9a24c');
  const rug = rect(BX - 1.05, -3.4, BX + 1.05, -0.9, '#ddd3bd') + rect(BX - 0.98, -3.33, BX + 0.98, -0.97, '#b8923f');
  const pillow = (x, y, w, d, fill, rot) => `<rect x="${n(x - w / 2)}" y="${n(-y - d / 2)}" width="${n(w)}" height="${n(d)}" rx="22" fill="${fill}" stroke="rgba(0,0,0,.18)" stroke-width="2" transform="rotate(${rot} ${n(x)} ${n(-y)})"/>`;
  // the bed: the Leif platform is 75 in wide and stands out round the mattress; the others are a frame a little wider than it
  const EDGE = ' stroke="rgba(0,0,0,.22)" stroke-width="3"';      // oak is close to the colour of the floor
  const wide = c.bed === '5', FRAME = { 1: WOOD, 2: WOOD, 3: '#66704a', 4: '#b98a56', 5: OAK, 6: WOOD, 7: '#7a5533' }[c.bed];
  const bed = (wide ? rect(BX - 0.9525, -2.20, BX + 0.9525, -0.01, FRAME, 'rx="8"' + EDGE)
      : rect(BX - 0.84, -0.09, BX + 0.84, -0.01, FRAME, 'rx="6"' + EDGE) + rect(BX - 0.83, -2.16, BX + 0.83, -0.09, FRAME, 'rx="8"' + EDGE)) +
    rect(BX - 0.77, -2.10, BX + 0.77, -0.09, '#f1eee6', 'rx="26" stroke="rgba(0,0,0,.16)" stroke-width="2"') +
    `<path d="M${n(BX - 0.77)} ${n(0.98)} H${n(BX + 0.77)}" stroke="rgba(0,0,0,.12)" stroke-width="3"/>` +
    rect(BX - 0.80, -2.0, BX + 0.80, -1.56, '#b4552d', 'rx="12"') +
    pillow(BX - 0.37, -0.33, 0.68, 0.40, '#fbfaf6', 0) + pillow(BX + 0.37, -0.33, 0.68, 0.40, '#fbfaf6', 0) +
    pillow(BX - 0.28, -0.50, 0.48, 0.30, MUSTARD, -4) + pillow(BX + 0.28, -0.50, 0.48, 0.30, MUSTARD, 5) +
    pillow(BX - 0.33, -0.70, 0.48, 0.30, GREEN, 6) + pillow(BX + 0.33, -0.70, 0.48, 0.30, GREEN, -5) +
    pillow(BX - 0.02, -0.90, 0.62, 0.24, MUSTARD, -2);
  const bench = rect(BX - 0.61, -2.632, BX + 0.61, -2.252, WOOD, 'rx="6"') + rect(BX - 0.57, -2.60, BX + 0.57, -2.285, '#dccba2', 'rx="4"');
  // the four other slots. Nightstand: width, depth, wood. Dresser: width, depth, wood. Desk: width, depth, centre, how far its chair stands off centre, wood.
  // Reading chair: seat colour, where it stands, how much wider than the others it is drawn.
  const [nw, nd, nwood] = { 1: [0.648, 0.406, OAK], 2: [0.61, 0.46, WOOD], 3: [0.508, 0.508, WOOD], 4: [0.584, 0.394, WOOD], 5: [0.61, 0.457, WOOD], 6: [0.612, 0.422, WOOD], 7: [0.635, 0.483, '#b98a56'] }[c.nightstand];
  const [dw, dd, dwood] = { 1: [1.60, 0.48, OAK], 2: [1.68, 0.50, WOOD], 3: [1.83, 0.457, WOOD], 4: [1.42, 0.45, WOOD], 5: [1.422, 0.533, WOOD], 6: [1.83, 0.528, WOOD], 7: [0.914, 0.483, '#b98a56'] }[c.dresser];
  const tallD = c.dresser === '7';      // the Lyra dresser: no lamp, and the drawing hangs beside it
  const [kw, kd, ky, kc, kwood] = { 1: [1.63, 0.73, -2.72, 0.30, WOOD], 2: [1.07, 0.51, -2.50, 0, WOOD], 3: [1.372, 0.762, -2.72, 0, WOOD], 4: [1.003, 0.584, -2.55, 0, OAK], 6: [1.27, 0.635, -2.68, 0, WOOD], 7: [1.372, 0.635, -2.72, 0, WOOD] }[c.desk];
  const [seat, lx, ly, lk] = { 1: ['#d9d5cc', 0.60, -1.08, 1], 2: ['#8a9292', 0.60, -1.08, 1], 3: ['#e4ded0', 0.66, -1.12, 1.2], 4: ['#6a6645', 0.60, -1.08, 1], 6: ['#a7703c', 0.69, -1.16, 1.2], 7: ['#b5ad9e', 0.69, -1.16, 1.2] }[c.chair];
  const xl = BX - (wide ? 0.9725 : 0.882) - nw / 2, xr = BX + (wide ? 0.9725 : 0.862) + nw / 2, yc = -(D - 0.08 - dw / 2), xt = W - 0.015 - dd / 2, fy = tallD ? yc + dw / 2 + 0.50 : yc - 0.08, vy = tallD ? yc + 0.16 : yc - 0.05;
  const stand = x => rect(x - nw / 2, -0.03 - nd, x + nw / 2, -0.03, nwood, 'rx="4"' + EDGE);
  const lounge = `<g transform="translate(${n(lx)} ${n(-ly)}) rotate(-48) scale(${lk} 1)"><rect x="-140" y="-165" width="280" height="330" rx="18" fill="${WOOD}"/>` +
    `<rect x="-112" y="-158" width="224" height="92" rx="24" fill="${seat}"/><rect x="-112" y="-70" width="224" height="222" rx="26" fill="${seat}" stroke="rgba(0,0,0,.15)" stroke-width="2"/>` +
    `<rect x="-140" y="-80" width="24" height="230" rx="8" fill="${WOOD_DK}"/><rect x="116" y="-80" width="24" height="230" rx="8" fill="${WOOD_DK}"/></g>`;
  const deskChair = `<g transform="translate(${n(kd + 0.20)} ${n(-ky + kc)}) rotate(78)"><rect x="-88" y="-84" width="176" height="168" rx="20" fill="${WOOD}"/>` +
    `<path d="M-84 -76 Q0 -100 84 -76" stroke="${WOOD_DK}" stroke-width="16" fill="none" stroke-linecap="round"/></g>`;
  const others = rect(W + 0.012, fy - 0.225, W + 0.062, fy + 0.225, '#c9a24c') +
    stand(xl) + lamp(xl + 0.12, -0.03 - nd / 2 + 0.04) + disc(xl - 0.15, -0.03 - nd / 2 - 0.08, 0.05, '#dfe5e2', 'stroke="#7e908c" stroke-width="4"') +
    stand(xr) + lamp(xr - 0.12, -0.03 - nd / 2 + 0.04) + rect(xr + 0.04, -0.03 - nd / 2 - 0.10, xr + 0.22, -0.03 - nd / 2 + 0.04, '#b45f3c') +
    rect(xt - dd / 2, yc - dw / 2, xt + dd / 2, yc + dw / 2, dwood, 'rx="4"' + EDGE) + (tallD ? '' : lamp(xt + 0.04, yc + dw / 2 - 0.24)) +
    disc(xt + 0.02, vy, 0.07, '#f3f0e8') + leaves(xt + 0.02, vy, 0.16) +
    rect(xt - 0.11, yc - dw / 2 + 0.17, xt + 0.07, yc - dw / 2 + 0.31, '#51626b') + rect(xt - 0.09, yc - dw / 2 + 0.18, xt + 0.05, yc - dw / 2 + 0.30, '#c9b68f') +
    rect(0.02, ky - kw / 2, 0.02 + kd, ky + kw / 2, kwood, 'rx="4"' + EDGE) + deskChair +
    disc(0.20, ky + kw / 2 - 0.22, 0.09, '#f3f0e8') + leaves(0.20, ky + kw / 2 - 0.22, 0.13) +
    rect(0.15, ky - kw / 2 + 0.19, 0.33, ky - kw / 2 + 0.33, '#51626b') + rect(0.17, ky - kw / 2 + 0.20, 0.31, ky - kw / 2 + 0.32, '#c9b68f') +
    lounge +
    spot(5, xl + 0.12, -0.03 - nd / 2 + 0.04) + spot(6, xr + 0.10, -0.03 - nd - 0.10) + spot(8, lx, ly) + spot(9, 0.02 + kd / 2, ky - 0.12) +
    spot(10, 0.20, ky + kw / 2 - 0.22) + spot(12, xt, tallD ? yc - 0.10 : yc - 0.32) + spot(13, W + 0.03, fy);
  const spots = spot(1, BX, 0.04) + spot(2, BX + 0.70, -0.05) + spot(3, BX + 0.30, -1.30) + spot(4, BX, -0.62) + spot(7, BX, -2.44) +
    spot(11, BX - 0.86, -3.12) + spot(14, -0.02, -1.36) + spot(15, 2.2, -3.84);
  return `<svg id="sketch" class="plan" viewBox="-96 -72 ${n(W) + 168} ${n(D) + 190}" role="img" aria-label="Floor plan of the bedroom: the bed against the top wall with two paintings above it and a nightstand on each side, a reading chair in the corner by the window, a desk and its chair under the window on the left wall, a bench at the foot of the bed on an ochre rug, and a dresser on the right wall">
  <rect x="-96" y="-72" width="${n(W) + 168}" height="${n(D) + 190}" fill="#fbf9f3"/>
  ${room}${rug}${art}${bed}${bench}${others}${spots}
</svg>`;
}

/* ---------- the dining room plan: seen from above, sideboard wall at the top. Positions are in metres, as in render/scene_dining.py ---------- */
function dinPlan(c) {
  const U = 393.7, W = 3.9624, D = 3.5, TX = W / 2, TY = -1.95, GREEN = '#2f4a33', BRASS = '#b48a45', LEAF = '#5f9a55';
  const n = v => Math.round(v * U);
  const rect = (x0, y0, x1, y1, fill, more) => `<rect x="${n(x0)}" y="${n(-y1)}" width="${n(x1 - x0)}" height="${n(y1 - y0)}" fill="${fill}" ${more || ''}/>`;   // y0 is the edge nearer the viewer
  const disc = (x, y, r, fill, more) => `<circle cx="${n(x)}" cy="${n(-y)}" r="${n(r)}" fill="${fill}" ${more || ''}/>`;
  const leaves = (x, y, r, k) => Array.from({ length: k }, (_, i) => i * 360 / k).map(a => `<ellipse cx="${n(x)}" cy="${n(-y) - n(r * 0.55)}" rx="${n(r * 0.26)}" ry="${n(r * 0.5)}" fill="${LEAF}" transform="rotate(${a + 12} ${n(x)} ${n(-y)})"/>`).join('');
  // a chair seen from above: yaw is the scene's, 0 when the chair faces the viewer with its back to the top wall
  const [out, seatFill] = { 1: [0.085, '#9a6a48'], 2: [0.085, '#9a6a48'], 3: [0.14, '#8d8f8c'], 4: [0.16, '#a39a8c'], 5: [0.10, '#ecebe6'], 6: [0.13, '#9a6a48'] }[c.chairs];   // how far a chair stands out from the table, and its seat
  const chair = (x, y, yaw) => `<g transform="translate(${n(x)} ${n(-y)}) rotate(${-yaw})"><rect x="-88" y="-84" width="176" height="168" rx="20" fill="${seatFill}" stroke="rgba(0,0,0,.2)" stroke-width="2"/>` +
    `<path d="M-84 -76 Q0 -100 84 -76" stroke="${WOOD_DK}" stroke-width="16" fill="none" stroke-linecap="round"/></g>`;
  const spot = (k, x, y) => `<g class="spot" data-n="${k}" tabindex="0" role="button" aria-label="Piece ${k}"><circle cx="${n(x)}" cy="${n(-y)}" r="27"/><text x="${n(x)}" y="${n(-y) + 8}" text-anchor="middle">${k}</text></g>`;
  const room = `<rect x="-36" y="-36" width="${n(W) + 72}" height="${n(D) + 72}" fill="#f4efe4"/>` + rect(0, -D, W, 0, '#c8a47a') +
    [0.5, 1, 1.5, 2, 2.5, 3, 3.5].map(x => `<path d="M${n(x)} 0 V${n(D)}" stroke="rgba(90,60,30,.16)" stroke-width="2"/>`).join('') +
    `<rect x="-36" y="${n(1.1)}" width="36" height="${n(1.8)}" fill="#bcd3e0"/><rect x="-14" y="${n(1.1)}" width="8" height="${n(1.8)}" fill="#fbf9f3"/>` +
    `<text x="-48" y="${n(2.0)}" transform="rotate(-90 -48 ${n(2.0)})" text-anchor="middle" class="plan-label">window</text>` +
    `<text x="${n(W / 2)}" y="${n(D) + 76}" text-anchor="middle" class="plan-label">the picture above looks in from this side</text>`;
  const art = rect(TX - 0.533, 0.012, TX + 0.533, 0.062, OAK);
  // the sideboard: hw half its width, d its depth, fx where the small frame stands, whether two books lie on it, the rounding of its corners
  const board = (hw, d, fx, books, rx) => rect(TX - hw, -0.012 - d, TX + hw, -0.012, WOOD, `rx="${rx || 4}"`) +
    disc(TX - hw + 0.17, -d / 2, 0.14, GREEN) + disc(TX - hw + 0.17, -d / 2, 0.035, BRASS) +
    disc(TX - 0.11, -d / 2 - 0.03, 0.12, '#9a6a48', `stroke="${WOOD_DK}" stroke-width="4"`) + disc(TX - 0.14, -d / 2 - 0.01, 0.04, '#cdbf7a') + disc(TX - 0.07, -d / 2 - 0.05, 0.04, '#cdbf7a') +
    (books ? rect(TX + 0.07, -d / 2 - 0.12, TX + 0.25, -d / 2 + 0.02, '#51626b') + rect(TX + 0.09, -d / 2 - 0.11, TX + 0.23, -d / 2 + 0.01, '#c9b68f') : '') +
    rect(TX + fx - 0.152, -0.085, TX + fx + 0.152, -0.035, OAK, 'stroke="rgba(0,0,0,.3)" stroke-width="2"') +
    spot(4, TX + (books ? 0.42 : 0.16), -d + 0.06) + spot(6, TX - hw + 0.17, -d / 2) + spot(7, TX + fx + 0.02, -0.19);
  const boards = board(...{ 1: [0.61, 0.46, 0.37, false], 2: [0.90, 0.42, 0.66, true], 3: [0.66, 0.528, 0.42, false], 4: [0.85, 0.445, 0.61, true, 86], 5: [0.508, 0.508, 0.268, false], 6: [0.584, 0.457, 0.344, false], 7: [0.958, 0.432, 0.72, true, 46] }[c.sideboard]);
  const tree = leaves(0.50, -0.50, 0.46, 9) + disc(0.50, -0.50, 0.17, '#e2dbcc', 'stroke="rgba(0,0,0,.2)" stroke-width="3"') + disc(0.50, -0.50, 0.05, '#6b4a30');
  const vase = leaves(TX - 0.12, TY + 0.03, 0.20, 3) + disc(TX - 0.12, TY + 0.03, 0.07, '#f3f0e8');
  const lampRing = `<circle cx="${n(TX)}" cy="${n(-TY)}" r="${n(0.26)}" fill="none" stroke="${INK}" stroke-width="5" stroke-dasharray="14 12"/>`;
  // the table: hw, hd half its width and depth, gap the spacing of the chairs, rx the rounding of its corners; ends puts two of the six chairs at the ends
  const tableSet = (hw, hd, gap, rx, ends) => { const sd = hd + out;
    return (ends
      ? chair(TX - gap, TY + sd, 3) + chair(TX + gap + 0.01, TY + sd + 0.02, -4) + chair(TX - gap - 0.01, TY - sd, 177) + chair(TX + gap - 0.01, TY - sd - 0.09, 188) +
        chair(TX - hw - out - 0.03, TY + 0.01, 93) + chair(TX + hw + out + 0.05, TY - 0.02, -95)
      : chair(TX - gap, TY + sd, 3) + chair(TX + 0.01, TY + sd + 0.01, -2) + chair(TX + gap + 0.01, TY + sd + 0.02, -4) +
        chair(TX - gap - 0.01, TY - sd, 177) + chair(TX - 0.01, TY - sd - 0.02, 182) + chair(TX + gap - 0.01, TY - sd - 0.11, 188)) +
      rect(TX - hw, TY - hd, TX + hw, TY + hd, WOOD, `rx="${rx}" stroke="rgba(0,0,0,.25)" stroke-width="3"`) + spot(3, TX - gap, TY + sd + 0.10); };
  const tables = tableSet(...{ 1: [1.27, 0.576, 0.70, 6], 2: [1.067, 0.508, 0.60, 70], 3: [1.10, 0.50, 0.66, 6], 4: [0.80, 0.4445, 0.31, 6, true], 5: [1.016, 0.508, 0.62, 6], 6: [0.966, 0.419, 0.60, 6] }[c.table]);
  const spots = spot(1, TX, 0.04) + spot(2, TX + 0.50, TY - 0.14) + spot(5, TX + 0.26, TY + 0.22) + spot(8, 0.50, -0.50) + spot(9, 0.55, -3.0) +
    spot(10, TX - 0.12, TY + 0.03) + spot(11, -0.02, -1.26) + spot(12, 3.56, -3.2);
  return `<svg id="sketch" class="plan" viewBox="-96 -72 ${n(W) + 168} ${n(D) + 190}" role="img" aria-label="Floor plan of the dining room: a sideboard against the top wall with one large framed drawing above it and a small frame standing on it, a rectangular table with chairs along its two long sides in the middle of a bare wood floor under a pendant light, and a tall plant in the corner by the window on the left wall">
  <rect x="-96" y="-72" width="${n(W) + 168}" height="${n(D) + 190}" fill="#fbf9f3"/>
  ${room}${art}${boards}${tree}${tables}${vase}${lampRing}${spots}
</svg>`;
}

/* ---------- the pieces added on 25 December 2026: not ranked yet, shown as settings 6 and 7 of each switch ---------- */
const MODEL = ' (Blu Dot’s own 3D model)', BUILT = ' (a model I built from the store’s photos and listed size)';
const TWO = ' Two more were added on 25 December and are not ranked yet. They are the two settings marked New on the switch: ';
const ONE = ' One more was added on 25 December and is not ranked yet. It is the setting marked New on the switch: ';
[
  [PIECES, 'sofa', ['sofa-10', 'sofa-11'], TWO + 'Blu Dot’s Souvenir sofa, 87 inches wide, a walnut surround with a shelf along the back, one seat cushion and a long bolster, shown in a pale stone weave' + MODEL +
    '; and Mid in Mod’s Huxley sofa in cognac vegan leather, 92.5 inches wide and 39 deep, with wide square arms' + BUILT + '. The Souvenir is 42 inches deep, so it leaves about 6 inches less in front of the coffee table than the others.'],
  [PIECES, 'table', ['coffee-10', 'coffee-11'], TWO + 'Blu Dot’s Strut wood coffee table in walnut, 54 × 20 inches, a top on a frame braced with a V' + MODEL +
    '; and EQ3’s Plank rectangular coffee table in walnut, two boards with a storage box between them behind slatted sliding doors (a model I built from the store’s photos; EQ3 lists no size for it, so it is drawn at about 54 × 28 inches).'],
  [PIECES, 'chair', ['livingchair-10', 'livingchair-11'], TWO + 'Blu Dot’s New Standard lounge chair in toffee leather, 40 inches wide, the armchair that goes with your first sofa' + MODEL +
    '; and Medley’s Burr accent chair, 26 inches wide, an angular wooden frame with a padded seat and back, shown in walnut and ivory' + BUILT + '. The store’s photo shows the Burr in the lighter white oak.'],
  [BED_PIECES, 'bed-bed', ['bed-10', 'bed-11'], TWO + 'Thuma’s Essential bed with its wooden headboard, in walnut: a plain box about a foot high that the mattress lies on, and a plain board 38 inches high behind it (a model I built from the store’s photos; the width is my estimate)' +
    '; and Mid in Mod’s Ginny bed, 45 inches high: round wooden posts and rails with padded panels in brown vegan leather at the head, the foot and along the sides' + BUILT + '.'],
  [BED_PIECES, 'bed-nightstands', ['nightstand-10', 'nightstand-11'], TWO + 'Blu Dot’s Series 11 nightstand in walnut on a black steel base, 24 inches wide and 19 high, the match of your fifth dresser' + MODEL +
    '; and Edloe Finch’s Lyra nightstand in acacia, 25 inches wide and 25 high, an open shelf over two drawers with cane fronts, the match of your fourth bed' + BUILT + '.'],
  [BED_PIECES, 'bed-chair', ['bedchair-10', 'bedchair-11'], TWO + 'Blu Dot’s Dandy lounge chair in camel leather on thin black legs, 35 inches wide' + MODEL +
    '; and Medley’s Kaydan chair, 34 inches wide and 37 deep, upholstered all over with low rolled arms, shown in a warm grey weave' + BUILT + '. Both are as wide as the Classic club chair, so they stand a little further out from the corner.'],
  [BED_PIECES, 'bed-desk', ['desk-10', 'desk-11'], TWO + 'Blu Dot’s Session desk in walnut, 50 × 25 inches, with a low curved shell round its back and sides and drawers under the top (a model I built from the store’s two photos and listed size)' +
    '; and Blu Dot’s Open Plan large desk in walnut, 54 × 25 inches, the bigger version of your second pick' + MODEL + '.'],
  [BED_PIECES, 'bed-dresser', ['dresser-10', 'dresser-11'], TWO + 'Blu Dot’s Shale four-drawer dresser in walnut with leather pulls, 72 inches wide' + MODEL +
    '; and Edloe Finch’s Lyra four-drawer dresser in acacia with cane fronts, 36 inches wide and 41 tall' + BUILT + '. The Lyra is too narrow for the lamp and too tall for the drawing to hang over it, so with it the lamp goes and the Cajal hangs beside it.'],
  [DIN_PIECES, 'din-table', ['dtable-10'], ONE + 'Blu Dot’s Second Best wood dining table in walnut, 76 × 33 inches, on broad flat legs at the corners' + MODEL + '. It is the narrowest of the six.'],
  [DIN_PIECES, 'din-chairs', ['dchair-10'], ONE + 'Mid in Mod’s Mabel dining chair in walnut, sold in pairs: a wooden seat on splayed legs, with a low bent rail for back and arms on seven spindles' + BUILT + '.'],
  [DIN_PIECES, 'din-sideboard', ['sideboard-10', 'sideboard-11'], TWO + 'Blu Dot’s Clad two-door credenza, walnut doors in a dark steel wrap on steel legs, 46 inches wide' + MODEL +
    '; and Mid in Mod’s Fortitude sideboard, 75 inches long and just under 25 high, with rounded corners and a front of upright strips' + BUILT + '. The Fortitude is the longest and the lowest of the seven.'],
].forEach(([list, key, ids, text]) => { const p = list.find(x => x.key === key); p.goods = p.goods.concat(ids); p.spec += text; });

/* ---------- the rooms ---------- */
const WALK = 'https://claude.ai/artifact/FWLSbBs6fcMZpkB6W5CfWZ';
// Rooms whose walkaround has been re-rendered with the picked pieces.
const WALKS = ['liv', 'bed', 'din', 'nook'];
const nth = (k, list) => list[Number(k) - 1] || list[0];
const ROOMS = {
  living: {
    name: 'Living room', pre: '', pieces: PIECES, brief: BRIEF, evidence: EVIDENCE, sketch,
    slots: LIV_SLOTS, mix: 'liv',
    eyebrow: 'Draft 2, with the pieces you ranked', title: 'Daylight naturalist',
    lead: 'Your votes describe a bright mid-century room: warm wood, a cognac or moss sofa, a tidy wall of frames, a flat rug, a couple of plants. They also reject the usual home for bird prints and neuron drawings, the dark ornate study. So this draft keeps the naturalist’s subjects and drops the gloom. The room stays light, and your warbler poster is the one dark thing in it. The wall, rug, lamp and shelves are those of the first draft. The sofa, lounge chair and coffee table are now the ones you ranked first on the Pick pieces tab, and each has its own switch above the picture, so any of the pieces you ranked can stand with any other.',
    on: 'Mid-century shapes (6 of 7 upvoted). Leather against greenery. Frames hung close and orderly. Wood tones. Rooms that feel lived in.',
    off: 'Dark walls and moody light. Cabins, castles and anything Japanese-inspired. Shag, macramé, antlers, pipe shelving. Crowds of plants. Bare minimal rooms.',
    sec: 'The sofa wall', walk: WALKS.includes('liv'),
    renderCap: 'A 3D model of this layout, lit by an assumed window on the left with afternoon sun. It follows the switches above. Each piece was rendered on its own in this room, and the page puts the picture together from the pieces you choose, so a piece throws its shadow on the room but not on another piece. The New Standard sofa and the Swole and Open Plan coffee tables are Blu Dot’s own 3D models of the products. The other sofas, the chairs and the other coffee tables are models I built from each store’s photos and listed sizes, so they are close likenesses and not exact. The landscapes in the oak frames stand in for your own photos. ',
    sketchCap: 'A flat front view, drawn to scale at an assumed 15-foot wall. It shows where things go and is not a likeness of the pieces. Numbers match the cards below; click one to jump to it. A floor plan comes once I know the room’s size.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#a9552a', 'Toffee leather'], ['#172019', 'Poster black-green'], ['#dcae3c', 'Warbler yellow'], ['#5d7482', 'Slate blue'], ['#8fa37f', 'Sage'], ['#ecdfc6', 'Cream']],
    summaryHead: 'StyleRefresh living room draft 2, my answers', about: 'About the room:',
    says: c => 'Rendered view of the sofa wall: ' + nth(c.sofa, ['the New Standard sofa in toffee leather', 'the Kendra sofa in cognac', 'the Thuma Classic sofa in ivory', 'the Kano sofa in cognac leather', 'the Kirby sofa in olive velvet', 'the Souvenir sofa in a walnut surround', 'the Huxley sofa in cognac']) +
      nth(c.chair, [' with the Eim chair', ' with the Addie chair in rust', ' with the Thuma Classic lounge chair', ' with the Lala chair in green', ' with the Eim chair', ' with the New Standard lounge chair in toffee leather', ' with the Burr chair']) +
      nth(c.coffee, [' and the Iris oval coffee table', ' and the Beam coffee table', ' and the Swole coffee table', ' and the Sino coffee table', ' and the Open Plan coffee table', ' and the Strut coffee table', ' and the Plank coffee table']),
    layers: c => ({ 'the sofa': 'sofa-' + c.sofa, 'the coffee table': 'coffee-' + c.coffee, 'the lounge chair': 'chair-' + c.chair }),
    vars: c => { const s = nth(c.sofa, [['#a9552a', '#8f4722', '#b96539'], ['#b5733f', '#9a5f33', '#c28250'], ['#e2dccd', '#cfc7b5', '#ece7da'], ['#b5733f', '#9a5f33', '#c28250'], ['#55692c', '#46581f', '#65793a'], ['#d8d2c4', '#c5bead', '#e6e1d6'], ['#b5733f', '#9a5f33', '#c28250']]); return {
      '--wall': '#f2ede2',
      '--sofa': s[0], '--sofa-dk': s[1], '--sofa-lt': s[2],
      '--p1': '#8fa37f', '--p2': '#5d7482', '--p3': '#dcae3c', '--p4': c.sofa === '3' || c.sofa === '6' ? '#a9572f' : '#ecdfc6', '--chair': nth(c.chair, ['#c2a25a', '#a44f2c', '#e2dccd', '#5d7462', '#c2a25a', '#a9552a', '#e2dccd']) }; },
  },
  bedroom: {
    name: 'Bedroom', pre: 'bed-', pieces: BED_PIECES, brief: BED_BRIEF, evidence: BED_EVIDENCE, sketch: bedPlan,
    slots: BED_SLOTS, mix: 'bed',
    eyebrow: 'Draft 3, with the pieces you ranked', title: 'White room, two paintings',
    lead: 'You rated 46 bedrooms and upvoted 12. Two of the 12 are the same room, plates B12 and B20, and you called it “the look of cohesiveness that this process should aspire to”. So this draft drops the first one and starts from what you pinned there: a pair of paintings that set the colors, pillows that repeat them, and the green lamp. Then it adds what you asked for on other plates: a seat at the foot of the bed and a chair for reading. In this version the bed, nightstands, dresser and chair are the ones you ranked first on the Pick pieces tab, and the desk you ranked takes the place of the bookshelf under the window. Each of the five has its own switch above the picture, so any of the pieces you ranked can stand with any other.',
    rate: 'Rate more bedrooms', rateDeck: 'bedroom',
    on: 'White walls, with the color carried by paintings, pillows and a rug. Walnut. One strong pair of paintings as the focal point. A couple of high-contrast pieces on the bed. Somewhere to sit and read.',
    off: 'Gray rooms and gray tufted headboards. Blue, green and teal walls. Dark rooms. Printed bedspreads and paisley. Pale pink and all-pastel schemes. Curtains. Anything that looks expensive for its own sake.',
    sec: 'The room', walk: WALKS.includes('bed'), walkNote: ' to see it from other angles (choose Bedroom at the top of that page). Each piece can be changed there too.', sketchClass: 'narrow',
    renderCap: 'A 3D model of this layout, lit by an assumed window on the left with afternoon sun. It follows the switches above. Each piece was rendered on its own in this room, and the page puts the picture together from the pieces you choose, so a piece throws its shadow on the room but not on another piece. The Cursive and Open Plan desks, the Nook bed, the Clad and Series 11 dressers and the Clad nightstand are Blu Dot’s own 3D models of the products. The other beds, dressers, desks and nightstands and the reading chairs are models I built from each store’s photos and listed sizes, so they are close likenesses and not exact. The bench, lamps and rug are carried over from the last draft. ',
    sketchCap: 'A floor plan, drawn to scale for an assumed room of 13 × 12½ feet with the window on the left wall. It follows the switches. The gold bars on the walls are the framed pieces. Numbers match the cards below; click one to jump to it. With a queen bed, two nightstands, a dresser, a desk and a chair, a room this size is full, so I will redraw it once I know the real one.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#c9a36f', 'Oak'], ['#2f4a33', 'Oak green'], ['#c2932f', 'Mustard'], ['#b4552d', 'Poppy orange'], ['#b8923f', 'Ochre'], ['#c9a24c', 'Gilt']],
    summaryHead: 'StyleRefresh bedroom draft 3, my answers', about: 'About the bedroom:',
    says: c => 'Rendered view of the bedroom: white bedding with mustard and green pillows under two landscape paintings, with ' +
      nth(c.bed, ['the Marcel bed', 'the Thuma Classic bed', 'the Nook bed in moss velvet', 'the Lyra bed with cane panels', 'the Leif platform bed in oak', 'the Thuma Essential bed', 'the Ginny bed with leather-look panels']) +
      nth(c.nightstand, [', oak Leif nightstands', ', Avocado nightstands', ', Atten nightstands', ', Tromso nightstands', ', Clad nightstands', ', Series 11 nightstands', ', Lyra nightstands with cane drawers']) +
      nth(c.dresser, [', the Stadium dresser', ', the Marcel dresser', ', the Clad dresser', ', the Stanley dresser', ', the Series 11 dresser', ', the Shale dresser', ', the tall Lyra dresser with cane drawers']) +
      nth(c.chair, [', the Adalyn chair', ', the Ridge chair', ', the Classic club chair', ', the Lunet chair', ', the Adalyn chair', ', the Dandy chair in camel leather', ', the Kaydan chair']) +
      nth(c.desk, [' and the Cursive desk', ' and the Open Plan desk', ' and the Kendall desk', ' and the Render desk', ' and the Cursive desk', ' and the Session desk', ' and the Open Plan large desk']),
    layers: c => ({ 'the bed': 'bed-' + c.bed, 'the nightstands': 'nightstand-' + c.nightstand + (c.bed === '5' ? '-w' : ''), 'the dresser': 'dresser-' + c.dresser,
      'the reading chair': 'chair-' + c.chair, 'the desk': 'desk-' + c.desk }),
    vars: () => ({}),
  },
  dining: {
    name: 'Dining room', pre: 'din-', pieces: DIN_PIECES, brief: DIN_BRIEF, evidence: DIN_EVIDENCE, sketch: dinPlan,
    slots: DIN_SLOTS, mix: 'din',
    eyebrow: 'Draft 3, with the pieces you ranked', title: 'A long wooden table and low chairs',
    lead: 'You upvoted 22 of the 97 dining rooms, and they agree with each other more than the other two decks did. Most of them are a rectangular wooden table on a bare floor in a bright room with very little on the walls. Your four pins are about wood and about chairs with low, open backs. So this draft drops the round table, the rug, the lemons and three of the four frames from the first one. It keeps the walnut, the sideboard, the globe pendant, the green lamp and the tree, and it adds the kind of chair you pinned. In this version the table, chairs and sideboard are the ones you ranked first on the Pick pieces tab, and each has its own switch above the picture, so any table can stand with any chairs and any sideboard. What is left to settle is how long a table the real room can take.',
    rate: 'Rate dining rooms', rateDeck: 'dining', benches: DIN_BENCHES,
    on: 'A sturdy rectangular wooden table. Low chairs with open wooden backs. Wood on wood, with a bare floor. Big windows and daylight. One quiet picture. A plain pendant. A sideboard. One plant, or branches in a vase.',
    off: 'Padded shell chairs and tall upholstered backs. Round and pedestal tables, except in front of a corner bench, where one slim post is easier to slide past than four legs. Glass, marble and black tabletops. Chandeliers. Walls of frames and bright abstract art. Colored rugs. Dark rooms. Heavy drapes and formal, traditional rooms. Built-in banquettes, though a padded corner bench on wooden legs is now in, see the second picture.',
    sec: 'The room', walk: WALKS.includes('din'), walkNote: ' to see it from other angles (choose Dining room at the top of that page). Each piece can be changed there too.', sketchClass: 'narrow',
    renderCap: 'A 3D model of this layout, lit by an assumed window on the left with afternoon sun. It follows the switches above. Each table was rendered with each set of chairs, and each sideboard on its own, and the page puts the picture together from the pieces you choose, so a piece throws its shadow on the room but not on the sideboard. The Keeps table and the Shale credenza are Blu Dot’s own 3D models of the products. The other tables and sideboards and the chairs are models I built from each store’s photos and listed sizes, so they are close likenesses and not exact. The pendant, plants, bowl and fruit are free library models. ',
    sketchCap: 'A floor plan, drawn to scale for an assumed room of 13 × 11½ feet with the window on the left wall. The pale bar on the top wall is the Cajal and the short one on the sideboard is the leaning Audubon. The dashed ring is the pendant overhead. It follows the switches. Numbers match the cards below; click one to jump to it. I will redraw it once I know the real room.',
    swatches: [['#f2ede2', 'Warm white'], ['#8a5a3c', 'Walnut'], ['#c9a36f', 'Oak frame'], ['#2f4a33', 'Lamp green'], ['#5f9a55', 'Leaf green']],
    summaryHead: 'StyleRefresh dining room draft 3, my answers', about: 'About the dining room:',
    says: c => 'Rendered view of the dining room on a bare wood floor under one large framed drawing: ' +
      nth(c.table, ['the 100-inch Keeps table', 'the 84-inch Danu table', 'the 87-inch Adira table', 'the 63-inch Alpine table', 'the 80-inch Pillar table', 'the 76-inch Second Best table']) +
      nth(c.chairs, [' with six Piper chairs', ' with six Studio chairs', ' with six Malone arm chairs', ' with six Dinah wishbone chairs', ' with six Nora chairs', ' with six Mabel chairs']) +
      nth(c.sideboard, [' and the slatted Plank sideboard', ' and the fluted Render sideboard', ' and the Shale credenza', ' and the oval Harlan sideboard', ' and the Emilia cabinet', ' and the Clad credenza', ' and the long Fortitude sideboard']),
    layers: c => ({ 'the table and chairs': 'set-' + c.table + '-' + c.chairs, 'the sideboard': 'sideboard-' + c.sideboard }),
    vars: () => ({}),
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
  if (base === 'choices') { const o = { t }; for (const [f, , opts, old] of R.slots) o[f] = opts[r[f]] ? String(r[f]) : opts[r[old]] ? String(r[old]) : '1'; return o; }
  if (base === 'brief') { const o = { t }; for (const [k] of R.brief) o[k] = text(r[k], 300); return o; }
  return { verdict: VERDICTS.some(v => v[0] === r.verdict) ? r.verdict : '', comment: text(r.comment, 2000), t };
}
for (const R of Object.values(ROOMS)) R.renderCap += ' The settings marked New are pieces added on 25 December 2026 that you have not ranked yet; their cards below say which are the maker’s own models and which I built.';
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
function bindSpots(el) {
  el.querySelectorAll('.spot').forEach(s => { const go = () => { const card = document.getElementById('piece-' + s.dataset.n); if (!card) return;
      card.scrollIntoView({ behavior: 'smooth', block: 'center' }); card.classList.add('flash'); setTimeout(() => card.classList.remove('flash'), 1400); };
    s.addEventListener('click', go); s.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }); });
}
function applyChoices() {
  const R = ROOMS[room], c = get(R.pre + 'choices');
  const holder = document.getElementById('sketch-holder');
  if (holder) { holder.innerHTML = R.sketch(c); bindSpots(holder);        // static markup written above, no outside data
    const s = document.getElementById('sketch'); for (const [k, v] of Object.entries(R.vars(c))) s.style.setProperty(k, v); }
  document.querySelectorAll('.controls .seg2[data-f] button').forEach(b => b.setAttribute('aria-pressed', String(c[b.parentNode.dataset.f] === b.dataset.v)));
  document.querySelectorAll('.controls .seg2.all button').forEach(b => b.setAttribute('aria-pressed', String(R.slots.every(([f, , opts]) => c[f] === (opts[b.dataset.v] ? b.dataset.v : '1')))));
  const cv = document.getElementById('render-img'), note = document.getElementById('render-pending');
  if (!cv || !window.Mix) return;
  const tell = t => { if (note) { note.textContent = t; note.hidden = !t; } };
  const layers = R.layers(c);
  cv.setAttribute('aria-label', R.says(c));
  window.Mix.show(cv, 'render/mix/' + R.mix + '/', Object.values(layers)).then(r => { if (r.stale) return;
    const out = Object.keys(layers).filter(k => r.missing.includes(layers[k]));
    tell(out.length ? 'Still rendering, so left out of the picture for now: ' + out.join(', ') + '.' : ''); },
    () => {            // this room's layers are not published yet: show the whole render of the first picks
      const im = new Image();
      im.onload = () => { cv.width = im.naturalWidth; cv.height = im.naturalHeight; cv.getContext('2d').drawImage(im, 0, 0);
        cv.setAttribute('aria-label', 'Rendered view of the room with your first picks');
        tell('The pieces of this room are still being rendered one at a time, so for now the picture shows your first picks whatever the switches say.'); };
      im.onerror = () => tell('The picture could not be loaded. Reload the page to try again.');
      im.src = 'render/pk-' + R.mix + '-11.jpg'; });
}
function toggle([field, label, options]) {
  const key = ROOMS[room].pre + 'choices', c = get(key);
  const g = h('div', { class: 'seg2', role: 'group', 'aria-label': label, 'data-f': field });
  for (const [v, name] of Object.entries(options)) g.append(h('button', { 'data-v': v, 'aria-pressed': c[field] === v, title: Number(v) > 5 ? 'Added 25 December, not ranked yet' : 'Your no. ' + v,
    onclick: () => { c[field] = v; save(key); applyChoices(); } }, name));
  return h('div', { class: 'togglerow' }, h('span', { class: 'tl' }, label), g);
}
// one press sets every slot to the same rank; a slot ranked less deep goes back to its first
function allRow() {
  const R = ROOMS[room], key = R.pre + 'choices', c = get(key);
  const g = h('div', { class: 'seg2 all', role: 'group', 'aria-label': 'Every piece at once' });
  ['First picks', 'Second picks', 'Third picks', 'Fourth picks', 'Fifth picks', 'New pieces'].forEach((name, i) => { const v = String(i + 1);
    g.append(h('button', { 'data-v': v, 'aria-pressed': 'false', onclick: () => { for (const [f, , opts] of R.slots) c[f] = opts[v] ? v : '1'; save(key); applyChoices(); } }, name)); });
  return h('div', { class: 'togglerow' }, h('span', { class: 'tl' }, 'Every piece'), g);
}
function summary() {
  const R = ROOMS[room], L = [R.summaryHead, ''];
  const c = get(R.pre + 'choices'); L.push(R.slots.map(([f, label, opts]) => label + ': ' + opts[c[f]]).join('. ') + '.');
  const line = (name, r) => '- ' + name + ': ' + (r.verdict || 'no verdict') + (r.comment.trim() ? ' / ' + r.comment.trim() : '');
  L.push(line('Overall direction', get(R.pre + 'overall')));
  for (const p of R.pieces) L.push(line(p.n + ' ' + p.title, get(p.key)));
  L.push('', R.about);
  const brief = get(R.pre + 'brief');
  for (const [k, q] of R.brief) if (brief[k].trim()) L.push('- ' + q + ' ' + brief[k].trim());
  return L.join('\n');
}
// whole renders of the room with each corner bench; the switches are not saved, they only change the picture
function benchView(B) {
  const W = 1440, H = 900, cv = h('canvas', { id: 'bench-img', width: W, height: H, role: 'img' }), cap = h('figcaption', { class: 'cap', id: 'bench-cap' });
  const group = label => h('div', { class: 'seg2', role: 'group', 'aria-label': label });
  const gb = group('Corner bench'), gt = group('Table for the corner bench'), gc = group('Chairs with the corner bench');
  const files = {}; let bench = '1', table = 0, chair = 0;
  // the picture for a choice: its file and how far down it, or null where there is none. The Rosin has every pair of chairs
  // with the tables kept; everything else was rendered with the Piper chairs only
  const pic = (b, t, c) => b === '1' && DIN_POSTS[t].set ? ['corner-' + DIN_POSTS[t].set, c] : c === 0 && DIN_POSTS[t].row != null ? ['nook-' + b, DIN_POSTS[t].row] : null;
  const draw = () => { const [file, row] = pic(bench, table, chair), im = files[file]; if (im && im.naturalWidth) cv.getContext('2d').drawImage(im, 0, H * row, W, H, 0, 0, W, H); };
  const show = () => {
    if (!pic(bench, table, chair)) chair = 0;
    if (!pic(bench, table, chair)) table = 0;
    const [, b, how] = B[bench], T = DIN_POSTS[table], [file] = pic(bench, table, chair), kept = file.startsWith('corner-'), far = kept && T.far[chair];
    cv.setAttribute('aria-label', 'Rendered view of the dining room with a corner bench by the window: ' + b + ', with ' + T.full + ', two ' + DIN_PAIRS[chair] + ' chairs, a globe pendant, one large framed drawing and the slatted sideboard');
    cap.textContent = b + ', with ' + T.full + ', two ' + DIN_PAIRS[chair] + ' chairs and the Plank sideboard. ' +
      (kept ? 'With these chairs the set reaches about ' + far[0] + ' inches out from the wall behind the bench and ' + far[1] + ' along it from the window wall. The table is drawn in to 16½ inches from the back cushion, where it would be once someone is sitting there. '
        : 'The table is set out from the bench far enough to sit down and slide along. ') +
      'The bench is a model I ' + how + '. The table is a model built from ' + T.from + '. The room is the same one, seen from the right: the sideboard has moved along its wall and the tree stands in front of the window to make room for the bench.' +
      (kept ? '' : ' The other chairs are rendered with the Rosin only, and with the Lippa wood and the pull-out oval, so the rest are greyed out.');
    const mark = (g, now, can) => g.querySelectorAll('button').forEach(x => { x.setAttribute('aria-pressed', String(x.dataset.v === String(now))); x.disabled = !can(x.dataset.v); });
    mark(gb, bench, () => true);
    mark(gt, table, v => Boolean(pic(bench, Number(v), 0)));
    mark(gc, chair, v => Boolean(pic(bench, table, Number(v))));
    if (!files[file]) {   // six pictures to a file, fetched when one of them is first shown
      const im = files[file] = new Image();
      im.onload = draw;
      im.onerror = () => { delete files[file]; if (pic(bench, table, chair)[0] === file) cap.textContent = 'The picture could not be loaded. Press the button again to retry.'; };
      im.src = 'render/' + file + '.jpg';
    }
    draw();
  };
  const fill = (g, list, set) => list.forEach(([v, name]) => g.append(h('button', { 'data-v': String(v), 'aria-pressed': 'false', onclick: () => { set(v); show(); } }, name)));
  fill(gb, Object.keys(B).map(k => [k, B[k][0]]), v => { bench = v; });
  fill(gt, DIN_POSTS.map((t, i) => [i, t.name]), v => { table = v; });
  fill(gc, DIN_PAIRS.map((c, i) => [i, c]), v => { chair = v; });
  show();
  const row = (name, g) => h('div', { class: 'togglerow' }, h('span', { class: 'tl' }, name), g);
  return [h('h3', { class: 'sec', id: 'bench-view' }, 'With a corner bench'), h('div', { class: 'controls' }, row('Bench', gb), row('Table', gt), row('Chairs', gc)), h('figure', { class: 'render' }, cv, cap),
    WALKS.includes('nook') ? h('p', { class: 'cap' }, h('a', { href: WALK + '#corner-bench', target: '_blank', rel: 'noopener' }, 'Walk around the corner bench'), ' to turn the Rosin with the Lippa wood or the pull-out oval and any of the six pairs of chairs (choose Dining, corner bench at the top of that page if it opens on another room).') : null];
}
function build() {
  const R = ROOMS[room], bk = R.pre + 'brief', ok = R.pre + 'overall';
  const sw = ([c, name]) => h('li', null, h('i', { style: 'background:' + c }), name);
  const box = h('textarea', { class: 'copybox', readonly: true, hidden: true, 'aria-label': 'Your answers as text' });
  const copy = h('button', { class: 'ghost', onclick: async () => { const t = summary();
    try { await navigator.clipboard.writeText(t); copy.textContent = 'Copied'; } catch (e) { box.hidden = false; box.value = t; box.select(); copy.textContent = 'Select the text below and copy it'; } } }, 'Copy my answers as text');
  const holder = h('div', { class: 'sketch' + (R.sketchClass ? ' ' + R.sketchClass : ''), id: 'sketch-holder' });   // applyChoices draws the sketch
  const cards = R.pieces.map(p => h('article', { class: 'piece', id: 'piece-' + p.n },
    h('h3', null, h('span', { class: 'pn' }, String(p.n)), p.title),
    p.imgs ? h('div', { class: 'arts' }, p.imgs.map(([src, alt]) => h('img', { src, alt, loading: 'lazy' }))) : null,
    p.goods ? h('div', { class: 'picks' }, p.goods.map((id, i) => { const g = (window.GOODS || []).find(x => x.id === id); if (!g) return null;
      return h('a', { href: g.url, target: '_blank', rel: 'noopener' }, goodsPic(g, { alt: g.name + ', ' + g.store, loading: 'lazy' }),
        h('span', null, h('b', null, g.added || p.plain ? 'Not ranked yet' : 'Your no. ' + (i + 1)), ' ' + g.name), h('span', { class: 'from' }, g.store + ', $' + g.price.toLocaleString('en-US') + (g.shown ? ' as shown' : ''))); })) : null,
    h('p', { class: 'spec' }, p.spec), p.more ? h('p', { class: 'cap' }, h('a', { href: p.more[1], target: '_blank', rel: 'noopener' }, p.more[0])) : null, h('p', { class: 'why' }, p.why),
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
    h('div', { class: 'controls' }, R.slots.map(toggle), allRow()),
    h('figure', { class: 'render' }, h('canvas', { id: 'render-img', width: 1600, height: 1000, role: 'img' }),
      h('p', { class: 'savenote', id: 'render-pending', hidden: true }),
      h('figcaption', { class: 'cap' }, R.renderCap,
        R.walk ? h('a', { href: WALK, target: '_blank', rel: 'noopener' }, 'Walk around this room') : null, R.walk ? (R.walkNote || ' to see it from other angles. Each piece can be changed there too.') : null)),
    R.benches ? benchView(R.benches) : null,
    R.benches ? h('h3', { class: 'sec' }, 'The plan, without the bench') : null,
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
  applyChoices(); status();
}

try { const raw = JSON.parse(localStorage.getItem(LS_KEY) || '{}') || {}; for (const k of KEYS) { const c = raw[k] ? clean(k, raw[k]) : null; if (c) data[k] = c; } } catch (e) { data = {}; }
window.RoomDraft = { mount(el) { if (root) return; root = el; build(); } };
connect();
})();
