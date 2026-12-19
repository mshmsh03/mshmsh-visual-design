# Catalogues: raw material for options

Lists to grow options from. They are starting points, never answers: ground every pick in the client's own material (`directions.md`), and shift framework-default hues toward the brand. Many palettes below start from stock web colours (#DC2626, #2563EB, #059669, slate #0F172A, muted #475569), and used raw they look default. Contrast ratios below were computed (WCAG 2) and spot-checked. Palette, pairing and pattern data condensed from ui-ux-pro-max (MIT, Next Level Builder); see THIRD-PARTY-NOTICES.md.

An option is usually **style family + palette + type pair + layout**. Options should differ on at least two of: style family, palette (light/dark, warm/cool), type genre, density, layout.

## Contents
1. Style families
2. Palettes by trade
3. Type pairings (Latin + Kurdish/Arabic)
4. Arabic-script Google fonts
5. Print identity styles
6. Social sizes and safe zones

---

## 1. Style families

RTL fit: **Good** survives Kurdish/Arabic; **Partial** relies on uppercase, tracking, italics or a Latin-only display face, so it needs an Arabic-script equivalent.

| Style | Look | Best for | Risk | RTL |
|---|---|---|---|---|
| Swiss minimal | strict grid, near-black on white, one accent, radius 0-4, no shadows | companies, pharmacy, invoices, back office | template-y without a strong typeface | Good |
| Poster minimal | one giant headline (clamp 3-12rem, 900), one hot accent, radius 0 | portfolio, launch, fashion | useless for catalogues and forms | Partial |
| Editorial magazine | asymmetric columns, pull quotes, big photos | story pages, menus with a story, reports | drop caps have no Arabic equivalent | Partial |
| Soft UI | low soft shadows, ~10px radius, calm colours | clinics, business tools | the generic "modern SaaS" look unless the palette is distinctive | Good |
| Brutalism | raw type, visible borders, instant states, radius 0 | design portfolios, counter-culture | clients may read it as broken | Good |
| Neubrutalism | thick black outlines, hard offset shadows, bright fills | youth shops, events, creative tools | a 2022-24 trend; playful only | Good |
| Bauhaus | red/blue/yellow geometric blocks, poster energy | studios, culture, brand-forward apps | abrupt 0ms states | Partial |
| Vibrant blocks | big saturated sections, large type, scroll-snap | food delivery, youth brands, events | the data's neons are garish; use brand hues | Good |
| Cinema dark | layered near-blacks, one accent, crisp borders | night events, music, media | glow overuse is a tell; avoid pure #000 | Good |
| Nature distilled | muted clay, sand, olive, soft organic radii | cafes, bakeries, organic, artisan | the cream+serif+sage "tasteful default" trap | Good |
| Paper / e-ink | paper off-white, ink black, no motion, reading first | text menus, documents, long reads | low energy for selling | Good |
| Vintage analog | faded film tones, grain, polaroid frames | cafes, photographers, retro brands | filters cost performance; can turn muddy | Good |
| Academia | mahogany dark, parchment, brass, serif | heritage restaurants, bars, premium courses | heavy and niche | Partial |
| Hand-drawn | paper texture, wobbly borders, marker type | kids, playful menus, craft | unprofessional for money or legal | Partial |
| Tactile skeuo | real materials, glossy pressable buttons | premium hardware, games | heavy, dated if overdone; imitation material is a tell | Good |
| 3D showcase | rotatable product on a studio backdrop | car dealers, furniture, electronics | heavy; needs photo + spec fallback | Good |

**Modifiers** (offer separately; combine with any style): density (spacious / standard / dense), a type-led headline, high contrast (7:1 text).
**Avoid as defaults:** glassmorphism, aurora/mesh gradients, synthwave, Y2K, cyberpunk/terminal outside games and dev tools, claymorphism outside kids' products.

## 2. Palettes by trade

Format: primary (text on it) · secondary · accent (text on it) · background · text · border. Where white text failed on a data colour, the darker fix that passes is given instead, with the original in brackets.

**Restaurant / food / cafe** (avoid blue for appetite; always add an icon to errors when primary is red)
- A. Appetising red + gold: #DC2626 (white 4.83) · #F87171 · #A16207 (white 4.92) · bg #FEF2F2 · text #450A0A · border #FECACA
- B. Cafe brown + cream: #92400E (white 7.09) · #B45309 · accent of your own (the data collapsed it into primary) · bg #FEF3C7 · text #78350F · border #FDE68A
- C. Terracotta + herb green: #9A3412 (white 7.31) · #C2410C · #047857 (white 5.48) [#059669] · bg #FFFBEB · text #0F172A
- D. Dark roast: #3C2415 (white) · #6F4E37 · #A67B5B (decoration only) · bg #DEB887 · text #1A0F09 (10.1)
- E. Burgundy fine dining: #722F37 (white 9.65) · #800020 · #A52A2A (white 7.08) · bg #FDF5E6 · text #2C1810 (15.6)
- F. Earthy artisan: #8B4513 (white 7.10) · #6B7B3C (white 4.64) · clay #C67B5C (large text only) · bg #F5F0E1 · text #1A1A1A

