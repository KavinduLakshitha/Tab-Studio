/**
 * The "From clay to pot" scroll scene: the words for each step, and the
 * rendered frames the page scrubs through as it scrolls.
 *
 * The frames are rendered in Blender from design/blender/clay_to_pot.py, one
 * step every FRAMES_PER_STEP frames, and live in public/story/ as 000.webp,
 * 001.webp and so on, with a transparent background. Re-render them there if
 * the steps change (see the README).
 */

export const FRAMES_PER_STEP = 24;
export const FRAME_WIDTH = 720;
export const FRAME_HEIGHT = 900;
/** Empty rows above the pot in every frame. The scroll scene leaves them out so the pot fills its space. */
export const FRAME_CROP_TOP = 200;

export interface Step {
  title: string;
  text: string;
}

export const STEPS: Step[] = [
  {
    title: 'A ball of clay',
    text: 'Every session starts with a ball of soft clay on the wheel, a bowl of water and the sound of the sea.',
  },
  {
    title: 'Centre it',
    text: 'Wet hands, a steady push. Malshi shows you how to calm the spinning clay until it runs true.',
  },
  {
    title: 'Open it up',
    text: 'Press your thumbs into the middle and slowly draw them out. The clay becomes a little bowl.',
  },
  {
    title: 'Pull up the walls',
    text: 'Lift the clay between your fingers, again and again, and watch it rise.',
  },
  {
    title: 'Make it yours',
    text: 'Shape a belly, narrow the neck, leave your fingermarks in it. No two pots come out the same.',
  },
  {
    title: 'Take it home',
    text: 'Two hours later, the pot in your hands is yours to keep. A piece of you, from a day by the sea.',
  },
];

/** The last frame, the finished pot. */
export const LAST_FRAME = FRAMES_PER_STEP * (STEPS.length - 1);

export const frameUrl = (frame: number) => `/story/${String(frame).padStart(3, '0')}.webp`;
