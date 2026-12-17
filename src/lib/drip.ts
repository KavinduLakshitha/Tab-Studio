/**
 * The glaze-drip edge between sections, as an SVG path in a 1440 x 120 box.
 *
 * The band of glaze runs along the top (down to BAND) and five drips hang
 * from it. Each drip can be drawn at any length, from a small bulge (0) to
 * its full length (1), which is how the drips stretch as the page scrolls.
 */

/** The bottom edge of the band the drips hang from. */
const BAND = 38;

/** How much of a drip's shoulder curve is there before it has grown at all. */
const BUD = 0.45;

/**
 * One drip, read right to left as the path is drawn:
 * in    where the band's edge starts curving down into the drip
 * right the drip's right side, and how far down the shoulder curve reaches
 * down  where the straight side ends and the round tip begins, at full length
 * tip   how far the tip's curve reaches below that
 * left  the drip's left side, and where its shoulder curve starts going back up
 * out   where the band's edge is level again
 */
interface DripShape {
  in: [x: number, pull: number];
  right: [x: number, pull: number, y: number];
  down: number;
  tip: number;
  left: [x: number, y: number, pull: number];
  out: [pull: number, x: number];
}

const DRIPS: DripShape[] = [
  { in: [1330, 1318], right: [1316, 50, 64], down: 86, tip: 100, left: [1296, 60, 46], out: [1290, 1278] },
  { in: [1080, 1066], right: [1064, 52, 70], down: 100, tip: 116, left: [1040, 58, 44], out: [1034, 1020] },
  { in: [780, 770], right: [768, 48, 58], down: 66, tip: 78, left: [752, 54, 44], out: [748, 740] },
  { in: [520, 506], right: [504, 52, 66], down: 92, tip: 108, left: [482, 60, 46], out: [476, 464] },
  { in: [250, 238], right: [236, 50, 62], down: 74, tip: 88, left: [218, 56, 44], out: [212, 200] },
];

/** How many drips there are, for callers that set a length for each. */
export const DRIP_COUNT = DRIPS.length;

const n = (value: number) => String(Math.round(value * 10) / 10);

function drip(shape: DripShape, grown: number): string {
  const g = Math.min(1, Math.max(0, grown));
  // The shoulders start shallow and deepen; the straight sides grow from nothing.
  const shoulder = BUD + (1 - BUD) * g;
  const y = (full: number) => BAND + (full - BAND) * shoulder;

  const [inX, inPull] = shape.in;
  const [rightX, rightPull, rightY] = shape.right;
  const [leftX, leftY, leftPull] = shape.left;
  const [outPull, outX] = shape.out;

  const sideEnd = y(rightY) + (shape.down - rightY) * g;
  const tipEnd = sideEnd + (shape.tip - shape.down) * (0.6 + 0.4 * g);

  return (
    `H${n(inX)}C${n(inPull)} ${BAND} ${n(rightX)} ${n(y(rightPull))} ${n(rightX)} ${n(y(rightY))}` +
    `V${n(sideEnd)}C${n(rightX)} ${n(tipEnd)} ${n(leftX)} ${n(tipEnd)} ${n(leftX)} ${n(sideEnd)}` +
    `V${n(y(leftY))}C${n(leftX)} ${n(y(leftPull))} ${n(outPull)} ${BAND} ${n(outX)} ${BAND}`
  );
}

/**
 * The whole edge. `grown` gives each drip's length from 0 to 1; leave it out
 * for the finished edge with every drip at full length.
 */
export function dripPath(grown: number[] = []): string {
  return `M0 0H1440V${BAND}${DRIPS.map((shape, i) => drip(shape, grown[i] ?? 1)).join('')}H0Z`;
}
