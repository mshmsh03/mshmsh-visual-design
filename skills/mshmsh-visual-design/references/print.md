# Print: menus, business cards, letterheads, bags, flyers

Print forgives nothing after the run. This file covers building print pieces with code (HTML/CSS to PDF with WeasyPrint or Chrome, or python-docx for editable letters), checking them, and handing over files a print shop can use. Boxes, labels, pouches, cups and printed bags add their own rules in `packaging.md`; posters, flyers and banners add theirs in `graphic.md`; logos and stationery systems start in `identity.md`.

## Contents
1. Before designing
2. Sizes, bleed and safe zones
3. Type and colour on paper
4. Building the files
5. Checking the files
6. Options and client rounds
7. Handing over

---

## 1. Before designing

- **Start from the client's own artefacts.** Their blank template is the format reference, their website is the live brand system, and their printed menu is the north star. Three letterhead versions drawn from a brochure cover were rejected.
- **Match their fields exactly.** Don't add fields they declined, even if formal custom suggests them. Keep their spellings, titles and the order of names. Honorific titles always go with a person's name.
- **Ask the shop early** (as a question for the person): the cut size (local shops may cut 90x50 instead of 85x55), whether they want bleed and crop marks, the colour mode, and the paper.
- **Logo files:** use the real files, never a redrawn or retyped wordmark. Trim transparent padding to the visible edges, or the logo prints tiny. Know the "full lockup" from the "mark only".

## 2. Sizes, bleed and safe zones

| Piece | Trim | With 3 mm bleed |
|---|---|---|
| Business card (EU) | 85 x 55 mm | 91 x 61 mm |
| Business card (shop variant) | 90 x 50 mm | 96 x 56 mm |
| A4 menu / letter | 210 x 297 mm | 216 x 303 mm |
| A5 flyer | 148 x 210 mm | 154 x 216 mm |

- **3 mm bleed** on anything that touches the edge, and the TrimBox and BleedBox in the PDF so the shop sees where to cut. Chrome writes neither: `cmyk.py pdf in.pdf out.pdf --bleed 3` adds both to every page (the trim is the page less the bleed on each side). US shops use 0.125 in (3.175 mm).
- **Safe zone:** keep text and logos at least 4 to 5 mm inside the trim (cards), and 8 to 10 mm on A4.
- WeasyPrint page setup: `@page { size: 85mm 55mm; margin: 0; bleed: 3mm; marks: crop; }`. `size` is the trim, and `bleed` grows the sheet around it. Draw the artwork to the bleed edge, keep content inside the safe zone, and confirm the boxes with `pdfinfo -box`.

## 3. Type and colour on paper

