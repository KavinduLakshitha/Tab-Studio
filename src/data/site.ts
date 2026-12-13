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
    { name: 'Morning', time: '09:00 – 11:00', start: '9 AM', end: '11 AM' },
    { name: 'Midday', time: '12:00 – 14:00', start: '12 PM', end: '2 PM' },
    { name: 'Afternoon', time: '15:00 – 17:00', start: '3 PM', end: '5 PM' },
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
    { title: 'Beachside', text: 'Just steps from the ocean in Unawatuna.' },
    { title: 'Sea view', text: 'A calm, open view of the ocean from the studio balcony.' },
    { title: 'Fresh sea breeze', text: 'Work, breathe and create in a naturally refreshing space.' },
    { title: 'Boosts creativity', text: 'The sound of the waves helps you feel inspired and present.' },
    { title: 'Relax & reconnect', text: 'A peaceful, mindful escape from the daily routine.' },
    { title: 'A mindful break', text: 'Slow down, be in the moment and enjoy something hands-on.' },
  ],

  /**
   * Icon credits. Free Noun Project icons are CC BY 3.0 and must be credited.
   * Remove an entry if you replace that icon or buy a Noun Pro licence.
   */
  iconCredits: [
    { what: 'Pottery icons', by: 'Vectorstall', url: 'https://thenounproject.com/browse/collection-icon/pottery-ceramic-classes-line-glyphs-114192/' },
    { what: 'Sea', by: 'iconisme', url: 'https://thenounproject.com/icon/sea-8369433/' },
    { what: 'Location pin', by: 'Jason Santos', url: 'https://thenounproject.com/icon/location-pin-3994185/' },
    { what: 'Phone', by: 'komsiatun', url: 'https://thenounproject.com/icon/phone-call-8015924/' },
  ],

  /** Real Google reviews, quoted word for word. */
  reviews: [
    {
      quote:
        "Malshi was amazing and you're crazy if you don't sign up for this experience. She had me looking like an expert pottery maker and it was so much fun.",
      name: 'Mike Foy',
      source: 'Google',
    },
    {
      quote:
        'Malshi did a great job showing us how to make pottery. It was so fun and a great experience on the beach.',
      name: 'Adriel Halliburton',
      source: 'Google',
    },
    {
      quote:
        'My first pottery session with Malshi! So glad I gave it a go. Loved every bit of the experience.',
      name: 'Vish Gunathilake',
      source: 'Google',
    },
  ],
};

export type Site = typeof site;
export type WorkshopIcon = 'wheel' | 'hand-building' | 'paint' | 'amphora';
