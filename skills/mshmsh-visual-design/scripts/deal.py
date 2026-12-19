#!/usr/bin/env python3
"""
deal.py - deal design directions at random, so the options are not the model's favourite default.

A model asked to invent three directions returns the category default three times. This script
deals them instead: five by default, each from a different family, filtered by what the client
actually has. Claude then grounds each dealt card in the client's own material
(references/directions.md) and the person picks. Idea adapted from taste-skill's dealer
(leonxlnx, MIT); the directions are written for this skill.

A family is never dealt twice. --have and --exclude drop directions; --sector, --tone and the
history only decide which come first, so when they match too few families the others fill in.
When fewer families fit than --options asks for, fewer are dealt, and the header says so.

Usage:
    python deal.py --kind identity --sector honey --have both-languages
    python deal.py --kind print --sector restaurant --options 4     # they asked for four
    python deal.py --kind packaging --sector sweets --have variants,product-photo
    python deal.py --kind illustration --sector bakery
    python deal.py --kind graphic --sector events --have photos
    python deal.py --kind graphic --tone formal --seed 4821   # reproducible
    python deal.py --list [--kind graphic]                     # every direction, one line each
    python deal.py --show price-board-menu                     # one full card

--kind: print, identity (logos and brand systems), packaging (boxes, labels, pouches),
    illustration (style families), graphic (posters, social posts, ads).
--have (what really exists): photos, many-photos, product-photo, strong-name, items, brand-art,
    both-languages, real-data, archive, variants (several flavours or sizes), illustrator (someone
    can draw, or budget for it). Without --have nothing is filtered; needs are printed.
--tone: quiet, bold, warm, technical, playful, formal, luxury.
History of recent deals: ~/.mshmsh-visual-design/history.json (the last 5 per kind go last).
Use --no-history to neither read nor write it.
"""
import argparse
import json
import os
import random
import sys
import time

D = []


def d(kind, id, name, family, what, subject, layout, needs, fits, tones, watch, rtl="", local=""):
    # local: a short phrase naming the visual source from Kurdistan and its trades the card is built on
    D.append(dict(kind=kind, id=id, name=name, family=family, what=what, subject=subject,
                  layout=layout, needs=needs, fits=fits, tones=tones, watch=watch, rtl=rtl, local=local))


# ---------------------------------------------------------------- print
d("print", "price-board-menu", "Price board menu", "board",
  "One board: items as rows, sizes as columns, prices on one line; categories as bold bands.",
  "The way the counter already talks about sizes and prices.",
  "A single strong grid; the signature items marked once.",
  [], ["fast-food", "street-food", "cafe", "restaurant", "menu"], ["bold", "playful"],
  "Prices tabular and aligned; the longest dish name in each language must fit.")
d("print", "mirrored-bilingual-menu", "Mirrored bilingual menu", "bilingual",
  "English on the left, the price on the centre line, Kurdish on the right; one type scale; same line counts.",
  "Both languages as equals.",
  "Three columns per row: English name, price, Kurdish name; descriptions forced to the same line count.",
  ["both-languages"], ["menu", "restaurant", "cafe"], ["formal", "quiet", "warm"],
  "Never mix languages inside one line; Kurdish set about 1.15x for optical match.")
d("print", "specimen-menu", "Specimen menu", "specimen",
  "Dishes as specimens: a drawing or cut-out photo at one scale, the name, one line, the price.",
  "The real dishes, drawn or photographed the same way.",
  "A grid of specimens with a few featured large.",
  ["items"], ["menu", "restaurant", "bakery", "cafe"], ["quiet", "playful"],
  "Needs consistent images; mismatched photos ruin it.")
d("print", "poster-menu", "Poster menu", "poster",
  "Loud flat brand colour, the heaviest type, the hero dish huge; secondary items in a strict list.",
  "The brand's loudest colour and its signature dish.",
  "Hero dish + headline on top half, strict list below.",
  [], ["street-food", "fast-food", "events", "menu"], ["bold", "playful"],
  "Heavy Kurdish face needed to match the Latin weight.")
d("print", "split-card", "Split card", "panel",
  "A brand-colour panel with the white logo on the leading edge; the details centred on white; the Kurdish/Arabic side mirrored.",
  "The brand colour and logo, nothing else.",
  "Panel about 1/3 of the width; name, title, contacts centred in the rest.",
  [], ["business-card", "company", "formal"], ["formal", "quiet"],
  "Nothing below 7.5 pt; panel on the right for the right-to-left side.")
d("print", "letterhead-strip", "Letterhead strip", "strip",
  "A slim full-bleed brand strip on the top edge, a white masthead, a footer bar; the typing area protected.",
  "The brand's colour and real artwork in the strip.",
  "Strip + masthead + generous body area + footer with contacts.",
  [], ["letterhead", "company", "formal"], ["formal", "quiet"],
  "Decoration lives in the header/footer, never in the text flow.")
d("print", "brand-art-ground", "Brand art ground", "art",
  "The brand's own artwork (a line drawing from their material) behind the content, with a faded edge, quiet type on top.",
  "Artwork taken from the client's own material, not invented.",
  "Artwork in one region, content clear of it.",
  ["brand-art"], ["letterhead", "menu", "card", "flyer"], ["warm", "formal"],
  "The faded edge keeps it from slicing through text or rules.")
