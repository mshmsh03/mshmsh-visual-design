# Kurdish, Arabic and right-to-left

Most of these rules come from real bilingual and trilingual client work (menus, business cards, letterheads, packs, posts). Every rule here was learned by getting it wrong once.

## Contents
1. The short version
2. Fonts
3. Size, line height and what never to do to Arabic script
4. Mirroring
5. Numbers, prices and mixed direction
6. Words: who writes the Kurdish
7. Word and PDF
8. Checks before showing anything

---

## 1. The short version

1. The client's brand fonts and files are the reference. Stand-ins have been rejected every time.
2. Judge nothing rendered in a substitute font. Load the real files first.
3. Kurdish and Arabic need optical size compensation, and how much depends mostly on the Kurdish face: from about **1.0x for a Kufi to 1.3x for a Naskh** (section 3). `glyph_check.py --pair <latin> <kurdish>` gives the pair's starting point; pick by eye from side-by-side renders.
4. Never letter-space, fake-uppercase, stroke, italicise or split Arabic-script text into letters. Open the line height. Start-align body text; justify only with real kashida, never with tatweel or wide word gaps (section 3).
5. The right-to-left version is a true mirror of the left-to-right master, reading order included.
6. Western or Eastern digits, and Arabic or ASCII punctuation, are the client's call, asked once and recorded (section 5). Signed numbers, phones, URLs and Latin names live in isolated left-to-right runs.
7. Any Kurdish Claude writes is a draft for a native speaker's read. Never "correct" the client's spelling.

## 2. Fonts

**Sorani needs these letters beyond Arabic:** ڕ ڵ ێ ۆ ە ڤ پ چ ژ گ, plus the Kurdish forms ی ک (not Arabic ي ك). Check coverage with `scripts/glyph_check.py <font> --sets kurdish` and render a real Kurdish sentence, never lorem ipsum.

**Having the letter is not enough: it must join.** A font can map ڵ or ڕ and still draw it in its standalone shape inside a word, cut off from its neighbours. `scripts/glyph_check.py <font> --joins --sets kurdish` shapes each letter alone and with a joiner on each side (HarfBuzz; `python -m pip install uharfbuzz`) and names every letter whose joined forms are the standalone glyph. Run it on any font before it goes into a Kurdish piece. Joining types come from Unicode's ArabicShaping.txt (https://www.unicode.org/Public/UCD/latest/ucd/ArabicShaping.txt). It proves the joined forms exist, not that the strokes meet, so still look at a rendered sentence. Tested 2026-12-19: every font picked in the table below and the display faces in the list passed.

Seen working:

| Font | Use | Notes |
|---|---|---|
| Client's brand face (e.g. the UniSIRWAN family: Adelle, Somar, Ping) | Everything, when the brand has one | Licensed per client; ask, and don't write licence claims yourself. Somar has every Kurdish letter but no ®. Ping also has a full Latin set (one face can set a bilingual lockup), but no box-drawing glyphs. |
| IBM Plex Sans Arabic | App UI, safe default and fallback | Latin + Arabic + every Kurdish letter. Pairs with IBM Plex Mono for money. |
| Noto Kufi Arabic (headings) + Noto Sans Arabic (text) | Pieces without a brand Arabic face | Free, wide coverage. |
| Vazirmatn (text) + Noto Kufi Arabic (headings) | Long reading, reports | |
| Rounded faces (e.g. Zain) to match a rounded Latin brand | Playful brands | Check joins by eye (a ک-ڕ join came apart until kerning was turned off). |

