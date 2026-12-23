# Changelog

## 3.5.1 (2026-12-23)

`shoot.mjs` and `tells.mjs` leave nothing in the temp folder any more. On one Windows laptop 1,890 of their folders had piled up, 3.7 GB.
- The browser's helper programs use its folder a while longer than the browser: under a second as a rule, 19 s with eight browsers side by side. Windows can't delete a folder in use. Both scripts tried once and hid the error; now they try until it is gone, for up to a minute, and say so when it still can't go.
- Chrome also puts parts it downloads for itself straight in Temp, and leaves them there when it closes early. It now gets its own folder as its temp folder, so they go with it.
- New check `tests/checks/leftovers.py`: both scripts run with an empty temp folder while another program uses the browser's folder for 12 s. It fails on the old scripts.

## 3.5.0 (2026-12-20)

Colour steps that hold their hue:
- New `scripts/palette.py` (standard library only; the OKLab maths are Björn Ottosson's published ones, the same CSS and colorjs.io use). `palette.py ramp "#C2410C"` gives 11 steps (50 to 950), even in OKLCH lightness at the colour's hue, with hex, OKLCH and the WCAG contrast of each step on white and on black (the ratios come from `contrast.py`, imported, not copied). A step that does not fit on an sRGB screen gets a lower chroma until it fits, so no channel is clipped and the hue does not drift; the ramp names the steps it lowered (bright colours such as #0000FF fit at one lightness only, so every other step is lowered). `palette.py pair "#C2410C" --on "#FFF8F0"` gives the nearest colour of the same hue that reaches 4.5:1 and 3:1 on that ground, darker and lighter, or says that none exists in that direction or that the colour passes as it is. `--json` on both. A bad colour gets a one-line error and exit 2, not a traceback.
- `craft.md`, `directions.md`, `choices.md`, `identity.md`, `resources.md`, `SKILL.md` and the README say when to run it: `ramp` when building tints, shades or a dark version of a colour, `pair` when a contrast check fails.
- New check `tests/checks/palette.py`: the OKLab conversion against Ottosson's four published XYZ values and the sRGB white, black, red, green and blue to 3 decimals; ramps of a deep orange, a bright orange and #0000FF with no clipped channel, hue within 2 degrees at every step not lowered, lightness falling evenly, and every contrast figure re-measured; `pair` colours re-measured and checked to be the nearest that pass; bad input; the docs.

`cmyk.py`'s press model, measured for the first time against the presses it models. New check `tests/checks/press_fogra.py` compares its predicted colour with ECI's PSO Coated v3 (FOGRA51) and PSO Uncoated v3 (FOGRA52) profiles on 85 CMYK patches (the primaries, overprints, grey and tint ramps, the rich black, 50 mixed), as CIEDE2000. It reads the profile's colorimetric table itself, in plain Python, and skips with a plain message when the profiles are missing: ECI's licence forbids redistributing them, so `tests/fixtures/press/fetch.py` downloads them and `SOURCES.md` there names each address and the licence.

- Coated: already close. Median 1.7, 95th percentile 4.6, every primary within 0.5, the rich black 2.0. No change to the coated model; the check guards it from now on (median at most 3, no primary or rich black above 5).
- Uncoated was far off: median 8.2, the K solid 10.7, the rich black 10.1. The model changed only the dot gain for uncoated paper and kept the coated inks. It now has its own paper colour and duller solids (the ISO 12647-2 aims for printing condition 5 from the ICC registry). Now: median 2.5, 95th percentile 5.1, primaries within 3.0, rich black 4.0. `use_paper` sets the paper colour and solids with the gain, black limit and ink limit.
- The check also tests `de2000` against Sharma, Wu and Dalal's published test pairs, and that the numbers in `print.md` and `cmyk.py`'s header are the measured ones. `print.md` and the header say plainly how far the model is from FOGRA51 and FOGRA52; the old "expect a little more shift than it shows" for uncoated is gone.
- Failing first: uncoated median 8.22 against the limit 3, and C, M, K and the rich black above 5. 21 wrong versions planted in the model, the reader and the check; all 21 caught.
- `docs_night.py` and `glyph_pair.py` now read the 3.4.0 entry by its heading instead of "the newest entry", so a newer entry does not break them.

## 3.4.0 (2026-12-19)

A research round on graphic design (primary sources: GS1, W3C, r12a, CLDR, the platforms' own help pages, print standards) found where the skill's print files, barcodes, Kurdish text and fonts, logos, directions and social sizes were wrong or unchecked. Each change below has checks that failed before it, and wrong versions planted on purpose that the checks caught (145 in all; 19 of them in `scan_check.py`).

Codes read back:
- New `scan_check.py`: reads every QR code and barcode in an exported file with zxing-cpp and prints what each says, so a placeholder or an old link is caught before print. It gives the printed size from the file's resolution, grades the contrast as ISO/IEC 15415 and 15416 grade symbol contrast (barcodes in red light, as shop scanners read them, so red bars fail however dark they look; QR codes in white light), checks the quiet zone (4 modules round a QR code, 11 and 7 beside an EAN-13, and not cut by the edge of the piece) and whether a phone reads it from 10 times its width (shrunk to the 285 pixels a phone sees then, and softened). A QR code under 20 mm gets a warning; an EAN-13 outside 80 to 200% fails. `--expect` names the link each code must carry. `graphic.md`, `print.md` and `packaging.md` run it on the exported file before the printed proof.

Print files, told honestly:
- `cmyk.py pdf --bleed MM` writes TrimBox and BleedBox on every page (the trim is the page less the bleed on each side) and replaces any old ones.
- New `handoff.py pdf file.pdf`: one plain line on what the file is (RGB or CMYK, PDF/X or not), its page size, TrimBox, BleedBox and output intent, and the four questions for the print shop. It reads Chrome's compressed object streams. `print.md` says plainly that a Chrome PDF is RGB, has no output intent and is not PDF/X.
- `cmyk.py colours` and `swatches` take `--paper coated|uncoated` (uncoated: dot gain 22%, total ink 300%, black at most 96%); the report names the paper and says uncoated prints duller. `colours "cmyk:C,M,Y,K"` warns when a recipe's total ink is over 300%. `print.md` adds the foil, spot UV and emboss minimums (marked secondary) and the FOGRA names.
- New `handoff.py ppi`: a picture's pixels against its printed size and viewing distance, with a verdict. `print.md` and `craft.md` replace "300 dpi for everything" with 300 in the hand, about 150 at a metre, 100 to 150 at 1.5 to 3 m and 50 to 100 from 6 m.

Barcodes:
- `ean13.py` draws bars of 22.86 mm at 100% (they were 22.85, which GS1 fails). `--bar-height` and `--label` refuse bars shorter than GS1's minimum (18.29 mm at 80%) and a label too small, and say what is needed. Red, orange and yellow bars are refused (they were only warned about); `--ground none|#hex` puts the bars straight on the pack colour. `packaging.md` section 7 gives the numbers.

Honest hand-off lines:
- `identity.md`: the free trademark search covered WIPO and the web, not the Iraqi or Kurdistan Region registers, which are separate, so a lawyer's search of both is the real check; Pantone values are "the nearest match; confirm on the printer's swatch book".

Kurdish and Arabic text:
- New `scripts/rtl_text.py`: reports, with the line and the snippet, Persian digits (U+06F0 to U+06F9) in a Kurdish or Arabic piece (Sorani uses U+0660 to U+0669), two digit systems in one piece, ASCII `? , ;` touching Arabic-script words, tatweel, and Arabic yeh and kaf in Kurdish words (from r12a's confusables table). `--digits` takes the client's choice.
- `rtl-kurdish-arabic.md`: which digits and punctuation, asked once per client and written down; a justification policy (start-aligned by default; justify only with real kashida, at most one per word; never tatweel or wide gaps).

Text the client never wrote:
- `tells.mjs --brief <file>` lists every line of visible text with a word the client's brief doesn't have. `review.md` section 5: every line of text on a piece is in the brief or on a "Text to check" list the client sees.

Fonts that really join:
- `glyph_check.py --joins` shapes every Arabic-script letter that joins, alone and with a zero width joiner on each side (HarfBuzz), and names a letter whose joined forms are its standalone glyph: inside a word it would show cut off from its neighbours. Joining types come from Unicode's ArabicShaping.txt: a right-joining letter (ڕ, و) needs a last form, a dual-joining one a first and a last. Exit 1 on a finding, 2 without `uharfbuzz`.
- Run on the 9 fonts `rtl-kurdish-arabic.md` picks and 19 more from `catalogs.md` section 4: all join every Sorani letter except Parastoo, whose ھ (U+06BE) has no end-of-word form; its row now says so. No false alarms on Noto Naskh Arabic, Vazirmatn, Noto Kufi Arabic and IBM Plex Sans Arabic. `rtl-kurdish-arabic.md` section 2 says to run it before a font goes into a Kurdish piece.
- `glyph_check.py --pair <latin> <kurdish>` measures the Latin x-height and capitals against the Kurdish letter bodies (و ه م ص) and tall letters (ا ل ک), and gives a starting size and three sizes to render side by side. Measured on five Kurdish faces against six Latin ones, the Kurdish face decides: about 1.0x for Noto Kufi Arabic up to 1.21 to 1.29x for Noto Naskh Arabic, where the skill had said 1.09 to 1.15x for every pair. `rtl-kurdish-arabic.md`, `craft.md`, `identity.md` and `graphic.md` now give the spread and point to `--pair`.

Logos:
- New `scripts/logo_gaps.py`: gaps between inked shapes narrower than `--min-gap` (0.3 mm by default, marked as a rule of thumb: the research found no standard for it) at the logo's real width, with their place in mm. Exit 1 if any, 2 without Pillow.
- `logo-sheet.html` has a "Sticker cut" cell: the thick outline a kiss-cut sticker is cut round, and the note on a backing shape for a mark that falls apart. `identity.md` section 5 adds both to the logo tests.

Directions from local sources:
- `deal.py` has eleven new graphic and print directions built on visual sources from Kurdistan and its trades: bazaar sign lettering, a carpet or kilim border, the istikan tea glass and saucer, a shop receipt and ledger, dress cloth, old cinema and wrestling bills. Each says in its watch line what turns it into pastiche.
- Every graphic or print deal of three or more keeps one of them, in a family of its own, and its card prints a "Local source:" line. Identity, packaging and illustration deals are unchanged.

Guide gaps:
- `illustration.md`: a scaled-up icon set keeps its stroke as a share of the icon (2 px on 24 px is 8.3%, so 8 px at 96 px), and the hand-off says the stroke.
- `choices.md`: "I don't like the green" is read as a goal the green fails (stand out, print, read) and answered with options that differ on that problem; feedback asked as "I like, I wish, what if".
- `graphic.md`: a bilingual menu sets Kurdish at 1.55 to 1.85 and Latin at 1.2 to 1.45, so it uses a whole-multiple leading or one grid per column, and lines up only the item and price rows.
- `packaging.md`: the allergen list names its standard (the EU's 14 under 1169/2011, or the Gulf's GSO 2810:2025, whose list the research could not read) and the client confirms it with the importer or the authority; no "mm by weight" rule for the net quantity without its source and market (the usual table is the UK's).

Social sizes:
- `catalogs.md` section 6: YouTube thumbnails 3840 x 2160 (2160 x 3840 for Shorts), separate Stories (14% top and bottom) and Reels (14% top, 35% bottom, 6% sides) zones, LinkedIn and X sizes, the Instagram 3:4 grid marked press-reported only, WhatsApp Status a convention with no official source. Every row has its source. `graphic.md` section 4 now agrees with it and points there.

## 3.3.1 (2026-12-19)

- `shoot.mjs` and `tells.mjs` wait up to 60 s for the browser to start, where they waited 15. On GitHub's machine a cold start once took longer, and the check on main failed with "Chrome did not start". A browser that closes with an error before it is ready (a wrong `CHROME_PATH`, a missing library) is now reported at once, with its exit code, so the longer wait never slows down a real failure. A launcher that hands over to the browser and closes with exit code 0 is still waited for.
- New test `tests/checks/browser_start.py`, for both scripts. A browser that starts 20 s late still gives a result: the test uses a shell script, or on Windows a small program built with the C# compiler that ships with Windows. Node in place of the browser is reported within 10 s, with exit code 9. A launcher that hands over is waited for. The first two checks failed before the change: each script gave up after 18 s on a Windows laptop. The third is a guard. Three wrong versions of the fix, planted on purpose in each script (the old 15 s wait, no stop when the browser closes, a stop even on exit code 0), were each caught.
- The check that the changelog's newest entry is 3.3.0 now accepts a later one.

## 3.3.0 (2026-12-18)

The 3.1.0 test builds of a bakery logo and a poster left three gaps. The poster's print PDF was all RGB, with no way to see how its colours would print. The bakery's logo package had 155 files for one small shop. And the logo build never scored its look, while the poster scored itself against web tells and missed the print ones. Each gap now has a tool, and the workflow calls it at the step where it belongs.

- New `scripts/cmyk.py`. `colours` gives a colour's CMYK, what it prints as on a coated-paper press (ISO 12647-2 data from the ICC's PC1 condition), the shift in plain words and the total ink, and names a printable colour to use on screen when the shift is big. `pdf` turns the RGB colours of a Chrome PDF into CMYK, with `--map` to pin brand colours to the brand guide's numbers. It never overwrites its input and refuses a PDF it can't change safely. `check --cmyk` fails while any RGB colour is left, and `swatches` draws screen beside print for colour options.
- Black text and thin lines stay K only. `colours` and `pdf` also say that a big dark ground wants the printer's rich black, and `print.md` section 3 now has the rule `packaging.md` already had.
- New `scripts/handoff.py`. `plan` prints a hand-off sized to the client: a shop gets about 30 files and a guide of 2 to 4 pages, a business 60 to 90 files, an organisation up to about 150. Each person (the owner, the sign maker, the printer, whoever posts online) gets their own folder. `check` fails a logo package that is over budget, or has live text in an SVG, a font missing from a PDF or a guide of the wrong length.
- The review can't be skipped quietly. DESIGN.md has `## Review` (`Look score: N/20`, or `Review skipped:` and why) and `## Could not check`. `handoff.py check` fails without them, and the new `handoff.py review` checks them for any job, a poster as much as a logo. A logo is scored too, from its logo tests.
- New `scripts/tells.mjs`. It renders a print piece's HTML and flags three or more identical panels, a solid pill that reads as a web button, and Kurdish or Arabic lines set under 1.5. `review.md` names the print and poster tells, and the logo sheet has a tile with the mark on a busy photograph.
- Guidance: the client's text is theirs to the last mark (`rtl-kurdish-arabic.md` sections 6 and 8). A name is said aloud in the client's other languages before it is drawn (`identity.md` section 1). A poem or a culture night may take a calligraphic face, one of four that have every Sorani letter.
- `SKILL.md`: the brief asks how big the client is, colour options show what each colour prints as, the review runs `tells.mjs` and ends in DESIGN.md, and the hand-off runs `handoff.py` and, for a CMYK file, `cmyk.py check`.
- Tests: the run grows from 37 checks to 244 (one still needs zxing-cpp). The new checks were written first: each failed before its change, apart from guards that make sure a good file still passes. Faults put into the tools and the guidance on purpose were all caught: 30 of 30 in `cmyk.py`, 23 of 23 in `handoff.py`, 18 of 18 in `tells.mjs`, 13 of 13 in the guidance, 31 of 31 in the workflow wiring and 8 of 8 in the two fixes below. Section references inside one file are now checked too, which found a step in `review.md` pointing at a section that doesn't exist.
- Two fresh builds with this version, on the same briefs as the 3.1.0 round, used every new step. The poster dealt five directions, and `recommend.py` picked the three dots of the ش in شیعر, painted yellow and repeated as the bullets before the three poets. It kept the client's commas and colon, made a CMYK PDF with no RGB left, ran `tells.mjs` (nothing found) and wrote its look score (16/20) and what it couldn't check into DESIGN.md. The logo asked how big the client is and delivered 36 files, where 3.1.0 delivered 155 and 3.2.0 148, with a 3-page guide, every print PDF in CMYK and a written review (15/20). It also listed the name's other meaning (Rojhelat is also the Kurdish region in Iran) for the client to confirm. The poster took 23 minutes and 117 tool calls (3.1.0: 10 and 58, with three directions and none of the new checks), the logo 22 minutes and 90 calls (3.2.0: 20 and 96).
- Two things those builds showed are fixed. Given the project folder, `handoff.py check` counted the work folders beside the package (89 files where 36 were delivered); now it sets aside folders such as `_build` and `.design-options`, picks the `<brand>-handoff` folder, and says what it counted when it can't tell. The poster's PDFs carried Type 3 fonts, which Chrome writes for a variable font file; `cmyk.py check` now warns about them, and `print.md` section 4 says to use static font files for print, cut from the variable file with fontTools when the download has none.

## 3.2.0 (2026-12-18)

A test build of a bakery logo with 3.1.0 showed three directions and recommended the familiar one, an arch with a rising sun, though its own card said other sunrise logos look like it. The idea only that name could have (the dots of the ژ as rays) came second.

- `deal.py` deals five directions by default, each from a different family. With five slots, the old fill-up dealt a second card of one family in 12 of 80 filter combinations; now a family is never dealt twice. The trade, the tone and recent deals only decide which come first; `--have` and `--exclude` still drop cards. When fewer families fit, fewer are dealt and the header says so.
- New `scripts/recommend.py`. Every option on a comparison page answers `only` (what in it only this client has), `looksLike` (what it resembles) and `fails` (the tests it fails). The script marks the option to recommend by a fixed rule: passes its tests, then something only theirs, then looks like nothing found. The check fails when the page marks another option or none. The rule is for the rounds that choose an idea (the direction, the colours); for a size, a pairing or an arrangement it says to set the mark by hand.
- `compare.html` shows the three answers under each option's note, keeps its options as JSON so the script can read them, and puts five phone-size options in one row.
- `SKILL.md`, `directions.md`, `choices.md` and `identity.md`: four or five directions for new work, Only theirs and Looks like on the option card, asking in text when five options don't fit the question tool, and "more" means new concepts dealt with `--exclude`, not variants.
- `tests/run.py`: 21 new checks (five directions from five families for every kind; 1,920 filtered deals that never repeat a family and put the trade and tone first; the recommendation rule on the bakery round). All 21 fail on 3.1.0. Fifteen faults put into the two scripts on purpose were all caught.
- A fresh build of the same bakery logo with this version dealt five directions, and `recommend.py` recommended the one only this name has (the dots of the ژ drawn as suns) over a seal, a type pair, a samûn diamond and a sun rising from the tandoor. It cost about the same as the three-direction build: 20 minutes and 312k tokens, against 22 minutes and 301k.

## 3.1.0 (2026-12-17)

Findings from a design research run (the logos of the 100 most valuable brands, every Arabic-script Google font, and what current sources say about AI-made work), kept to what this skill didn't already say.

- `catalogs.md` section 4: every Google Fonts family tagged `arabic` was checked again with `glyph_check.py` (62 families, 32 pass). New in the safe list: Mirza, Marhey, Cascadia Mono and Code, Google Sans, the Noto UI cuts and three colour-font versions. New in the lacking list: Alan Sans, Firjar, Oi, Qahiri, Badeen Display, Blaka, Cairo Play, Handjet, Thabit, Vibes, Alkalami, Ruwudu, Gulzar and Amiri Quran. Noto Nastaliq Urdu has the letters but is the wrong style for Sorani.
- `identity.md`: what to say when a client wants a symbol with no name (only 34 of the 100 most valuable brands use theirs alone, each after decades); a flip test (mirrored and upside down) next to the human tests; and the cover test for the system (hide the mark: is the piece still theirs?).
- `craft.md` section 3: colour options get reasons a client can check. The two popular colour-psychology figures have no published study behind them, so they are never quoted, and the top-100 count shows that blue sets nobody apart by itself.
- `directions.md` section 5: one reference is a trap. Name the property wanted from it, and bring two or three references from different fields.
- `review.md` section 5: three writing habits from Wikipedia's editors, with the fix (a fact, not a different adjective).
- `resources.md`: Logobook, and copywork and critique as ways to practise.
- New test task `symbol-only-logo` in `evals/evals.json`. It hasn't been run yet.

## 3.0.2 (2026-12-08)

- The skill moved into `skills/mshmsh-visual-design/`, where the Claude app looks for a plugin's skills. Before, the app installed the plugin but found no skill in it, so it couldn't be used there. Nothing in the skill changed.

## 3.0.1 (2026-12-02)

- The repo is also a Claude plugin (`.claude-plugin/plugin.json`), listed in the marketplace `mshmsh03/mshmsh-skills`. Added there in the Claude app with Sync automatically on, the skill updates itself on every change to main, with no zip to upload; in Claude Code it updates with the marketplace's auto-update. The plugin file sets no version on purpose: each commit is then a new version, so every change reaches people. The zip and `npx skills add` still work.

## 3.0.0 (2026-12-02)

Graphic design only. Websites, apps and other software screens are no longer this skill's job, neither how they look nor how they work. Asked to restyle a site or an app, it says so in one line and stops. Graphic pieces for a product (its logo, app icon, illustrations, a post announcing it) are still in scope.

- Removed: `references/stacks.md` (theming Next.js, Tailwind and Flutter), `references/motion.md` (interface motion) and `scripts/design_scan.py` (a scanner for website and app code).
- `craft.md`: the sections on interface words, states and interaction, app screens, dashboards and tills, and landing pages are gone. Its modes are now Persuade, Read and Show, for pieces. Type sizes are given for print, and the CSS type scale is gone.
- `review.md`: the technical audit (/20), the web quality-floor checklist, worst-case screen data and the motion review are gone. The look score, visual load, the AI-look tells and the checklists stay, renumbered (the tells are now section 5).
- `catalogs.md`: the landing-page patterns, the POS and dashboard palettes and the screen-only style families are gone. `rtl-kurdish-arabic.md`: the web and Flutter setup sections are gone.
- `deal.py` deals only print, identity, packaging, illustration and graphic directions (49 of them); the 31 website and app directions are gone.
- `choices.md`, `directions.md` and the DESIGN.md template use graphic examples instead of buttons and screens.
- Test tasks: the landing-page redesign, the POS checkout polish and the button tweak are gone; a new one checks that a website request is declined.

## 2.1.0 (2026-12-02)

The review scores how the work looks, not how a screen works.

- The usability score out of 40 (Nielsen's ten heuristics) is replaced by a look score out of 20: hierarchy, type, colour, layout and spacing, and how specific the work is to the client, 0 to 4 each, with bands. It works for every piece, not only interfaces. Earlier /40 scores measured something else, so a new series starts.
- The personas, who walked tasks through the screens, are replaced by a visual-load check (one focus, grouping, how many things compete), judged at the real sizes.
- The two plain verdicts (specific or interchangeable, the 5-second test), the things that cap the look, the technical audit (/20), the AI-look tells and the checklists are unchanged.

## 2.0.1 (2026-12-02)

- The skill now says what it is for: how things look. How a screen works (flows, navigation, what each control does, its states, platform behaviour) is left as it is, and Claude says so in one line when a look can't be fixed without changing it.
- A shorter description (772 characters, down from 1,017 of the 1,024 allowed), so Claude picks this skill for requests about looks and not for requests about how a screen works.

## 2.0.0 (2026-11-20)

Extended to brand identity, packaging, illustration and graphic design after studying the open skills for each, then renamed from designa-xoshaka to mshmsh-visual-design.

- Brand identity (`references/identity.md`): the brief, mark architectures with a primary, compact and favicon-grade mark, Kurdish and Latin lockups designed together, drawing marks in SVG, the tests every mark passes, colour values for screen and print, guidelines and the hand-off package.
- Packaging (`references/packaging.md`): the converter's dieline and its layers, the front and the shelf tests, ranges, the legal information (including Iraq's Arabic labelling), barcodes at GS1 size, inks, white ink and finishes, Kurdish on packs, mockups and preflight.
- Illustration (`references/illustration.md`): the style sheet, ten style families, ways to produce it, SVG craft, characters, local motifs and patterns, rules for generated images.
- Graphic pieces (`references/graphic.md`): one message and three reading levels, grids and mirrored reading paths, type for distance and phones, 2026 social sizes and safe zones, templates, and making it in code, Canva or Figma.
- Free resources (`references/resources.md`): tools, fonts, icons, illustration and photo sources with their licences, packaging tools, references and learning.
- New tools: `scripts/ean13.py` (checks a GTIN and draws its EAN-13 at exact size), `assets/logo-sheet.html` (every logo test on one sheet), `assets/pack-mockup.html` (3D box and jar from flat artwork).
- `scripts/deal.py` deals directions for identities, packs, illustration and graphic pieces too (41 new directions).
- Review tells and ruts for logos, packs, illustration and posters; a bigger DESIGN.md template; four new test tasks in `evals/`.
- Tests in `tests/`, run by GitHub on every push; a release zip for the Claude app on every change to main.

## 1.0.0 (2026-10-22)

designa-xoshaka: design that never changes anything without asking, for websites, apps, dashboards, Flutter and POS screens, menus, business cards and letterheads, in English, Kurdish and Arabic.