d("print", "formal-centred", "Formal centred", "classic",
  "Centred, symmetric, one accent rule, generous equal margins.",
  "The client's formality, done well.",
  "Everything on the centre axis; hierarchy by size and weight only.",
  [], ["letterhead", "card", "certificate", "company", "formal"], ["formal", "quiet"],
  "Honest conservative option; margins must be equal to the millimetre.")

# Print directions built on a visual source from Kurdistan and its trades. Each needs nothing from the
# client but their own name and details, and each says in `watch` what makes it pastiche.
d("print", "sign-painter-board", "Sign painter's board", "signboard",
  "The piece is lettered like a bazaar shop sign: a brush-painted name with a thin outline and a drop shadow, two or three flat paint colours on a plain board colour, a painted frame line.",
  "The real sign above the client's shop or one from their street, photographed and traced for the letter shapes, not copied.",
  "Name painted large across the top third, the details in a plainer hand below, the frame line inside the trim.",
  [], ["menu", "cafe", "restaurant", "street-food", "shop", "flyer", "any"], ["bold", "playful", "warm"],
  "Pastiche if it is a 'hand-painted' font dropped on a texture: the letters must be redrawn with real brush logic. No folkloric clip art in the corners.",
  "A painted Kurdish name leads on the right, in its own brush-style Kurdish face; never a Latin brush style stretched over it.",
  "hand-painted lettering of bazaar shop signs")
d("print", "carpet-band-frame", "Carpet border frame", "band",
  "The page is laid out like a carpet or kilim: a quiet field in the middle and a border of bands (a wide band, thin guard stripes) that carry the name, the date or the address.",
  "The border's stripes and proportions come from a carpet or kilim the client owns or names, not from a pattern library.",
  "Field with the main content, a border about 6 to 10% of the short side, the guard stripes as rules between the bands.",
  [], ["menu", "letterhead", "card", "certificate", "hotel", "restaurant", "any"], ["warm", "formal", "luxury"],
  "Costume if the border is a generic 'oriental' pattern. Use few bands, one real source, and keep text out of the busy bands. No sacred calligraphy as decoration.",
  "The border is symmetric, so it does not flip; mirror only the text block inside it.",
  "the border of a carpet or kilim")
d("print", "tea-glass-pattern", "Tea glass and saucer pattern", "tea-pattern",
  "The istikan (the small waisted tea glass) and its saucer, drawn from the side and from above as flat shapes, repeated into a pattern or set as a lone sign on a quiet ground.",
  "The client's own glass and saucer, measured and traced, with their real rim band or gilt line.",
  "A repeat on one edge or the back of the piece, a single big glass on the front, the details in a calm block.",
  [], ["cafe", "restaurant", "menu", "tea", "bakery", "sweets", "card", "any"], ["warm", "playful", "quiet"],
  "A cup icon is clip art: draw the waist and the saucer's real proportions, in two colours at most.",
  "The pattern is symmetric and needs no mirroring; the text block follows the script's direction.",
  "the istikan tea glass and its saucer")
d("print", "ledger-receipt", "Shop ledger and receipt", "ledger",
  "The piece borrows a shop's paper: ruled columns, a stamp, a numbered line, an amount in a box, a duplicate-pad corner.",
  "The client's real receipt pad, ledger page or rubber stamp, photographed for its layout and type.",
  "Ruled grid with the items as lines and the total boxed; a stamp as the only decoration, set at a slight angle.",
  [], ["menu", "shop", "company", "card", "letterhead", "bakery", "pharmacy", "any"], ["warm", "technical", "playful"],
  "Pastiche if it uses fake coffee stains or aged paper. Borrow the structure and type only, with the real details inside.",
  "The ruled columns run right to left in Kurdish and Arabic, so the amount sits on the left end of its row.",
  "the stamp and ledger look of a shop receipt")
d("print", "dress-cloth-ground", "Dress cloth ground", "textile",
  "The weave or print of a woven or printed dress cloth (a fine stripe, a small repeat, a coloured border) as a quiet ground or an edge band.",
  "A swatch of the real cloth, photographed or scanned flat and redrawn in two or three colours.",
  "Cloth as the whole back or the edge band; the front keeps a clear area for the text.",
  [], ["card", "menu", "fashion", "boutique", "hotel", "gift", "any"], ["warm", "luxury", "quiet"],
  "Costume if it is a stock 'tribal' pattern. Use one real swatch, keep the repeat small and the contrast low behind text.",
  "A stripe or border reads the same in both directions; put the heavier edge on the reading-start side.",
  "the woven or printed cloth of a dress")

# ---------------------------------------------------------------- identity (logos and brand systems)
d("identity", "custom-letter-wordmark", "Wordmark with one custom letter", "type-led",
  "The name set in a face chosen for a reason, kerned by hand, with one letter redrawn to carry the idea; a compact mark is cut from that letter.",
  "The changed letter comes from the inventory: the ڕ's tail as the river by the shop, the o as a cup seen from above.",
  "Primary: the wordmark. Compact: the custom letter alone. Smallest: the same letter, thickened.",
  ["strong-name"], ["cafe", "restaurant", "shop", "studio", "brand", "company", "any"], ["quiet", "bold", "luxury", "formal"],
  "Generic if the face is a default; the custom letter must still read as the letter at 16px.",
  "Draw the Kurdish name as a matched wordmark from a real Kurdish-capable face; never stretch either script to equal width.")