- **"Arabic" is not "Kurdish".** Many popular Arabic Google Fonts lack Sorani letters (checked 2026-10-22 and again 2026-12-17, when 30 of the 62 families tagged `arabic` failed): Alexandria, Almarai, Cairo, Changa, El Messiri, Lalezar, Lemonada, Markazi Text, Rakkas and Rubik miss ڕ ڵ ە ۆ ێ, and Readex Pro and Tajawal miss even پ چ ژ ک گ ی. Full coverage list in `catalogs.md` section 4.
- **One family per script per document.** Never mix two Kurdish faces inside one language's content.
- **Pair by voice and weight.** A heavy food-brand Latin (Montserrat Black) wants a heavy Kurdish face (Adelle ExtraBold), not a light text face.
- **Poems, culture nights and heritage pieces** can take a calligraphic face for the one big headline line, with a plain reading face for everything else. Safe display faces (each covers every Sorani letter, `catalogs.md` section 4): Aref Ruqaa, Amiri, Katibeh, Reem Kufi. Before offering one, run `glyph_check.py <font> --sets kurdish,punct-ar` on the real headline, because Aref Ruqaa and Reem Kufi lack some Arabic punctuation. Show it as one option beside a plain pairing. Never nastaliq for Sorani, and one display face per piece.
- **Symbols are font characters too.** ➜ ✎ ® • and box-drawing characters have printed as boxes or wrong shapes. Use SVG icons for UI symbols, and check every special character with `glyph_check.py --scan <src>`.
- Fallback stack: brand face, then a wide-coverage face (IBM Plex Sans Arabic or Noto Sans Arabic), then `system-ui`.

## 3. Size, line height and what never to do to Arabic script

- **Size compensation.** Arabic-script letter bodies are short next to Latin capitals, so the same point size reads smaller. Factors that worked: about 1.15x in print and 1.14x on the web for a bold display pair, 1.1x in a Flutter theme, and 1.09x for a text face in Word. Measured on 2026-12-19 (`glyph_check.py --pair`, five Kurdish faces against Inter, Noto Sans, IBM Plex Sans, Montserrat, Bricolage Grotesque and Playfair Display), the Kurdish face matters far more than the Latin one. Matching the letter bodies (و ه م ص) to the Latin x-height would take about 1.05x for Noto Kufi Arabic, 1.3x for IBM Plex Sans Arabic, 1.4x for Noto Sans Arabic and Vazirmatn and 1.5x for Noto Naskh Arabic, while the tall letters (ا ل ک) already reach the Latin capitals at 0.87 to 1.08x. The starting points between the two: about 1.0x for Noto Kufi Arabic, 1.07 to 1.14x for IBM Plex Sans Arabic (the factors that worked sit here), 1.14 to 1.21x for Noto Sans Arabic, 1.18 to 1.25x for Vazirmatn and 1.21 to 1.29x for Noto Naskh Arabic. `--pair` also gives the three sizes to render. **This is a choice to offer**: render 3 sizes side by side (for example 1.06x / 1.10x / 1.14x) and let them pick. At a first, larger guess, the Kurdish was judged to look bigger than the English. Ink-height measurements mislead, so the eye decides.
- Don't scale Latin digits (prices) by the Kurdish factor.
- **Line height:** about 1.55 for headings and 1.6 to 1.85 for text. Latin-tight leading (1.05 to 1.15) made diacritics hit the line above. `node scripts/tells.mjs <html>` flags any Arabic-script block of two or more lines set under 1.5; one line of display text is left alone.
- **Justified text: a policy.** Clients often ask for justified paragraphs. Chrome and Firefox justify Arabic script by widening the word gaps only (they insert no kashida), which gives rivers. So:
  1. **Start-align by default** (right edge flush for Kurdish and Arabic, ragged left). Say so in the hand-off.
  2. **Justify only with real kashida:** a layout tool with a kashida feature, or by hand at chosen joins, **at most one kashida in a word**, never several close together or on neighbouring lines, and in a style that suits the face (a naskh kashida in a Kufi face looks wrong). Keep the word gaps of neighbouring lines within about 2x of each other. This is typesetting work, so it is not editable afterwards.
  3. **Never tatweel characters (U+0640) and never wide word gaps** to fill a line. Tatweel is a fixed-width character from metal-type days, not a feature of the script.
  4. **Say in the hand-off what was done:** "start-aligned", or "justified by hand with kashida; not editable".
  Sources: W3C Arabic Layout Requirements 7.2.5 and 7.2.6, https://www.w3.org/TR/alreq/ (kashida at chosen joins, at most one per word, many close together make an uneven colour); Titus Nemeth, https://research.reading.ac.uk/typoarabic/on-arabic-justification-part-1/ (tatweel "an artefact of typographic technology"). That browsers insert no kashida is from a WebKit bug report: secondary, test it in the browser you use. `scripts/rtl_text.py` flags every tatweel.
