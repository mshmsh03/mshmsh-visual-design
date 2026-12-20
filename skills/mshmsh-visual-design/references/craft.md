# Craft: the numbers behind good options

Use this file in two ways: to build options that are good on their own terms, and to review existing pieces. Every rule here shapes options. None of them overrules a pick: if the person picks something outside these numbers, it's theirs.

## Contents
1. Know the piece first
2. Typography
3. Colour
4. Layout and spacing
5. Surfaces, depth and corners
6. Imagery and icons
7. Words on the piece

---

## 1. Know the piece first

The same project has pieces with different jobs. Decide the mode per piece, because it changes the rules:

| Mode | The viewer... | Examples | What may vary |
|---|---|---|---|
| **Persuade** | notices, decides and acts | poster, social post, ad, pack front, menu cover, shop sign | everything: the design is the argument |
| **Read** | takes in information | the back of a pack, a letter, the inside of a menu, a price list, guidelines | the reading structure; never the reading column itself |
| **Show** | looks at the work itself | portfolio, a showpiece, an illustration print | presentation and pacing |

A price list is Read even when its brand is loud: the brand lives in precise details (colour on the frame, the typeface, one signature element), not in decoration.

## 2. Typography

**Pick faces for a reason.** A face from the subject's world (a sign painter's grotesk for a street-food brand, a sturdy slab for a contractor), and one family or two clearly different ones. A third face only for a job nothing else can do. Never two faces in one headline. The client's brand faces always win, including fonts lists call "overused" (Montserrat on a brand that owns it is right).

**Overexposed defaults to avoid unless chosen on purpose:** Inter, Roboto, Open Sans, Poppins, Lato, Geist, Space Grotesk, Plus Jakarta Sans, Outfit, DM Sans as the only face; Instrument Serif, Fraunces, Playfair Display, Cormorant, DM Serif as the "premium" shortcut. Monospace only for real code or for money columns in an app.

**Scale:**
- 2 to 3 sizes do the visible work, 5 at most. The headline at least 4x the body size. If two sizes look almost the same, make them the same.
- Print sizes: body 8 to 11 pt (menus 9 to 11, business cards 7.5 to 9), never below 6 pt for anything, legal text on packs at the legal minimum (`packaging.md`). Posters and posts: sizes for distance and for a phone (`graphic.md` section 3).

**Lines:**
- Measure 45 to 75 characters (about 65ch). Body leading 1.5 (1.45 to 1.6). Display leading 0.95 to 1.1.
- Latin display tracking -0.02 to -0.04em, tighter as size grows. Body tracking 0. Small caps labels at most +0.03em.
- Headlines: at most 2 lines and about 32 characters (do the arithmetic: characters per line ≈ line width ÷ (font size × 0.5)). Balance the line breaks by hand. More space above a heading than below it.
- **Kurdish and Arabic follow their own rules** (no tracking, 1.55 to 1.85 leading, a size from about 1.0x the Latin for a Kufi to 1.3x for a Naskh, started from `glyph_check.py --pair`): see `rtl-kurdish-arabic.md`.

**Details:** tabular figures for prices and tables; curly quotes; the `…` character; a non-breaking space between number and unit; secondary text is the same face in a muted colour, not a lighter weight; justify only with real hyphenation (never Kurdish or Arabic with stretched gaps); no centred paragraphs over 3 lines.

## 3. Colour

**Start from something real:** the brand guide, the logo, the client's printed menu, the shopfront, the product photo. Sample exact values, and record any deliberate deviation from the guide.

**Pick a strategy before colours** (a good axis for options):
- **Restrained:** tinted neutrals + one accent. The floor for pieces that are read.
- **Committed:** one strong colour owns 30 to 60% of the surface.
- **Fields:** sections are flat full-bleed colours, each with its own ink, told apart by lightness, not just hue.
- **Drenched:** the surface is the colour.

**Light or dark?** Write one sentence about the physical scene: who uses it, where, under what light ("a cashier under fluorescent light at 11pm", "a family choosing dinner on a phone in the car"). Let that decide, never the category.

**Roles, named once:** ground, surface (2 to 6 lightness points from the ground), text, muted text, one accent + its ink, rules and borders. Every colour on the piece is one of them; a new value is a second palette starting. On colour, tint secondary text from that hue; never grey on colour.

**Proportions:** ground 70 to 90%. **One accent**, on the action and at most one other recurring thing, small (around 5 to 10% of the piece). Never small accent-coloured text (yellow on white fails), never an accent that looks like a warning.

**Contrast** (compute with `scripts/contrast.py`): body text 4.5:1, large text 3:1, icons and fine lines 3:1. Measure on the real background, including images and scrims. On paper, check the printed proof too: ink on uncoated stock loses contrast. When a pair fails, run `scripts/palette.py pair <colour> --on <ground>`: it gives the nearest colour of the same hue that passes, darker and lighter, instead of a guess by eye.

**Steps of one colour** (tints and shades, a light and a dark version): run `scripts/palette.py ramp <colour>` for 11 even steps at the same hue. Lightening or darkening a saturated colour in RGB shifts its hue and clips a channel; the ramp lowers the chroma instead and says which steps it lowered.