d("identity", "letter-symbol", "First letter as the symbol", "symbol-led",
  "One letter (Latin or Kurdish) drawn as a symbol that also shows something: a ب as a bowl, an H as a beehive frame.",
  "The letter and the picture come from the name and the client's world at once.",
  "Lockup: symbol on the reading-start side of the name; stacked version for square places.",
  [], ["any"], ["bold", "playful", "quiet"],
  "Must read as the letter AND the idea; a letter in a circle is not a symbol.",
  "Pick which script's letter becomes the symbol on purpose; it leads every bilingual lockup.")
d("identity", "their-object", "Their object, drawn once", "symbol-led",
  "A pictorial mark of an object only this client has (the copper pot, the striped awning, the mountain behind the shop), reduced to three to five shapes.",
  "Photograph the real object, trace its silhouette, simplify until it survives 16px.",
  "Symbol beside or above the name; the symbol alone for stickers and the avatar.",
  [], ["cafe", "restaurant", "bakery", "honey", "sweets", "shop", "kiosk", "food", "any"], ["warm", "playful", "quiet"],
  "If it's a generic object (a cup, a leaf, a roof) it's clipart. It must be their specific one.")
d("identity", "motif-mark", "Motif into mark", "pattern-led",
  "A geometric motif from the place (a kilim diamond, a tile star, a brick bond, an embroidery border) becomes the mark and a pattern system.",
  "The motif's real source (the client's carpet, the old house's tiles) is named in the rationale.",
  "Mark from one motif unit; the repeat becomes packaging and backgrounds.",
  [], ["brand", "shop", "restaurant", "sweets", "honey", "hotel", "any"], ["warm", "luxury", "formal"],
  "Geometric marks look alike: check the competitor wall. Respect the source; no sacred calligraphy as decoration.")
d("identity", "seal-emblem", "Seal or stamp", "emblem",
  "The name in a ring, badge or stamp with the place and the year, like a maker's seal; works on kraft, cups, wax and rubber stamps.",
  "The seal's text and border come from the client's own world: the village, the founding year, a phrase they use.",
  "Primary: the full seal. Compact: the inner mark without text. Smallest: the inner mark thickened.",
  [], ["bakery", "honey", "sweets", "cafe", "craft", "food", "shop"], ["warm", "formal", "luxury"],
  "Small text dies at small sizes: the inner mark must stand alone. Invented 'since' years are dishonest.",
  "Text set on a curve needs extra care in Kurdish/Arabic: keep joins intact and the reading direction natural.")
d("identity", "mascot", "A character", "character",
  "A simple character from the brand's world (a bee for honey, the cat that sits at the shop) with a few expressions; its head is the compact mark.",
  "The character's look and habits come from a real story the client tells.",
  "Character + name as the primary; the head alone as avatar and favicon; a model sheet for future drawings.",
  [], ["kids", "sweets", "snacks", "cafe", "food", "kiosk", "honey"], ["playful", "warm"],
  "Costs a model sheet and many poses; childish for formal clients; never close to a known character.",
  "Mirror the character to face into right-to-left layouts; never mirror text inside it.")
d("identity", "type-system", "No symbol: a typographic system", "system",
  "The identity is a type pairing plus one graphic device (a bracket, a slash, a corner cut) used everywhere; the logo is the name set in it.",
  "The device is taken from something in the client's world (the shape of their door, a mark on their invoices).",
  "Wordmark + device; a monogram for square places.",
  [], ["studio", "company", "consultancy", "events", "clinic", "education", "any"], ["quiet", "formal", "technical"],
  "Weak at favicon size without a monogram; the device must be used consistently or it disappears.")
d("identity", "bilingual-lockup", "Two scripts, one mark", "bilingual",
  "Kurdish and Latin names drawn together as one lockup, matched in weight and optical height, sharing one element (a dot, a stroke ending, a cut).",
  "The shared element is what both scripts can carry naturally, found by drawing both names side by side.",
  "Stacked and side-by-side lockups, each script leading in its own market.",
  ["both-languages"], ["any"], ["formal", "warm", "quiet", "bold"],
  "Matching two scripts is slow work; never fake Arabic-looking Latin letters or Latin-looking Kurdish ones.",
  "The leading script is a recorded decision; check every join and Kurdish letter in the real font at small size.")
d("identity", "monogram", "Monogram", "emblem",
  "Two or three initials joined into one sign, sometimes framed; for families, hotels, firms and fashion.",
  "The initials the client actually uses (their stamp, their signature).",
  "Monogram as the compact mark; the full name in a quiet face as the primary lockup.",
  [], ["company", "hotel", "legal", "fashion", "family-business", "any"], ["formal", "luxury"],
  "Initials may mean nothing to customers; check for unwanted words or shapes in both scripts.")
d("identity", "sign-first", "Built for the shop sign", "system",
  "Designed for the shopfront first: heavy, high contrast, readable from across the street at night, then refined down for print and screens.",
  "The real street, the sign's size and the distance customers see it from.",
  "Primary as the sign lockup; refined versions for cups, menus and the avatar.",
  ["photos"], ["kiosk", "restaurant", "cafe", "shop", "fast-food", "street-food"], ["bold", "playful"],
  "Can look crude up close: needs a refined small-size version. Local rules may require Kurdish to lead on signs.",
  "Kurdish usually leads on signs in the Kurdistan Region; size both scripts for the same reading distance.")