- **Never:** letter-spacing (positive or negative, because it breaks the joins), uppercase emphasis (the script has no case), text stroke, synthetic italics, or letter-by-letter animation. Emphasise with weight, size or colour instead. Animate whole words or lines, or reveal intact text with a mask.
- Every tracked Latin style (eyebrows, buttons, labels) must reset under right-to-left: `ltr:tracking-wide`, or `:lang(ckb) { letter-spacing: normal }`.
- English labels that rely on spaced capitals become slightly larger plain text in Kurdish.
- **Room to grow:** Kurdish often runs longer (one English nav word became three). Use `whitespace-nowrap` where a label must stay on one line, give boxes room, and test overflow at 1.3x text scale.

## 4. Mirroring

- **Pieces built in HTML** use logical properties (`margin-inline`, `padding-inline`, `inset-inline-start`, `text-align: start`), so one file serves both directions. Shadows, tilts and gradient directions don't flip by themselves: set them per direction. A tilted sticker should lean the same way relative to the reading direction.
- **Mirror** arrows, chevrons, progress bars, timelines and the order of a carousel post's slides. **Never mirror** logos, play/pause and media controls, checkmarks, clocks, or a speaker icon.
- **Reading order mirrors too.** Timelines, step flows, table column order and cascades run right to left, and bullets, number badges and accent bars move with their text. Right-aligning text inside a left-to-right layout is not right-to-left. That was rejected as "the text is not in the right alignment".
- **Build the right-to-left piece as an exact mirror of the master** (same grid, sizes and spacing). A Kurdish page built on its own overflowed and had to be rebuilt as a mirror.
- The brand panel or logo sits on the **leading edge**: left on the English side, right on the Kurdish/Arabic side. Use the logo pack's Arabic-led variant if it has one.
- A bilingual one-pager without mixing languages: English on the left, the price on the centre line, Kurdish on the right, one type scale, and never two languages inside one line.

## 5. Numbers, prices and mixed direction

- **Digits and punctuation are choices.** Ask the client once, per client, and record the answers in DESIGN.md: Western (0-9) or Eastern (٠-٩) digits, and Arabic or ASCII punctuation. Then use them everywhere. One Kurdish menu used Western digits on purpose. `Intl` with `ckb` or `ar-IQ` gives Eastern digits by default, so set `numberingSystem: "latn"` or `"arab"` deliberately.
- **Which Eastern digits:** Sorani's native digits are the Arabic-Indic range **U+0660 to U+0669** (٠١٢٣٤٥٦٧٨٩), the same as Arabic, **not** the Persian range U+06F0 to U+06F9 (۰۱۲۳۴۵۶۷۸۹), whose 4, 5 and 6 look different and give it away to a native reader. r12a also says modern Sorani text "much of the time" uses ASCII digits, so Western digits are fine when the client chose them. Sources: https://r12a.github.io/scripts/arab/ckb (Sorani orthography notes) and CLDR's `ckb` numbers file (default numbering `arab`), https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/cldr-numbers-full/main/ckb/numbers.json. r12a also notes that Sorani's 2 usually has a simpler shape, which a font shows only if it handles `ckb`: look at a "2" in the render.
- **Which punctuation:** the Arabic comma **،** (U+060C), semicolon **؛** (U+061B) and question mark **؟** (U+061F), curly quotes “ ” and …, plus the ASCII ! ( ) . : [ ] (r12a, same page). A keyboard types the ASCII `,` `;` `?`, so check them. r12a marks « » ‹ › as "to be investigated" for Sorani: don't call them standard. Paired brackets mirror by themselves in a right-to-left run, so check them by eye, never flip them by hand.
- **Which letters:** Sorani writes ی (U+06CC) and ک (U+06A9). r12a's "Confusables & spelling errors" table lists Arabic yeh (U+064A) and Arabic kaf (U+0643) as incorrect: the fonts often look the same, but search and spell-check break. Flag them, but keep the client's own spelling (section 6).
- Store ASCII digits in data; what the piece shows follows the client's choice. On input, normalise both ٠-٩ and ۰-۹ (the Persian forms some keyboards type).
- **Isolate** anything that must stay left-to-right inside Kurdish/Arabic text: signed numbers, percentages, phones, emails, URLs, times, codes and Latin names. In HTML pieces use `<bdi>`, `dir="ltr"` or `unicode-bidi: isolate`. In other text use U+2066 ... U+2069 (write the escapes). A minus sign has flipped sides before.
- "·" next to Kurdish digits reads as the Kurdish zero ٠. Use a colon or parentheses.
- **Prices:** tabular figures at the inline end of the row, a non-breaking space between amount and unit, and no decimals for IQD. Pick "IQD" or "د.ع" once and keep it consistent. Never write "IQD · IQD", and drop redundant "all prices in IQD" lines.
- Proofread every Eastern-digit number. A misplaced separator once made a price read ten times too high.

