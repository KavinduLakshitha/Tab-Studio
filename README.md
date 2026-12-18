# TAB Studio website

One-page site for **TAB Studio (The Art of Being)**, a pottery and art studio in Unawatuna, Sri Lanka.
Built with [Astro](https://astro.build): static HTML, almost no JavaScript, self-hosted fonts.

## Run it

Needs Node 22.23.4 or newer.

```sh
npm install
npm run dev      # http://localhost:4321
npm run build    # static site in dist/
npm run preview  # serve the built site
```

## Editing content

Almost everything you'd want to change lives in **`src/data/site.ts`**:

- phone number and the prefilled WhatsApp messages
- session times and seats per session
- the four workshop experiences
- the studio-by-the-sea features
- Google reviews (quote them word for word)
- address, Google Maps link and social links
- **price**: `null` shows "Message us for the current workshop price". Set it to
  `{ amount: 'LKR 5,000', note: 'per person' }` once the owner confirms the rate.

Colours and fonts are CSS variables at the top of `src/styles/global.css`.

## The design

This branch is an alternative to the original design. It keeps the studio's warm colours
(ivory, sand, espresso, terracotta clay) and pairs them with an open, photo-led layout, sea
blue for the coast, and photos that run to the edge of the screen.

Type uses two families only: Funnel Display for headings (weight 600, letter-spacing -0.02em)
and Host Grotesk for everything else (17px, line height 1.5, lines kept under 75 characters).
The files were downloaded from Google Fonts and live in `src/assets/fonts`; nothing is loaded
from another site. Both are set as CSS variables (`--font-display`, `--font-body`).
One phrase in each heading takes the clay colour: wrap it in `<em>`. It stays in the same
typeface and weight as the rest of the heading.
The words, photos and booking flow are the same as in the original design.

## Page structure

`src/pages/index.astro` lists the sections in order. Each section is a component in
`src/components/`. `Hero.astro` also holds the strip of facts under the first screen, and
`Gallery.astro` is the strip of photos that slides sideways.

`Story.astro` is the "From clay to pot" scene: it stays pinned while the page scrolls and a
lump of clay on the wheel becomes a finished pot, one step at a time. The pot is a 3D render:
`design/blender/clay_to_pot.py` builds the scene in Blender and renders it, the frames live in
`public/story/` as WebP files with a transparent background, and the page scrubs through them
as you scroll. The words for each step are in `src/data/story.ts`. With reduced motion on it
is a plain list beside the finished pot.

To change the animation, edit the script (the pot's outlines, timing, clay and lights are all
near the top), then render and convert the frames. The site uses frames 0 to 120; the rest
(up to 173) complete a seamless loop for video.

```sh
blender -b -P design/blender/clay_to_pot.py -- --render /tmp/frames --size 720
python design/blender/frames_to_webp.py /tmp/frames public/story --last 120
```

The FAQ answers are the `faq` list in `src/data/site.ts`. `{price}` and `{seats}` in an
answer are filled in from the same file.

## Adding photos

Section photos live in `src/assets/photos/`. To use a new one:

1. Put the photo in `src/assets/photos/`.
2. In the section, import it and show it with Astro's image component, which resizes and
   compresses automatically:

```astro
---
import { Image } from 'astro:assets';
import balcony from '../assets/photos/balcony.jpg';
---
<Image src={balcony} alt="The sea from the TAB Studio balcony" widths={[400, 800, 1200]} sizes="(max-width: 640px) 100vw, 40vw" />
```

### Teacher photo and gallery

These two need no code changes:

- **Teacher photo:** save it as `src/assets/teacher.jpg` (or `.png` / `.webp`). The
  "Who you'll work with" section picks it up. Add a bio in `teacher.bio` in `src/data/site.ts`.
- **Gallery:** drop images into `src/assets/gallery/`. They show in file-name order. To give
  one proper alt text, or credit a guest who sent it, add an entry to `gallery` in
  `src/data/site.ts`, keyed by file name:

```ts
gallery: {
  '01-bowls.jpg': { alt: 'Three glazed bowls drying on a shelf' },
  '02-wheel.jpg': { alt: 'A guest throwing a pot on the wheel', credit: 'Mike Foy' },
},
```

Only use a guest's photo (for example from a Google review) with their permission.

Visitors can tap any gallery photo to see it large and swipe through the rest. Nothing to
set up: every photo in the folder is included.

### Link preview picture

`public/og.jpg` (1200 x 630) is the picture WhatsApp, Instagram and others show when someone
shares the site's link. Replace the file to change it, keeping the same name and size. Sharing
apps only show it once `site` is set in `astro.config.mjs`, because they need the full address.

## Still to confirm with the owner

- Current workshop price and what it includes
- Private session details (area covered, group size, price)
- Opening days, cancellation, age and participant policies
- Real photos, a photo of Malshi and a short bio, and the logo files
- The final domain (set `site` in `astro.config.mjs`)