# ---------------------------------------------------------------- packaging (boxes, labels, pouches)
d("packaging", "colour-coded-range", "Colour-coded range", "colour-led",
  "One fixed layout for every variant; each variant owns one saturated colour, so the range reads as a block on the shelf.",
  "Each colour sampled from the variant itself (the fruit, the spice, the flower the honey comes from).",
  "Brand block and name in fixed positions; the colour field and the variant word change.",
  ["variants"], ["food", "sweets", "honey", "snacks", "cosmetics", "drinks", "any"], ["bold", "playful", "quiet"],
  "Variants must also be told apart by name and icon (colour-blind shoppers, kiosk lighting); text on each colour checked for contrast.")
d("packaging", "giant-name", "The name is the pack", "type-led",
  "The product or brand name set huge, running across the front and around the corners; little else on the main face.",
  "The name's sound or meaning drives the type choice.",
  "Name across the front and onto the side; the variant and net quantity in one quiet band.",
  ["strong-name"], ["snacks", "drinks", "sweets", "cosmetics", "any"], ["bold", "playful"],
  "The name must still read from the front alone; crops at folds can't cut the key letters.",
  "A Kurdish-led pack wraps from the front onto the left side; never letter-space to make it longer.")
d("packaging", "show-the-product", "Show the product", "image-led",
  "A die-cut window or clear area shows the real product; the graphics frame it and stay out of its way.",
  "The product's own colour and texture do the selling (golden honey, layered sweets).",
  "Window on the front, brand and name around it, information on the back.",
  [], ["sweets", "bakery", "honey", "food", "snacks", "toys"], ["quiet", "warm"],
  "Only if the product looks good and survives light and handling; a window adds cost and a film to recycle.")
d("packaging", "illustrated-wrap", "Illustrated wrap", "image-led",
  "One continuous illustration wraps every panel (the place, the origin, the making); the front crops its best part.",
  "The scene is drawn from the inventory: the valley, the orchard, the street of the shop.",
  "Wrap scene with a calm area for the brand block and name on the front.",
  ["illustrator"], ["food", "honey", "tea", "coffee", "sweets", "gift", "any"], ["warm", "playful"],
  "Needs a consistent illustration style and budget; faces and focal points kept off the folds.")
d("packaging", "kraft-and-label", "Kraft and a label", "material-led",
  "Plain kraft, white or one-colour packs with a printed label, sleeve or stamp: cheap, flexible for small runs, honest.",
  "The label or stamp carries the brand; the material carries the craft.",
  "Label on the front centre or a band around the pack; a rubber stamp for batch details.",
  [], ["bakery", "honey", "coffee", "craft", "cosmetics", "small-run", "food"], ["warm", "quiet"],
  "Can look like every craft brand; the label must carry real identity. Inks print darker on kraft.")
d("packaging", "pattern-system", "Pattern system", "pattern-led",
  "A brand pattern (from the logo or a local motif) covers the pack; the variant changes the pattern's colour or density.",
  "The pattern's source is in the inventory (a carpet, a tile, the comb of the hive).",
  "Pattern field with one calm panel for the brand and name.",
  [], ["sweets", "tea", "cosmetics", "gift", "honey", "any"], ["luxury", "warm", "playful"],
  "Busy behind text: the calm panel is not optional.")
d("packaging", "facts-as-design", "The facts are the design", "info-led",
  "The real facts set large like a spec sheet or a lab label: origin, altitude, harvest month, grams, ingredients count.",
  "Every number is true and only this product has it.",
  "A strong typographic grid of facts; the brand small and precise.",
  ["real-data"], ["honey", "coffee", "spices", "tea", "cosmetics", "supplements"], ["technical", "quiet", "formal"],
  "Facts must be true and approved by the client; can feel cold without one warm element.")
d("packaging", "appetite-photo", "Appetite photo", "image-led",
  "A real close-up photo of the product, full bleed on the front, with the name on a clean band.",
  "The client's own product, photographed in its best light.",
  "Photo field, name band, variant mark.",
  ["product-photo"], ["food", "snacks", "drinks", "sweets", "bakery"], ["warm", "bold"],
  "Needs a great real photo; stock or generated food photos misrepresent the product. CMYK dulls photos: proof early.")
d("packaging", "one-ink-and-finish", "One ink and a finish", "material-led",
  "One ink on a coloured board, with foil, emboss or spot varnish on the mark: premium by restraint.",
  "The board colour and the finish come from the product's world (dark comb brown, gold of the honey).",
  "Mark and name centred or on a strict axis; information in the same single ink.",
  [], ["gift", "cosmetics", "chocolate", "honey", "tea", "jewellery"], ["luxury", "quiet", "formal"],
  "Finishes cost and need bold artwork; may disappear in a crowded kiosk.")
d("packaging", "certificate-or-ticket", "Certificate or ticket", "object-led",
  "The pack borrows the structure of a printed object from the client's world: a certificate, a ticket, a stamp sheet, an old receipt.",
  "The object is real for this client (their grandfather's shop receipt, the market ticket).",
  "Framed panels, numbered details, a seal for the batch.",
  [], ["gift", "sweets", "tea", "honey", "heritage", "any"], ["formal", "warm"],
  "Pastiche risk; borrow the structure and type, not fake aged textures. No invented medals or awards.")