- **Minimum sizes:** nothing below 7.5 pt on a business card (a first scale was too small and was raised twice), 9 to 10 pt body on menus, and prices at least body size and bold enough to scan.
- Kurdish and Arabic sizing and line height follow `rtl-kurdish-arabic.md` (about 1.15x in print for bold display pairs).
- **Contrast is worse on paper.** Light grey text and thin weights disappear, so go a step darker and heavier than on screen. "Not very clear" meant darker and larger.
- **Colour:** screens are RGB and presses are CMYK. Brand colours can shift, especially bright oranges, greens and blues. Check the palette early: `python <skill>/scripts/cmyk.py colours "#D9A02E" "#1F2A5A"` gives the CMYK, what it prints as, and the shift in plain words. Show the printed value beside the screen value in colour options. For a big colour field (a poster ground, a pack), use the printable colour on screen too (the tool names it when the shift is big) and tell the client. The numbers are an estimate for a typical coated-paper press: still ask for one printed proof before the run. For spot-colour work (bags, stickers), the ink is the colour and the file only marks where it goes. Pantone values in a hand-off are "the nearest match: confirm on the printer's swatch book" (`identity.md` section 6).
- **Paper changes colour.** The model is for coated paper (ISO 12647-2 printing condition 1). Many cards, menus, flyers and bags are on uncoated stock, which prints duller and darker. Say so with `cmyk.py colours "#D9A02E" --paper uncoated`: it counts the PSO Uncoated v3 (FOGRA52, printing condition 5) numbers, a **dot gain of 22%**, **total ink 300%** and **black at most 96%** (ICC Profile Registry, https://registry.color.org/profile-registry/PSOuncoated_v3_FOGRA52). It uses that paper's own duller solid colours (printing condition 5). **How far off the model is, measured:** against the ECI PSO Coated v3 (FOGRA51) profile on 85 CMYK patches, its printed colours are a median 1.7 (95th percentile 4.6) away in CIEDE2000, no primary more than 0.5 and the rich black 2.0; against PSO Uncoated v3 (FOGRA52), a median 2.5 (95th percentile 5.1), primaries up to 3.0 and the rich black 4.0. A difference of 1 is barely seen side by side. Mixes heavy in black and magenta are the worst, up to about 6. That is the distance from the standard press, not from your printer's press: the proof still decides (`tests/checks/press_fogra.py` repeats the measurement). No colour may be built over 300% total ink (solid C100 M100 Y100 K100 is 400%): `cmyk.py colours "cmyk:C,M,Y,K"` checks a recipe and warns. The rich black C60 M40 Y40 K100 is 240%. The profile names: FOGRA39 is ISO Coated v2 (the older coated one, still in most tutorials); FOGRA51 is PSO Coated v3 (coated); FOGRA52 is PSO Uncoated v3 (ECI, https://www.eci.org/doku.php?id=en:downloads:icc_profiles_from_eci). Which one a shop in Erbil or Slemani uses is not published anywhere I could find: ask. On uncoated stock a print-shop blog (Paperlust, **secondary**) adds 0.5 to 1 pt to every minimum type size.
- **Foil, spot UV and emboss.** Minimums come from print-shop help pages and are **secondary**: no standard exists, so ask the shop for its own. A hot-foil line should be at least about **0.8 mm** thick (PrintSwell: 0.8 mm positive and 0.178 mm reversed out; Printo: 1 mm; Onlineprinters: 3 pt, which is 1.06 mm), and foil type at least **8 to 10 pt** (Printo). Kurdish and Arabic letters with fine joins and dots close up in foil: keep them well above that (about 10 pt or more is my own reading, not sourced). Each finish is its own **spot-colour layer** (a custom name such as Foil_Gold or Spot_UV), 100% solid vector, set to overprint, with no gradients or transparency, kept about **1.5 to 3 mm** from the trim and the folds (Route1 and Sprint24, secondary). Foil must not sit on top of CMYK text or images that have to show: it covers them.
- **Black:** text, thin lines and barcodes in black ink alone (K only), so they stay sharp. A big dark area (a poster ground, a dark panel) in black ink alone prints as a flat dark grey: use the printer's rich black there (a common build is C60 M40 Y40 K100; ask for theirs). `cmyk.py pdf` makes every black K only, so tell the printer which areas need their rich black, or pin the ground's colour with `--map` when no text uses that colour.
- **Images: pixels by size and viewing distance.** Pixels divided by the printed size in inches is the picture's ppi. The target depends on how far away the print is seen from: about **300 ppi** for things held in the hand (cards, menus, flyers), about **150 ppi** at a metre, **100 to 150 ppi** for posters seen from 1.5 to 3 m, **50 to 100 ppi** for banners seen from 6 m or more. A phone photo of 4000 x 3000 px on an A1 poster seen from 2 m is about 121 ppi: enough, so do not refuse it. `python <skill>/scripts/handoff.py ppi --px 4000x3000 --mm 841x594 --distance 2` does the sum and says enough, a little soft or too low, with the pixels it would need. Sources: the 300, 100 to 150 and 50 to 100 figures are from HP's large-format guide (https://www.hp.com/gb-en/tech-takes/printing/how-to/large-format-printing-best-practices.html, **secondary**: a shop guide, not a standard); the 150 at a metre and 75 for 3 to 6 m are middle values that no source gives. Vector for logos and line art.
- **QR codes:** keep the quiet zone (at least four modules of white around the code) and test-scan the printed proof. Before the proof, run `scripts/scan_check.py` on the exported file: what each code says, its size, contrast and quiet zone, and whether a phone reads it from 10 times its width.
- **Never print a year into a date field.** It goes stale.
- **Artwork behind text** needs a faded edge so it doesn't slice through a rule or line of text.

## 4. Building the files

- **HTML + CSS to PDF** handles Kurdish/Arabic shaping and bidi properly. Keep the data at the top of the file so text fixes are one-line edits.
  - **Chrome (easiest on Windows):** `node <skill>/scripts/shoot.mjs card.html <out> --pdf --name=card`. Set `@page { size: 91mm 61mm; margin: 0 }` (trim + bleed), draw backgrounds to the page edge, keep text inside the safe zone, and give each side its own page with `break-after: page`. Chrome writes no TrimBox or crop marks: `cmyk.py pdf in.pdf out.pdf --bleed 3` adds the boxes, or tell the shop the trim size (85 x 55), or draw crop marks yourself in the bleed area.
  - **WeasyPrint** (where it installs): `@page { size: 85mm 55mm; bleed: 3mm; marks: crop }` writes TrimBox and crop marks for you.
- **RGB or CMYK file:** ask the printer. Digital print shops often take RGB; a CMYK file removes the surprise. For CMYK: `shoot.mjs --pdf`, then `python <skill>/scripts/cmyk.py pdf in.pdf out.pdf --map "#E5471B=0,80,95,0"` (one `--map` per brand colour pins it to the numbers in the brand guide; the rest comes from the model), then `cmyk.py check out.pdf --cmyk`. It changes colours of shapes, lines and text only. Images stay RGB: convert them in a free image editor (GIMP or Krita) or ask the printer. If it says it can't change the PDF safely, export again from Chrome or ask the printer to convert. In the hand-off, say the colours were converted by a model, not by the printer's profile, and that a proof decides.
- **What a Chrome PDF is, and is not.** It is an RGB PDF with no output intent and no TrimBox, so it is **not PDF/X** and not strictly "print-ready". Skia, Chrome's PDF writer, sets no output intent, and `--print-to-pdf` has no PDF/X or CMYK option (Skia developer thread, https://groups.google.com/g/skia-discuss/c/ze7IAEH5YkA, 2025). `cmyk.py pdf` converts the colours and adds the boxes, but cannot add an output intent either. Say so plainly in the hand-off: `python <skill>/scripts/handoff.py pdf file.pdf` reads the finished file and prints one line (for example "RGB PDF from Chrome, not PDF/X (no output intent): the shop converts the colours"), the page size, whether TrimBox, BleedBox and an output intent are there, the colour mode and the fonts. Then ask the shop four things: **which PDF** (PDF/X-1a, PDF/X-4, or any PDF that opens and prints: a shop that says only "PDF" usually means the last), **which profile** (FOGRA39, FOGRA51 or FOGRA52, or none), **the total ink limit**, and **whether they take RGB**. PDF/X-1a needs CMYK or spot colour only, flattened transparency and embedded fonts; PDF/X-4 allows live transparency and ICC-managed colour (Helix and the PDF Association, https://www.pdfa.org/whats-the-difference-between-pdf-x-1a-and-pdf-x-4, **secondary**: read as search summaries). A free route to a real PDF/X file (Scribus or Ghostscript) is **not tested** here: do not promise it.
- **Embed the real fonts** (`@font-face` with local files). In a sandbox, embed as base64 woff2, because a blocked font host falls back silently.
- **Static font files for print.** Chrome writes a variable font file (a name like `Vazirmatn[wght].ttf`) into the PDF as Type 3 fonts, and some print shops' file checks flag them. Use one static file per weight: the Google Fonts download has them in its `static` folder, or cut one from the variable file with `python -m fontTools.varLib.instancer "Vazirmatn[wght].ttf" wght=700 -o Vazirmatn-Bold.ttf` (glyph-check the result). `cmyk.py check` says when a PDF has Type 3 fonts.
- **Browser print traps:** JavaScript-revealed content never appears in a programmatic PDF, background colours are off by default, and a dark-mode machine has printed a black page. So force the light palette in print CSS, use `break-inside: avoid` per card, and pre-split long lists with a continuation label.
- **Imposition (office printing):** an 8-up A4 sheet with crop marks. For duplex, flip on the long edge and mirror the back columns. Check each back page by eye (on the right-to-left side, the panel goes on the right).
- **Editable letters (.docx):** decoration goes in the header/footer as one anchored artwork behind text, never in the text flow. See `rtl-kurdish-arabic.md` section 7 for the right-to-left traps (`w:szCs`, `w:bidi`).
- **Canva** (when the person works there): turn on "Show print bleed", export "PDF Print" with "Crop marks and bleed" and, on a paid plan, the CMYK colour profile. Bleed and crop marks have fixed sizes and there are no spot colours, so check the shop accepts that (`graphic.md` section 8).

## 5. Checking the files

Measure; don't eyeball:
- `cmyk.py check file.pdf [--cmyk]` for the colour mode (RGB and CMYK colour commands, image colour spaces), fonts and page boxes; `--cmyk` fails while any RGB colour is left in shapes or text.
- `handoff.py pdf file.pdf` for what the file is (RGB or CMYK, PDF/X or not), its boxes and fonts, and the questions for the shop. It reads compressed object streams too, so it also works on a Chrome PDF.
- `pdfinfo file.pdf` for page size and boxes, `pdffonts file.pdf` for every font embedded (subset is fine).
- Render each page to PNG at 300 dpi and look at it: Kurdish joins, digits, the logo's edge, and nothing in the bleed that should be inside.
- Pixel-scan margins when symmetry matters ("margins not equal" was a rejection).
- Read values back from the saved file, not from the build script. A patch that failed halfway once left the old logo size in the file while the log said it had changed.

## 6. Options and client rounds

- Show options as a PDF deck: an overview page with all options at the same scale, then one page per option at true size.
- Rounds narrow: five options, two liked, one chosen, then text-fix rounds. Read short client feedback ("the upper part is too simple") against the approved parts, and change only what it names.
- "Too simple" was fixed by adding the brand's real artwork (a line drawing taken from their own profile PDF), not by adding more rules and boxes.
- Anything beyond the brief is marked "beyond the brief: ask the client first".

## 7. Handing over

- Give each person only the files they use, and scale the count to the job: a shop needs a handful of files, not a hundred. For a logo package, `identity.md` section 9 and `scripts/handoff.py` set the size.
  - **The printer or sign maker** gets one folder with the print-shop PDF (bleed, crop marks if asked, fonts embedded or text outlined), one-colour versions for a stamp, a cut or a one-ink run (a stamp at true size), and a plain note: sizes, colours, what to cut or print.
  - **The owner** gets a folder named `FINAL - Ready to Print` with an A4 PDF for proofing or office printing, 300 dpi PNG previews (re-export these whenever the PDF changes), and the overview sheet of options if the client is still choosing.
  - The person posting online gets square and screen sizes in their own folder, never the print files.
- Mark superseded files clearly ("outdated, don't print from these") or move them out. Use versioned file names, and update every note that names a file.
- Say what the PDF is in one plain line, from `handoff.py pdf` ("RGB PDF from Chrome, not PDF/X: the shop converts the colours"), and list the four questions for the shop (section 4).
- Recommend printing one proof sheet before the full run, and say what you could not check (paper, ink shift, the shop's cutter).