**Education / courses**
- A. Progress teal + achievement orange: #0F766E (white 5.47) [#0D9488] · #2DD4BF · #EA580C (black) · bg #F0FDFA · text #134E4A
- B. Kids learning: #2563EB (white 5.17) · #F59E0B · #EC4899 (black) · bg #EFF6FF
- C. Academia (premium): brass #C9A962 on #1C1714 (7.90) · #8B2635 (white 8.65) · text #E8DFD4

## 3. Type pairings (Latin + Kurdish/Arabic)

★ = a real sibling: the same family or a shared designer, so the two scripts match by design. Every Kurdish/Arabic face below was **checked against the full Sorani alphabet** (section 4). Popular fonts that lack Kurdish letters are left out on purpose.

| Voice | Latin | Kurdish/Arabic partner (all cover every Sorani letter) |
|---|---|---|
| Data, price lists, invoices | IBM Plex Sans | ★ IBM Plex Sans Arabic |
| Corporate, healthcare, manufacturing | Source Sans 3 | ★ Mada (shares a designer with Source Sans) |
| Clinics, pharmacy | Figtree + Noto Sans | ★ Noto Sans Arabic |
| Brands already using Montserrat | Montserrat | the client's own Kurdish face, or Noto Kufi Arabic / Beiruti at a matching weight (Alexandria, Montserrat's Arabic sibling, lacks Kurdish letters) |
| Retail, e-commerce | Nunito Sans, Figtree | Vazirmatn, Fustat, Beiruti |
| Playful, kids, rounded brands | Baloo 2 / Fredoka | Playpen Sans Arabic, Zain (check joins by eye) |
| Restaurant, menus, elegant | a characterful serif with a reason | Amiri or Noto Naskh Arabic headings + Vazirmatn body |
| Bold statement, events, construction | Bebas Neue / Barlow Condensed + Source Sans 3 | Noto Kufi Arabic Black, Kufam, or Noto Sans Arabic at narrow width (wdth 62.5) + Mada |
| Editorial, reading | Literata, Crimson Pro, EB Garamond | Noto Naskh Arabic, Vazirmatn (+ Parastoo as its serif), Scheherazade New |
| Luxury | Bodoni Moda + Jost | Amiri or Noto Naskh Arabic headings + Vazirmatn light body |
| Heritage, calligraphic accent | Abril Fatface (hero only) | Aref Ruqaa display + Noto Naskh Arabic |

Generic defaults that don't count as a designed option: Inter + Inter, Poppins + Open Sans, Roboto (except a deliberate Material look).

## 4. Arabic-script Google fonts

All are OFL. Google's `arabic` subset tag does **not** mean a font can write Kurdish. On 2026-10-22 every font below was downloaded from the official google/fonts repository and checked with `glyph_check.py` against all 34 Sorani letters, Eastern digits, Arabic punctuation and Latin. On 2026-12-17 all 62 families then carrying the tag were checked again for the 34 letters: 32 pass, 30 fail.

**Cover every Sorani letter (safe for Kurdish):**