d("packaging", "character-on-pack", "The character sells it", "character",
  "The brand's character interacts with the pack: peeks over the top flap, holds the product, appears on the inside.",
  "The character from the identity or a new one from the client's story.",
  "Character on the front and a surprise inside the lid or flap.",
  ["illustrator"], ["kids", "sweets", "snacks", "toys", "cereal"], ["playful"],
  "Childish for adult products; needs consistent character drawing (a model sheet).",
  "Mirror the character for Kurdish-led faces so it looks into the content.")

# ---------------------------------------------------------------- illustration (style systems)
d("illustration", "flat-geometric", "Flat geometric", "flat",
  "Shapes built from circles and rectangles, flat fills, four to six brand colours, no outlines.",
  "The client's objects reduced to geometry (the counter, the product, the street).",
  "Spot, card and hero levels of detail from one shape language.",
  [], ["app", "explainer", "signage", "education", "any"], ["quiet", "playful", "technical"],
  "Avoid the corporate flat cliché: tiny heads, noodle limbs, purple people.")
d("illustration", "monoline", "Monoline", "line",
  "One stroke weight, rounded joins, few fills; elegant and very cheap to draw and recolour in SVG.",
  "The client's world drawn as single lines (the shop front, the tools of the trade).",
  "Line drawings with one accent fill; stroke set per output size.",
  [], ["menu", "map", "icons", "cafe", "bakery", "studio", "any"], ["quiet", "luxury", "formal"],
  "Thin lines vanish at small sizes and on kraft; set the stroke for the smallest use.")
d("illustration", "grain-riso", "Grain and riso", "texture",
  "Flat shapes with grain or halftone, two or three inks with slight misregistration, like risograph prints.",
  "Inks picked from the product and the place.",
  "Overlapping ink shapes, texture on large fields only.",
  [], ["poster", "food", "cafe", "bakery", "culture", "events", "packaging", "any"], ["playful", "warm", "bold"],
  "Texture adds file size and can feel like a trend; keep it subtle in interfaces.")
d("illustration", "cut-paper", "Cut paper and collage", "collage",
  "Shapes with cut or torn edges, real paper scans and photo cut-outs combined.",
  "The client's own photos and printed materials as collage material.",
  "Layered pieces on a calm ground.",
  ["photos"], ["events", "youth", "editorial", "culture"], ["playful", "bold"],
  "Needs real scans; fake paper textures are a tell.")
d("illustration", "ink-and-brush", "Ink and brush", "ink",
  "Hand-drawn ink lines and brush marks: warm and human.",
  "Drawn by a person from the client's real places and objects.",
  "Scanned drawings, cleaned and recoloured to the palette.",
  ["illustrator"], ["food", "craft", "personal-brand", "restaurant", "bakery", "cafe", "honey"], ["warm", "playful"],
  "Generated 'hand-drawn' work looks fake; best from real drawing.")
d("illustration", "linocut-stamp", "Linocut and stamp", "ink",
  "Bold carved shapes, one or two colours, rough edges; strong on kraft and in one-colour print.",
  "Subjects from the client's craft (bread, bees, tools, plants).",
  "Chunky shapes, limited detail, solid ink.",
  [], ["bakery", "honey", "craft", "packaging", "food"], ["warm", "bold"],
  "Heavy at small sizes; plan a simpler version for icons.")
d("illustration", "technical-plate", "Technical plate", "technical",
  "Precise line drawings with labels, like a botanical or engineering plate.",
  "The product's real parts, ingredients or process, drawn accurately.",
  "A central drawing with numbered labels and a key.",
  [], ["honey", "tea", "coffee", "cosmetics", "machines", "education"], ["technical", "quiet", "formal"],
  "Must be accurate; labels needed in every language.",
  "Label keys mirror in right-to-left layouts; numbers follow the chosen digits.")
d("illustration", "motif-and-pattern", "Motif and pattern", "pattern",
  "Illustration built from local ornament (kilim, tile, embroidery), repeated and recombined into borders, fields and spots.",
  "Motifs from real references the client owns or names.",
  "A motif library: unit, border, field, spot.",
  [], ["identity", "packaging", "sweets", "hotel", "restaurant", "any"], ["warm", "luxury", "formal"],
  "Cultural accuracy; low contrast behind text; never sacred calligraphy as decoration.")
d("illustration", "character-world", "Character world", "character",
  "A small cast of simple characters living in the brand's world.",
  "Characters from the client's real customers and staff, simplified.",
  "Model sheets, expressions, and a few recurring scenes.",
  ["illustrator"], ["kids", "app", "campaign", "snacks", "education"], ["playful", "warm"],
  "Many consistent poses to draw; local and inclusive casting matters.")
d("illustration", "isometric-explainer", "Isometric explainer", "technical",
  "30-degree isometric objects and rooms to explain a space or a process.",
  "The client's real space or workflow, step by step.",
  "One isometric scene per step, same angle and scale.",
  [], ["explainer", "factory", "logistics", "app", "construction"], ["technical", "quiet"],
  "An overused tech look; only when a space or process truly needs explaining.")