## 6. Words: who writes the Kurdish

- The person's or the client's own Kurdish wording always wins. List every string Claude wrote in DESIGN.md under "Text to check".
- **The client's text is theirs to the last mark:** the words, the spelling, the punctuation, the line breaks and the digits as they typed them. A poem's commas and a colon are part of the poem. If the layout needs one changed (a comma that splits a line badly, a colon that looks odd), show the piece both ways and ask. Never drop, add or move a mark silently.
- Keep the client's spelling exactly, including their keyboard letters. If they typed ی ک, don't swap in Arabic ي ك. Flag any deviation; never fix it silently.
- Never literally translate a brand name (one site invented an Arabic brand name the client had never used), and never transliterate a personal name (it invents a spelling). Latin names stay Latin.
- Kurdish Sorani is `ckb` (lang attribute and locale). Kurmanji in Latin script is `kmr` and runs left-to-right.

## 7. Word and PDF

- **python-docx:** `font.size` writes `w:sz`, but right-to-left runs take their size from `w:szCs` (bold `w:bCs`, italic `w:iCs`). Without it, every Kurdish size change silently does nothing. Kurdish paragraphs need paragraph-level `w:bidi`, and then `w:jc` left/right mean start/end. Check bracket direction by zooming the render, not by reasoning about it.
- **Fonts in PDFs:** verify embedding with `pdffonts`. A `.ttf` can be CFF inside, and Word may still substitute it. `fsType = 4` (preview and print) means the PDF is the deliverable and the .docx is a working file.
- **Make PDFs from HTML** (WeasyPrint or Chrome) so shaping and bidi are handled. If you must draw text yourself (PyMuPDF), reshape with `arabic_reshaper` and reorder with `python-bidi`, then wrap lines yourself.
- In a sandbox, embed fonts as base64 woff2: a blocked font host falls back silently.

## 8. Checks before showing anything

- `python scripts/rtl_text.py <html, svg or text file> [--lang ckb|ar|fa] [--digits arabic|western|persian]`: run it on every piece with Kurdish or Arabic text, in each language version, before showing it and again on the final. It lists, with the line and the snippet, Persian digits, two digit systems in one piece, ASCII `? , ;` touching Arabic-script words, tatweel, and (Kurdish) Arabic yeh and kaf. Pass `--digits` with the client's recorded choice. Read the findings as questions: the client may have asked for the ASCII mark. It does not read the words, so a native speaker still does.
- `python scripts/glyph_check.py <font files> --scan <files>`: every character the piece uses, against the real fonts.
- `node scripts/shoot.mjs <file> <out> --dir=rtl`: a quick look at the mirrored layout of an HTML piece. Do the proper check on the final exports in each language.
- Read the Kurdish renders yourself: joins intact, no clipped diacritics, digits as chosen, isolated runs in the right place.
- Compare the client's text with the piece character by character: words, punctuation, line breaks and digits. Every difference was asked about and is listed in DESIGN.md under "Text to check".
