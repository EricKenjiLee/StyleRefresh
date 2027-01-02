// What the page shows, in inches from the corner of the room: x along the wall behind the bench, y out into the room.
// The numbers are the "plan:" lines that render/scene_seated.py prints for tables 9, 21 and 18 with --pull 7.5.
// top = left, right, near and far edge of the table; chairs = middle and turn of each; out = how far the chairs reach, x and y.
window.CORNER = {
  N: 17, STEP: 6, FIRST: 0,                          // views/<dir>/p000.jpg to p096.jpg with the people, e000 to e096 without
  CENTRE: [53.5, 40.2], RADIUS: 135.8,               // the arc that the camera walks
  EMPTY: true,                                       // are the views without people there?
  BENCH: { off: 0.7, depth: 21.7, long: 74.75, short: 56.75 },
  TABLES: {
    lippa: { dir: '9', label: 'Lippa, 48 in round', name: 'Lippa round table', size: '48 in', top: [29.7, 77.7, 22.2, 70.2], chairs: [[50.3, 74.1, -183], [81.0, 53.0, -108]], out: [93.7, 85.2] },
    closed: { dir: '21', label: 'Oval, closed', name: 'oval table closed to a 42 inch round', size: '42 in', top: [29.7, 71.8, 22.2, 64.3], chairs: [[47.7, 68.3, -183], [75.2, 49.4, -108]], out: [87.9, 79.4] },
    open: { dir: '18', label: 'Oval, open', name: 'oval table opened to 58 inches', size: '58 × 42 in', top: [29.7, 87.6, 22.2, 64.3], chairs: [[61.3, 68.4, -170], [91.2, 47.8, -102]], out: [103.3, 80.3] }
  }
};