# ---------------------------------------------------------------- graphic (posters, social, ads)
d("graphic", "type-is-image", "Type is the image", "type-led",
  "One huge headline is the whole visual; details sit in a small strict block.",
  "The headline is the client's one message in their own words.",
  "Headline filling 60 to 80% of the area, details block on the grid.",
  [], ["events", "sale", "launch", "announcement", "any"], ["bold", "quiet"],
  "Needs a strong face in both scripts; a weak headline has nothing to hide behind.",
  "Kurdish headline in a heavy Kurdish face, never letter-spaced; mirror the details block.")
d("graphic", "one-bold-crop", "One bold crop", "photo-led",
  "A single real photo cropped hard (a hand, a detail, a face), the headline in its calm area.",
  "The client's best real photo, cropped to its most telling detail.",
  "Full-bleed photo, headline in the quiet zone, action at the end of the reading path.",
  ["photos"], ["restaurant", "cafe", "events", "fashion", "any"], ["bold", "warm", "luxury"],
  "Needs a strong real photo; text on photos needs a calm area or scrim.")
d("graphic", "colour-field", "Colour field", "colour-led",
  "A flat brand colour, one object or cut-out, big type: loud, cheap and recognisable in a feed.",
  "The colour and object come from the inventory.",
  "Colour ground, object off-centre, headline and action on the grid.",
  [], ["sale", "food", "kiosk", "youth", "events", "any"], ["bold", "playful"],
  "Every text colour checked on the field; neighbouring posts need different fields.")
d("graphic", "information-grid", "Information grid", "grid",
  "A strict modular grid where the information is the design: programmes, schedules, menus, prices.",
  "The real schedule or list, set clearly.",
  "Columns and rows with a clear hierarchy; one accent for what matters most.",
  ["real-data"], ["events", "education", "menu", "schedule", "clinic"], ["technical", "formal", "quiet"],
  "Can feel cold; needs one warm or bold element.",
  "Columns and sequences run right to left in Kurdish and Arabic versions.")
d("graphic", "collage-energy", "Collage", "collage",
  "Cut-out photos, shapes and type layered with energy; for youth, events and launches.",
  "The client's own photos and products as cut-outs.",
  "Layers on a hidden grid; the headline on top.",
  ["photos"], ["events", "youth", "launch", "music"], ["playful", "bold"],
  "Turns messy without a grid underneath; cut-outs need clean edges.")
d("graphic", "illustrated-scene", "Illustrated scene", "illustration",
  "An illustration in the brand's style carries the message.",
  "A scene from the client's world drawn in the style sheet.",
  "Scene with a calm area for the headline.",
  ["illustrator"], ["kids", "campaign", "education", "food", "any"], ["playful", "warm"],
  "Needs an illustration style and time; must match the style sheet.")
d("graphic", "the-number", "The number", "data",
  "One real number set huge (the price, the date, the percentage, the years open) as the hero.",
  "A number only this client can say, and true.",
  "Number filling the space, one line explaining it, the action.",
  ["real-data"], ["sale", "anniversary", "events", "report", "any"], ["bold", "technical"],
  "The number must be true and meaningful; no fake urgency.",
  "Use the chosen digits; isolate the number as a left-to-right run in Kurdish text.")
d("graphic", "mirrored-bilingual-poster", "Mirrored bilingual", "bilingual",
  "Two halves, Kurdish and English, mirrored around a centre line, each a complete small poster.",
  "Both languages as equals.",
  "Two halves, one shared image or rule in the middle.",
  ["both-languages"], ["events", "official", "education", "any"], ["formal", "quiet"],
  "Each half gets half the space: keep the copy very short.",
  "Kurdish half on the right; never two scripts in one line.")
d("graphic", "series-frame", "Series frame", "system",
  "A fixed frame (border, band, logo corner) with changing content, for weekly posts, carousels and stories.",
  "The frame's device comes from the identity; the content from the client's week.",
  "Frame + content slot + caption band, built as a template the client can reuse.",
  [], ["social", "cafe", "restaurant", "shop", "education", "any"], ["quiet", "warm", "playful"],
  "Repetitive if the content doesn't vary; plan the 3:4 grid of nine posts together.")
d("graphic", "poster-as-object", "Poster as object", "object-led",
  "The piece borrows the structure of an object from the client's world: a receipt, a ticket, a price tag, a prescription.",
  "The object is real for this client.",
  "The object's layout at poster or post size, with the real details in it.",
  [], ["events", "sale", "restaurant", "pharmacy", "shop", "any"], ["playful", "warm"],
  "Borrow the structure and type, not fake paper textures.")

# Graphic directions built on a visual source from Kurdistan and its trades (see the print ones).
d("graphic", "sign-painter-poster", "Sign painter's poster", "signboard",
  "A poster lettered like a bazaar shop sign: brush-painted name, a thin outline and a drop shadow, two or three flat paint colours, a painted frame line.",
  "The sign above the client's shop or on their street, traced for its letter shapes.",
  "The painted name fills the width in the top half; the details in a plain hand below; the frame line inside the trim.",
  [], ["events", "sale", "restaurant", "cafe", "shop", "street-food", "any"], ["bold", "playful", "warm"],
  "Pastiche if it is a 'hand-painted' font on a rough texture: redraw the letters. No folkloric clip art, no generic 'oriental' ornament.",
  "A Kurdish name leads in its own brush-style face on the right; never a Latin brush style stretched over Kurdish.",
  "hand-painted lettering of bazaar shop signs")