**Dark grounds are designed, not inverted:** a tinted deep ground (e.g. a warm black made from the brand colour with its saturation nearly off, like #16120F), panels a step lighter, softer light text, brand colour on the frame, no glow. A brand brown as the ground with darker brown panels looked "muddy".

**Screen colour and print colour differ:** bright RGB colours dull in CMYK. Run `scripts/cmyk.py colours` on the palette to see the printed value and the shift, then check brand colours against a printed proof before promising them (`print.md` section 3).

**Reasons a client can check.** Give a colour option reasons from this client: the product, the place, the competitor wall, the print process. Don't quote colour-psychology figures. The popular ones ("colour raises brand recognition by 80%", "62 to 90% of a first judgment is colour") trace back to no published study. What research does support is fit: people judge whether a colour suits the product. A colour is also only an asset where the competitors don't share it: in a hand count of the 100 most valuable global brands (2026), 30 marks were blue, 25 black or one-colour and 22 red, so blue sets nobody apart by itself.

## 4. Layout and spacing

- **Structure follows the job.** Decide what the piece is for and what comes first, then let that decide the layout. Show the real product (the real menu, the real numbers) rather than abstract boxes.
- **The frame:** equal outer margins (about 5 to 8% of the short side on posters and posts, at least the printer's safe zone on print). Asymmetry lives inside the grid, never in the frame. One grid per piece. Constrain the text measure, not the whole piece.
- **A spacing scale** (on screens a 4px base: 4, 8, 12, 16, 24, 32, 48, 64, 96; on paper a 1 mm base). Proximity before containers: tight inside groups, generous between them. One value everywhere is monotonous; random values everywhere read as machine-made.
- **Rest vs hole:** empty space is placed only where something closes it. Half a piece of nothing, text in one half and nothing in the other, or pictures of unequal height in a row are holes.
- **Boxes are the lazy container.** Never a grid of identical icon + heading + text boxes as the structure. Use rows, fields of colour, alignment and type instead.
- **Symmetry is a real option.** Formal clients (contractors, official letters) have asked for "formal / symmetric" and rejected diagonals on a symmetric brand. Menus and printed price lists: equal, symmetric parts with equal white space, 5 text sizes at most. Asymmetry isn't automatically better.
- **Each size is its own composition:** a story is not a post with more sky. Re-author the line breaks and re-crop the pictures per format.
- **Squint test:** blurred, can you still find the primary element, the secondary one and the groups, in order?

## 5. Surfaces, depth and corners

- **Flat by default.** Areas differ by one tone step, not lines and shadows. A border or a shadow, never both. One shadow role or none.
- A shadow needs an offset and a soft blur. A zero-offset coloured halo is glow, and glow is decoration.
- **Radius by role:** for example panels larger, badges and labels smaller, an inner shape smaller so it follows the outer curve, fully round only for chips and marks. Square and full pill are both strong choices; the same soft radius on everything is the weak default.

## 6. Imagery and icons

**Images, in order of preference:**
1. The client's own photos (the real shop, dish, product, team), with the brand's real artwork and logo files (never redrawn or retyped).
2. Generated images written as a photographer's brief (subject, angle, light, background, ratio, "no text"), labelled as generated.
3. Real pictures of the subject's world from open collections (Wikimedia Commons, Openverse, museum archives: old postcards and maps of the city, materials, the trade), licence checked (CC0/PD/CC BY/BY-SA), credited, and never passed off as the client's own.
4. Drawn from the subject (its own objects, one graphic language, three levels of detail).
5. Type and colour alone, which is legitimate.

**Rules:**
- One treatment for every photo on a page (untouched, or all greyscale, or all multiplied on a field), and two aspect ratios for most pictures.
- No device mockups, stock 3D blobs, people-at-laptops, gradient blobs, colour washes, duotone or tilted polaroids by default.
- Bright and natural beat dark and moody unless the brand is night-time. A picture leads its piece or stays small.
- Pictures need about 300 ppi at their placed size for what is held in the hand, and less for what is seen from further away (about 150 at a metre, 100 to 150 for a poster across a room): `print.md` section 3, and `handoff.py ppi` works it out. Check by placed size, not file size.

**Icons:**
- One set (Lucide, Phosphor or Tabler, or icons drawn from the client's own material), one stroke weight, one size per role. Match visual weight: two bold icons beside thin ones looked wrong.
- No emoji or dingbats as icons (and ➜ ✎ ® may not exist in the font).
- Mirror directional icons in right-to-left.
- An icon that needs words to be understood gets the words beside it.

## 7. Words on the piece

- **Headlines** say what this is, in the client's own terms: the name, what it is ("Coffee roasted in Slemani"), the claim, the instruction, or the place and moment. About 32 characters, 2 lines at most. Avoid "Welcome to", "X, reimagined", "Elevate your Y", tricolons ("Fast. Simple. Secure."), "not just X, it's Y", and one word styled differently.
- **The action** names what to do and how: "Order on WhatsApp 0750 …", "Friday 7pm, Sulaymaniyah", "Scan for the menu". One action per piece.
- **Never invent proof:** no fake testimonials, customer counts, ratings, prices or logos. Sample content (dish names, prices) is expected so the design is judged at real density, but list every invented sample for the client to replace.
- Specific nouns and real numbers ("38 seats", "open 4pm to 11pm") beat adjectives ("cosy", "premium").
- Kurdish written by Claude goes on the "Text to check" list.
