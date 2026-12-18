/**
 * Everything the studio might want to change lives in this one file:
 * contact details, session times, workshop names, price and reviews.
 * Edit the values here; the page picks them up automatically.
 */

const phoneDigits = '94767560884';

const wa = (message: string) =>
  `https://wa.me/${phoneDigits}?text=${encodeURIComponent(message)}`;

export const site = {
  name: 'TAB Studio',
  meaning: 'The Art of Being',
  descriptor: 'The Art of Being, Art Studio',
  town: 'Unawatuna',
  tagline: 'A creative experience by the sea.',
  description:
    'TAB Studio (The Art of Being) is a pottery and art studio steps from the ocean in Unawatuna, Sri Lanka. Wheel throwing, hand building and paint-your-own workshops in small groups of six.',

  contact: {
    phoneDisplay: '+94 76 756 0884',
    phoneDigits,
    tel: `tel:+${phoneDigits}`,
    telegram: `https://t.me/+${phoneDigits}`,
    whatsapp: {
      booking: wa("Hi TAB Studio, I'd like to enquire about booking a pottery workshop."),
      question: wa('Hi TAB Studio, I have a question about your pottery sessions.'),
      private: wa("Hi TAB Studio, I'd like to enquire about a private pottery session."),
    },
  },

  /** From the studio's Google Maps listing. */
  location: {
    address: ['Yaddehimulla, Koswattage Watta', 'Unawatuna 80600', 'Sri Lanka'],
    plusCode: '265W+WR Unawatuna',
    mapsUrl: 'https://maps.app.goo.gl/SAErGib3TpNCWuYB6',
  },

  social: [
    { label: 'Instagram', url: 'https://www.instagram.com/theartofbeing.artstudio/' },
  ],

  /**
   * Current workshop price. Leave as `null` until the owner confirms it:
   * the page then asks visitors to message for the current rate.
   * Example: { amount: 'LKR 5,000', note: 'per person' }
   */
  price: null as null | { amount: string; note?: string },

  seatsPerSession: 6,

  sessions: [
    { name: 'Morning', time: '09:00 - 11:00', start: '9 AM', end: '11 AM' },
    { name: 'Midday', time: '12:00 - 14:00', start: '12 PM', end: '2 PM' },
    { name: 'Afternoon', time: '15:00 - 17:00', start: '3 PM', end: '5 PM' },
  ],

  workshops: [
    {
      title: 'Pottery wheel throwing',
      icon: 'wheel' as const,
      text: 'Sit at the wheel, centre the clay and pull up your first pot with a potter beside you.',
    },
    {
      title: 'Hand building techniques',
      icon: 'hand-building' as const,
      text: 'Pinch, coil and slab. Shape cups, bowls and little sculptures without a wheel.',
    },
    {
      title: 'Paint your own pottery',
      icon: 'paint' as const,
      text: 'Choose a piece and glaze it in your own colours, patterns and ideas.',
    },
    {
      title: 'Clay, ceramics & culture',
      icon: 'amphora' as const,
      text: 'Learn the basics of clay and ceramics, and the craft traditions behind them.',
    },
  ],

  studioFeatures: [
    { title: 'Steps from the ocean', text: "The studio is a short walk from the beach, and you can see the sea from the balcony." },
    { title: 'A sea breeze', text: 'Fresh air comes in off the water while you work.' },
    { title: 'Time to slow down', text: 'Two hours with your hands in the clay and not much else to think about.' },
  ],

  /**
   * The person who leads the sessions. Guests name Malshi in their Google
   * reviews. Add a short bio in the studio's own words when there is one,
   * and put her photo at src/assets/teacher.jpg (or .png/.webp).
   */
  teacher: {
    name: 'Malshi',
    bio: 'Malshi is an interior designer, but she was always a potter at heart who wanted to live and wander by the sea. Now she gets to do both, and she shares that with everyone who comes to the studio.' as null | string,
    photoAlt: 'Malshi, who leads the pottery sessions at TAB Studio',
  },

  /**
   * Gallery photos live in src/assets/gallery/. Any image dropped in there
   * shows up on the page. Add an entry here, keyed by file name, to give it
   * proper alt text and, for a guest's photo, a credit.
   */
  gallery: {
    '00.jpeg': { alt: 'A woman and a young girl smile as they hold up a flower-shaped clay dish they painted, at the studio on the beach' },
    '02.jpeg': { alt: 'A young guest stands by a table of small clay pots on the beach while Malshi works at the wheel' },
    '03.jpeg': { alt: 'A hand with henna holds a small dark pot decorated with white dots, beside the wheel' },
    '04.jpeg': { alt: 'Malshi guides a child at the potter\'s wheel under beach umbrellas' },
    '05.jpeg': { alt: 'Malshi smiles as she helps a guest shape clay on the spinning wheel' },
    '06.jpeg': { alt: 'Seen from above, a child\'s hands and Malshi\'s centre clay on the wheel' },
    '07.webp': { alt: 'A guest and Malshi at the wheel in the shaded beach studio, with finished pieces on a small table' },
    '08.jpeg': { alt: 'Finished pots, shells and a candle laid out on a terracotta table' },
  } as Record<string, { alt: string; credit?: string }>,

  /**
   * Icon credits. Free Noun Project icons are CC BY 3.0 and must be credited.
   * Remove an entry if you replace that icon or buy a Noun Pro licence.
   */
  iconCredits: [
    { what: 'Pottery icons', by: 'Vectorstall', url: 'https://thenounproject.com/browse/collection-icon/pottery-ceramic-classes-line-glyphs-114192/' },
    { what: 'Location pin', by: 'Jason Santos', url: 'https://thenounproject.com/icon/location-pin-3994185/' },
    { what: 'Phone', by: 'komsiatun', url: 'https://thenounproject.com/icon/phone-call-8015924/' },
    { what: 'Menu', by: 'Xela Ub', url: 'https://thenounproject.com/search/?q=Xela%20Ub' },
  ],

  /**
   * Questions guests ask before they come, answered by the studio. Add, remove
   * or reword them here. A `{price}` in an answer becomes the price above, or
   * "message us for the current price" while it isn't set.
   */
  faq: [
    {
      q: 'Do I need any experience?',
      a: "None at all. Most guests have never touched clay before. Malshi guides you through every step, and you'll leave with a pot you made yourself.",
    },
    {
      q: 'Can I take my pot home?',
      a: 'Yes. What you make is yours, and you take it home with you.',
    },
    {
      q: 'Is there an age limit?',
      a: 'No. Children and grown-ups are both welcome, so it works well as a family activity.',
    },
    {
      q: 'What language are sessions in?',
      a: 'English.',
    },
    {
      q: 'What should I wear?',
      a: "Whatever you like. Come as you are, straight from the beach if you want.",
    },
    {
      q: 'Do I pay in advance?',
      a: 'No. Nothing is paid in advance, you pay at the studio on the day. {price}',
    },
    {
      q: 'What if my plans change?',
      a: "There's nothing to cancel and no fee, because you haven't paid anything. Just send us a WhatsApp message so we can offer your seat to someone else.",
    },
    {
      q: 'How long is a session, and how many people?',
      a: 'Two hours, with up to {seats} people in each session.',
    },
  ],

  /**
   * Real Google reviews, quoted word for word (typos and all). `stars` is the
   * rating the guest gave, out of five. A review can have the guest's own photo
   * beside it: `photo` is the file's place inside src/assets/, and `photoAlt`
   * describes it for people who can't see it. Keep each photo with the review
   * of the guest who is in it.
   */
  reviews: [
    {
      quote:
        "Malshi was amazing and you're crazy if you don't sign up for this experience. She had me looking like an expert pottery maker and it was so much fun. She awesome and very supportive an it was an incredible experience. I highly recommend it to any and everyone",
      name: 'Mike Foy',
      source: 'Google',
      stars: 5,
      photo: 'reviews/mike-foy.jpeg',
      photoAlt: 'A smiling guest holds up the small clay pot he made, decorated with shells, with the potter in an apron beside him at the beach studio',
    },
    {
      quote:
        'From my daughter and myself, we thank you so much Malshi, we had a beautiful time making pottery with you, at the beautiful Unawatuna beach🤍',
      name: 'Layal Barakat',
      source: 'Google',
      stars: 5,
      photo: 'gallery/00.jpeg',
      photoAlt: 'A woman and a young girl smile as they hold up a flower-shaped clay dish they painted, at the studio on the beach',
    },
    {
      quote:
        'Malshi did a great job showing us how to make pottery. It was so fun and a great experience on the beach.',
      name: 'Adriel Halliburton',
      source: 'Google',
      stars: 5,
    },
    {
      quote:
        'My first pottery session with Malshi! So glad I gave it a go. Loved every bit of the experience.',
      name: 'Vish Gunathilake',
      source: 'Google',
      stars: 5,
    },
  ] as { quote: string; name: string; source: string; stars: number; photo?: string; photoAlt?: string }[],
};

export type Site = typeof site;
export type WorkshopIcon = 'wheel' | 'hand-building' | 'paint' | 'amphora';