d("graphic", "carpet-band-poster", "Carpet border as the layout", "band",
  "The poster is a carpet: a plain field for the message and a border of bands that carry the date, the place and the action.",
  "A carpet or kilim the client owns or names; the band proportions are taken from it.",
  "Field about 70% of the area; border bands as the information rows; guard stripes as rules.",
  [], ["events", "culture", "hotel", "restaurant", "launch", "any"], ["warm", "formal", "luxury", "quiet"],
  "Costume if the border is a generic 'oriental' pattern. One real source, few bands, no text on the busy bands.",
  "The border is symmetric; mirror only the text inside the field.",
  "the border of a carpet or kilim")
d("graphic", "tea-glass-poster", "Tea glass and saucer pattern", "tea-pattern",
  "The istikan (the small waisted tea glass) and saucer as flat shapes, repeated as a pattern field or set once, large, as the image.",
  "The client's own glass, saucer and tray, traced; the steam or the amber of the tea as the one accent.",
  "A pattern field with a calm panel for the headline, or one giant glass off-centre.",
  [], ["cafe", "restaurant", "bakery", "sweets", "events", "social", "any"], ["warm", "playful", "quiet"],
  "A generic cup icon is clip art. Draw the waist and the saucer's real proportions; two colours at most.",
  "The pattern is symmetric; the text block follows the script's direction.",
  "the istikan tea glass and its saucer")
d("graphic", "cinema-bill", "Old cinema and wrestling bill", "marquee",
  "A bill in the look of old cinema and wrestling posters: a huge slanted title, a starburst for the price or date, two or three spot colours, the details in a cast-list of small capitals.",
  "A real bill or ticket the client or their family kept, used for the layout and the lettering, not the stars.",
  "Title cut on a diagonal across the sheet, burst in a corner, a boxed cast list of details at the foot.",
  [], ["events", "music", "sale", "launch", "youth", "any"], ["bold", "playful"],
  "Pastiche if it is a 'vintage' filter over a modern layout. Use two or three flat inks and a printer's slight misregistration, never a worn-paper texture.",
  "The slant runs the way the script reads: up to the left for Kurdish and Arabic; check the cast list reads right to left.",
  "old cinema and wrestling posters")
d("graphic", "dress-cloth-field", "Dress cloth field", "textile",
  "The woven or printed cloth of a dress as the ground or as one broad band, with plain type on a calm area.",
  "A swatch of a real dress cloth, photographed flat and redrawn in two or three colours.",
  "Cloth as the whole ground or the edge band; headline and action on a plain panel.",
  [], ["events", "fashion", "boutique", "hotel", "culture", "social", "any"], ["warm", "luxury", "playful"],
  "Costume if it is a stock 'tribal' pattern. One real swatch; keep contrast low behind the text.",
  "A stripe or border reads the same both ways; put the heavier edge on the reading-start side.",
  "the woven or printed cloth of a dress")
d("graphic", "ledger-receipt-poster", "Shop ledger and receipt", "ledger",
  "The poster is a shop's paper made large: ruled columns, a stamp, numbered lines, an amount boxed, a duplicate-pad corner.",
  "The client's real receipt pad, ledger page or rubber stamp, for the layout and type.",
  "Ruled grid with the offer as lines and the total boxed; one angled stamp as the only decoration.",
  [], ["sale", "shop", "restaurant", "pharmacy", "events", "any"], ["warm", "technical", "playful"],
  "Pastiche if it uses fake stains or aged paper. Borrow the structure and type; put the real details inside.",
  "Columns run right to left in Kurdish and Arabic; the amount sits at the left end of its row.",
  "the stamp and ledger look of a shop receipt")

KINDS = ["print", "identity", "packaging", "illustration", "graphic"]
TONES = ["quiet", "bold", "warm", "technical", "playful", "formal", "luxury"]
HAVE = ["photos", "many-photos", "product-photo", "strong-name", "items", "brand-art", "both-languages",
        "real-data", "archive", "variants", "illustrator"]
LOCAL_KINDS = ("print", "graphic")   # kinds whose deal always keeps a card with a local source
HIST = os.path.join(os.path.expanduser("~"), ".mshmsh-visual-design", "history.json")
OLD_HIST = os.path.join(os.path.expanduser("~"), ".designa-xoshaka", "history.json")  # before the rename


def satisfied(needs, have):
    for n in needs:
        if n == "photos" and not ({"photos", "many-photos"} & have):
            return False
        if n != "photos" and n not in have:
            return False
    return True


def card(letter, x, show_rtl=True):
    lines = [f"{letter}. {x['name']}  [{x['id']} | {x['family']}]",
             f"   What:    {x['what']}",
             f"   Subject: {x['subject']}",
             f"   Layout:  {x['layout']}",
             f"   Needs:   {', '.join(x['needs']) or 'nothing special'}   Fits: {', '.join(x['fits'])}   Tones: {', '.join(x['tones'])}",
             f"   Watch:   {x['watch']}"]
    if show_rtl and x.get("rtl"):
        lines.append(f"   RTL:     {x['rtl']}")
    if x.get("local"):
        lines.append(f"   Local source: {x['local']}")
    return "\n".join(lines)