| Family | Weights | Variable | Best role |
|---|---|---|---|
| Noto Sans Arabic | 100-900 | wght + width 62.5-100 | UI workhorse; condensed for tight spaces |
| Noto Kufi Arabic | 100-900 | wght | geometric headings and UI, heavy weights for food brands |
| Noto Naskh Arabic | 400-700 | wght | reading serif, formal |
| IBM Plex Sans Arabic | 100-700 | no | text, data, price lists (pairs with IBM Plex Sans) |
| Vazirmatn | 100-900 | wght | UI body and headings, long text |
| Mada | 200-900 | wght | UI (Source Sans sibling) |
| Beiruti | 200-900 | wght | UI and headings |
| Fustat | 200-800 | wght | UI |
| Estedad | 100-900 | wght | UI |
| Zain | 200-900 + italics | no | rounded UI (check joins by eye) |
| Kufam | 400-900 | wght | geometric headings |
| Reem Kufi | 400-700 | wght | geometric Kufi headings (lacks some Arabic punctuation) |
| Amiri | 400/700 | no | classical Naskh, formal, menus |
| Scheherazade New, Lateef, Harmattan | various | no | reading text (SIL) |
| Parastoo | 400-700 | wght | serif partner for Vazirmatn; its ھ (U+06BE), which some Kurdish text uses for h, has no end-of-word form, so at the end of a word it shows standalone (`glyph_check.py --joins`, 2026-12-19) |
| Playpen Sans Arabic | 100-800 | wght | playful, handwritten |
| Aref Ruqaa | 400/700 | no | calligraphic headings (lacks some Arabic punctuation) |
| Jomhuria, Katibeh | 400 | no | display only |
| Mirza | 400-700 | no | reading serif with four weights |
| Marhey | 300-700 | wght | soft, playful display |
| Cascadia Mono, Cascadia Code | 200-700 + italics | wght | monospace: codes, receipts, technical labels (check joins by eye) |
| Google Sans | 400-700 + italics | wght | neutral sans (Google's own product face) |
| Noto Sans Arabic UI, Noto Naskh Arabic UI | as the base families | wght | the Noto faces with shorter line metrics, for tight labels |
| Reem Kufi Fun, Reem Kufi Ink, Aref Ruqaa Ink | 400-700 | Fun only | colour-font versions; many print and design tools flatten or drop colour fonts, so test the export |

Noto Nastaliq Urdu also has every letter, but nastaliq is not how Sorani is set: don't offer it for Kurdish.

**Lack Kurdish letters (don't offer for Kurdish text):** each falls back to another font for the missing letters, which gives mixed shapes inside words.

| Family | Missing |
|---|---|
| Alexandria, Almarai, Badeen Display, Blaka (all three styles), Cairo, Cairo Play, Changa, El Messiri, Handjet, Lalezar, Lemonada, Markazi Text, Rakkas, Thabit | ڕ ڵ ە ۆ ێ |
| Rubik, Vibes | ڕ ڵ ھ ە ۆ ێ |
| Alan Sans, Baloo Bhaijaan 2, Firjar, Oi, Qahiri | ڕ ڵ ۆ ێ |
| Alkalami, Ruwudu | چ ڕ ڵ ھ ە ێ |
| Gulzar | ڕ ڤ ڵ ە ۆ ێ |
| Amiri Quran | پ چ ڕ ژ ڤ ک گ ڵ ھ ە ۆ ێ (Quran text only) |
| Alyamama | ە |
| Readex Pro | پ چ ڕ ژ ک گ ڵ ھ ە ۆ ی ێ (Arabic only) |
| Tajawal | چ ڕ ژ ک گ ڵ ھ ە ۆ ی ێ (Arabic only) |

These are fine for Arabic-only pages. Fonts not listed here haven't been checked: run `glyph_check.py <font> --sets kurdish` first, and render `بەخێربێن بۆ چێشتخانەکەمان · ڕۆژ · گوڵ · ڤیدیۆ · پارە · ھ`.

Brand-licensed Kurdish families seen in real client work (not on Google Fonts): the UniSIRWAN family (Adelle, Somar, Ping). Use only with the client's licence.

## 5. Print identity styles

Business card 85x55 mm, print-ready PDF, 3 to 5 mm bleed, 300 dpi, two typefaces at most. Mirror the layout on the Kurdish/Arabic side.

| Style | Colours | Type | Finish | For / not for |
|---|---|---|---|---|
| Corporate minimal | #0F172A #1E3A8A white / #64748B #E2E8F0 | geometric sans | matte, spot UV | consulting, legal / youth |
| Classic traditional | #0F172A #1E3A8A #D4AF37 | traditional serif | emboss, gold | heritage, law / startups |
| Swiss minimal | white #000 #DC2626 | grid sans | matte | architecture, corporate / ornate |
| Monochrome elegant | #000 white #D4AF37 | serif + sans | foil, emboss | luxury, photography / playful |
| Dark premium | #0F0F0F #1A1A1A #D4AF37 | bold sans | matte + metallic | nightlife, premium cars / medical |
| Industrial raw | #374151 #78716C #F97316 | condensed bold | raw textures | manufacturing, construction / luxury |
| Bold dynamic | #DC2626 #F97316 #FBBF24 | condensed bold | gloss | sports, automotive / calm corporate |
| Warm organic | #8B4513 #228B22 #DEB887 | friendly serif | kraft, uncoated | organic food, cafes / tech |
| Retro vintage | #8B4513 #CA8A04 #DC2626 | vintage serif | letterpress | food, beverage, artisan / tech |
| Fresh modern | #10B981 #0EA5E9 white | rounded sans | matte | pharmacy, clinics / heavy industry |

Avoid as defaults: "modern tech" (indigo/violet gradients) and "gradient modern": both are AI-look tells in print too.

## 6. Social sizes and safe zones

Checked December 2026 in a research round. Platforms change these: look at the platform's own help page before a big campaign. Sources come first from the platform; **secondary** means the page could only be read through a search summary, and **press** means a news report, not the platform. All sizes are in px, width x height.

| Placement | Size | Keep clear / limits | Source |
|---|---|---|---|
| YouTube thumbnail, video | 3840 x 2160 recommended (16:9); at least 640 px wide; JPG or PNG; up to 50 MB on desktop | none given; the face or object and 3 to 4 words still have to read at 200 px wide (the skill's own rule) | https://support.google.com/youtube/answer/72431?hl=en |
| YouTube thumbnail, Short | 2160 x 3840 (9:16) | same page | https://support.google.com/youtube/answer/72431?hl=en |
| Reels ad (and the Reels safe zone) | 1440 x 2560 (9:16), JPG or PNG | keep about 14% of the top, 35% of the bottom and 6% of each side free of text, logos and key elements (about 269 px, 672 px and 65 px on 1080 x 1920; computed) | https://www.facebook.com/business/ads-guide/update/image/instagram-reels (the Arabic-language copy of the page; the English summary gives the same numbers) |
| Stories ad | 1080 x 1920 (9:16) | keep about 14% (250 px) at the top and the bottom free; this page gives no larger bottom zone and no side rule. **Secondary** | https://www.facebook.com/business/help/2222978001316177 |
| Instagram feed photo | resized to 1080 px wide; the original resolution is kept for ratios from 1.91:1 to 4:5 (1080 x 566 to 1080 x 1350). **Secondary** | older help text said 3:4; the skill's default stays 1080 x 1350 | https://help.instagram.com/1631821640426723/ |
| Instagram file | JPEG, at most 8 MB, sRGB (other colour spaces are converted to sRGB). **Secondary** | do not upload CMYK or Display P3 files | https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media |
| Instagram profile grid | 3:4 tiles, centre-cropped, **press-reported only** (January 2025). No Instagram help page states it | a 4:5 post loses a little at its left and right in the grid; keep key content (a brand mark, a name) inside the centred 1012 px of a 1080 x 1350 post (1350 x 0.75 = 1012.5, computed). The full post still opens uncropped. Check the live profile before relying on it | https://petapixel.com/2025/01/23/instagram-swaps-square-profile-grids-for-rectangles/ |
| TikTok in-feed ad | 9:16, at least 540 x 960, MP4 or MOV, up to 500 MB | the safe zone is **not a fixed number**: it moves with caption length and add-ons. TikTok gives downloadable template files, with a separate **Arabic (RTL) version**: use that one for Kurdish and Arabic | https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads?redirected=1 |
| LinkedIn single-image ad | 1.91:1 = 1200 x 627 (the help page text says 628); 1:1 = 1200 x 1200 (at least 360); 4:5 = 720 x 900; JPG, PNG or GIF, at most 5 MB. **Secondary** | none given | https://www.linkedin.com/help/lms/answer/a426534/single-image-ads-advertising-specifications?lang=en |
| X image ad | 1:1 = 1200 x 1200; 1.91:1 = 1200 x 628; PNG or JPEG, at most 5 MB; website card 800 x 418 or 800 x 800; newer ratios 4:5 = 1440 x 1800 and 2:3 = 1080 x 1620. **Secondary** | none given | https://business.x.com/en/help/campaign-setup/creative-ad-specifications |
| WhatsApp Status | 1080 x 1920 (9:16) is a **convention**, not a platform rule | no official WhatsApp source for size, text length or safe zone was found (third-party pages disagree), so no source is given; treat it like Stories, keep text away from the top and bottom where the app puts its own buttons, and look at it in the app before delivering | no source found |

- **Ads and organic posts.** The Reels and Stories rows come from Meta's *ad* pages. No organic Stories or Reels source was found, so use the same zones for organic posts and say they are the ad figures.
- **Stories and Reels are different.** Don't use one rule for both: Stories keep 14% top and bottom; Reels keep 14% top and 35% bottom and 6% at the sides.
- **How much text.** No platform publishes a word limit for an image. "About 20 words at most" is the skill's own rule, and no study stands behind it.
- **Colour and format.** sRGB is the only colour space the platforms promise to keep. Instagram turns PNG into JPEG on upload (secondary), so a thin-line logo can pick up blocking: export at exactly 1080 px wide and look at the posted result.
- **Kurdish and Arabic.** TikTok publishes an RTL version of its safe-zone file because the caption, buttons and profile sit on the other side in Arabic-language regions. Meta gives the same side margin (6%) for both. No platform says what happens with Sorani; the Arabic setting is the closest.
