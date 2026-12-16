/**
 * The pot in the "From clay to pot" scroll scene.
 *
 * Each stage of a session is a pot outline: six points up its right-hand side,
 * from the base on the wheel to the outer edge of the rim, plus the radius of
 * the opening at the top. The scene blends from one stage to the next as the
 * page scrolls, so the same lump of clay is centred, opened, pulled up and
 * shaped into a finished pot. Everything is in a 400 x 500 box, with the wheel
 * head at y = WHEEL_Y and the pot centred on x = CENTRE_X.
 */

export const CENTRE_X = 200;
export const WHEEL_Y = 400;

type Point = [x: number, y: number];

export interface PotShape {
  /** Right-hand side, base to rim, as [distance from the centre line, height]. */
  side: [Point, Point, Point, Point, Point, Point];
  /** Radius of the opening at the rim. 0 while the clay is still closed. */
  opening: number;
}

export interface Stage {
  title: string;
  text: string;
  shape: PotShape;
}

export const STAGES: Stage[] = [
  {
    title: 'A ball of clay',
    text: 'Every session starts with a ball of soft clay on the wheel, a bowl of water and the sound of the sea.',
    shape: { side: [[78, 400], [86, 382], [80, 356], [62, 336], [36, 324], [0, 320]], opening: 0 },
  },
  {
    title: 'Centre it',
    text: 'Wet hands, a steady push. Malshi shows you how to calm the spinning clay until it runs true.',
    shape: { side: [[64, 400], [66, 380], [60, 348], [48, 322], [28, 304], [0, 298]], opening: 0 },
  },
  {
    title: 'Open it up',
    text: 'Press your thumbs into the middle and slowly draw them out. The clay becomes a little bowl.',
    shape: { side: [[66, 400], [70, 380], [70, 356], [68, 334], [64, 318], [60, 312]], opening: 46 },
  },
  {
    title: 'Pull up the walls',
    text: 'Lift the clay between your fingers, again and again, and watch it rise.',
    shape: { side: [[56, 400], [58, 368], [57, 324], [55, 282], [53, 246], [52, 238]], opening: 42 },
  },
  {
    title: 'Make it yours',
    text: 'Shape a belly, narrow the neck, press in shells from the beach outside.',
    shape: { side: [[50, 400], [82, 384], [90, 344], [64, 298], [27, 268], [31, 246]], opening: 22 },
  },
  {
    title: 'Take it home',
    text: 'Two hours later, the pot in your hands is yours to keep. A piece of you, from a day by the sea.',
    shape: { side: [[50, 400], [82, 384], [90, 344], [64, 298], [27, 268], [31, 246]], opening: 22 },
  },
];

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** The pot part way between two stages; t runs from 0 (a) to 1 (b). */
export function blend(a: PotShape, b: PotShape, t: number): PotShape {
  return {
    side: a.side.map(([x, y], i) => [lerp(x, b.side[i][0], t), lerp(y, b.side[i][1], t)]) as PotShape['side'],
    opening: lerp(a.opening, b.opening, t),
  };
}

/** The pot at a point along the whole scene, from 0 (first stage) to STAGES.length - 1 (last). */
export function shapeAt(position: number): PotShape {
  const last = STAGES.length - 1;
  const p = Math.min(last, Math.max(0, position));
  const i = Math.min(last - 1, Math.floor(p));
  const t = p - i;
  // Ease each change so the clay settles into each stage rather than gliding through it.
  const eased = t * t * (3 - 2 * t);
  return blend(STAGES[i].shape, STAGES[i + 1].shape, eased);
}

const n = (v: number) => (Math.round(v * 10) / 10).toString();

/**
 * A smooth curve through the points (Catmull-Rom, drawn as cubic Béziers).
 * Starts with a move to the first point unless `join` is set.
 */
function curve(points: Point[], join = false): string {
  let d = join ? `L${n(points[0][0])} ${n(points[0][1])}` : `M${n(points[0][0])} ${n(points[0][1])}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] ?? points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] ?? p2;
    const c1: Point = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2: Point = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += `C${n(c1[0])} ${n(c1[1])} ${n(c2[0])} ${n(c2[1])} ${n(p2[0])} ${n(p2[1])}`;
  }
  return d;
}

/** Width of the pot at a given height, read off its outline. */
export function radiusAt(shape: PotShape, y: number): number {
  const side = shape.side;
  for (let i = 0; i < side.length - 1; i++) {
    const [x1, y1] = side[i];
    const [x2, y2] = side[i + 1];
    if ((y <= y1 && y >= y2) || (y >= y1 && y <= y2)) {
      const t = y1 === y2 ? 0 : (y - y1) / (y2 - y1);
      return lerp(x1, x2, t);
    }
  }
  return 0;
}

export interface PotDrawing {
  /** The body of the pot. */
  body: string;
  /** The dark opening at the rim, as an ellipse. */
  rim: { cx: number; cy: number; rx: number; ry: number };
  /** Throwing rings round the body, each an arc across the front. */
  rings: string[];
}

/** Everything needed to draw the pot in a given shape. */
export function drawPot(shape: PotShape): PotDrawing {
  const right = shape.side.map(([x, y]): Point => [CENTRE_X + x, y]);
  const left = shape.side.map(([x, y]): Point => [CENTRE_X - x, y]).reverse();
  const [rimX, rimY] = shape.side[shape.side.length - 1];
  const lip = Math.max(rimX * 0.26, 2);
  const baseX = shape.side[0][0];

  // Up the right side, over the top of the rim (seen from a little above), down the left side, then along the base.
  const body =
    curve(right) +
    `Q${n(CENTRE_X)} ${n(rimY - lip * 1.6)} ${n(CENTRE_X - rimX)} ${n(rimY)}` +
    curve(left, true).replace(/^L[^C]*/, '') +
    // A slight curve along the base, so the pot reads as round once it leaves the wheel.
    `Q${n(CENTRE_X)} ${n(WHEEL_Y + baseX * 0.22)} ${n(CENTRE_X + baseX)} ${n(WHEEL_Y)}Z`;

  const rings: string[] = [];
  const top = rimY;
  const height = WHEEL_Y - top;
  for (const f of [0.22, 0.44, 0.66]) {
    const y = WHEEL_Y - height * f;
    const r = radiusAt(shape, y) - 3;
    if (r > 8) {
      rings.push(`M${n(CENTRE_X - r)} ${n(y)}Q${n(CENTRE_X)} ${n(y + r * 0.22)} ${n(CENTRE_X + r)} ${n(y)}`);
    }
  }

  return {
    body,
    rim: { cx: CENTRE_X, cy: rimY, rx: shape.opening, ry: shape.opening * 0.26 },
    rings,
  };
}