def load_hist():
    try:
        with open(HIST if os.path.exists(HIST) or not os.path.exists(OLD_HIST) else OLD_HIST, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_hist(h):
    try:
        os.makedirs(os.path.dirname(HIST), exist_ok=True)
        with open(HIST, "w", encoding="utf-8") as f:
            json.dump(h, f, indent=1)
    except OSError:
        pass


def deal(kind, n=5, sector=None, have=None, tone=None, exclude=(), recent=(), seed=None):
    """Up to n directions of one kind, each from a different family. Returns (cards, notes).

    have (a set; None = don't filter) and exclude drop cards. The sector, the tone and the recent
    ids only order them: cards that fit the sector (or any trade) come first, then those with the
    tone, then those not dealt recently. A random shuffle orders the rest.
    """
    rng = random.Random(seed)
    excluded, recent = set(exclude), set(recent)
    pool = [x for x in D if x["kind"] == kind and x["id"] not in excluded]
    notes = []
    if have is not None:
        kept = [x for x in pool if satisfied(x["needs"], have)]
        notes.append(f"{len(pool) - len(kept)} dropped for missing assets")
        pool = kept
    s = sector.lower() if sector else None

    def off_sector(x):
        return s is not None and s not in x["fits"] and "any" not in x["fits"]

    def off_tone(x):
        return tone is not None and tone not in x["tones"]

    rng.shuffle(pool)
    pool.sort(key=lambda x: (off_sector(x), off_tone(x), x["id"] in recent))
    dealt, families = [], set()
    for x in pool:
        if len(dealt) == n:
            break
        if x["family"] not in families:
            dealt.append(x)
            families.add(x["family"])

    # A print or graphic deal always keeps one card built on a local visual source, or every poster
    # option looks like a layout template. Swap out the lowest-ranked card; local families are unique.
    if kind in LOCAL_KINDS and n >= 3 and dealt and not any(x["local"] for x in dealt):
        pick = next((x for x in pool if x["local"]), None)
        if pick is not None:
            dealt = [x for x in dealt[:n - 1] if x["family"] != pick["family"]] + [pick]
            notes.append("kept one card with a local visual source")

    if s is not None:
        note = f"sector '{s}': {sum(s in x['fits'] for x in pool)} direct matches"
        off = sum(map(off_sector, dealt))
        notes.append(note + (f", {off} from other trades to fill the families" if off else ""))
    if tone is not None and any(map(off_tone, dealt)):
        notes.append(f"tone '{tone}': {sum(not off_tone(x) for x in dealt)} of {len(dealt)} have it")
    skipped = sum(1 for x in pool if x["id"] in recent and x not in dealt)
    if skipped:
        notes.append(f"skipped {skipped} dealt recently")
    if dealt and len(dealt) < n:
        notes.append(f"only {len(dealt)} families fit: show {len(dealt)}, or loosen --have or --exclude")
    return dealt, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kind", choices=KINDS)
    ap.add_argument("--sector", help="e.g. cafe, restaurant, pos, construction, pharmacy, menu, letterhead, honey, sweets, kiosk, events")
    ap.add_argument("--have", help="comma list of: " + ", ".join(HAVE))
    ap.add_argument("--tone", choices=TONES)
    ap.add_argument("--options", type=int, default=5, help="how many to deal (default 5; fewer only when they asked)")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--exclude", help="comma list of ids to leave out (already shown or declined)")
    ap.add_argument("--no-history", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--show")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    if a.show:
        x = next((x for x in D if x["id"] == a.show), None)
        if not x:
            print(f"No direction '{a.show}'. Use --list.", file=sys.stderr)
            sys.exit(2)
        print(card("*", x))
        return
    if a.list:                          # --list alone shows every kind
        for x in D:
            if not a.kind or x["kind"] == a.kind:
                print(f"{x['kind']:12} {x['id']:26} {x['family']:14} {x['what'][:80]}")
        return

    a.kind = a.kind or "graphic"
    seed = a.seed if a.seed is not None else int(time.time() * 1000) % 100000
    have = None
    if a.have is not None:
        have = set(h.strip() for h in a.have.split(",") if h.strip())
        unknown = have - set(HAVE)
        if unknown:
            print(f"Unknown --have: {', '.join(sorted(unknown))}. Choose from: {', '.join(HAVE)}", file=sys.stderr)
            sys.exit(2)
    excluded = [s.strip() for s in (a.exclude or "").split(",") if s.strip()]
    hist = {} if a.no_history else load_hist()
    dealt, notes = deal(a.kind, a.options, a.sector, have, a.tone, excluded, hist.get(a.kind, [])[-5:], seed)
    if not dealt:
        print("No direction fits. Loosen --have or --exclude.", file=sys.stderr)
        sys.exit(1)

    if not a.no_history:
        hist[a.kind] = (hist.get(a.kind, []) + [x["id"] for x in dealt])[-15:]
        save_hist(hist)

    head = f"Deal {seed} ({a.kind}"
    head += f", sector={a.sector}" if a.sector else ""
    head += f", have={a.have}" if a.have is not None else ""
    head += f", tone={a.tone}" if a.tone else ""
    head += f"): {len(dealt)} options"
    print(head + (f"   [{'; '.join(notes)}]" if notes else ""))
    print()
    for i, x in enumerate(dealt):
        print(card(chr(65 + i), x))
        print()
    print("Next: ground each card in the client's own material (directions.md section 2) and show them all; cut one\n"
          "only when it can't be built with what exists (redeal with --exclude <ids>). Build them as real mockups on a\n"
          "comparison page, answer only, looksLike and fails for each, and let recommend.py mark the recommendation.")


if __name__ == "__main__":
    main()
