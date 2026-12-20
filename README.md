# mshmsh-visual-design

[![skills.sh](https://skills.sh/b/mshmsh03/mshmsh-visual-design)](https://skills.sh/mshmsh03/mshmsh-visual-design) [![Check](https://github.com/mshmsh03/mshmsh-visual-design/actions/workflows/check.yml/badge.svg)](https://github.com/mshmsh03/mshmsh-visual-design/actions/workflows/check.yml)

A Claude skill for graphic design that never changes anything without asking (formerly **designa-xoshaka**). Every change (a colour, a font, a layout, a logo shape, a pack front) is offered as 2 to 4 concrete options with a preview, and only the one you pick gets applied.

It covers logos and brand identities with their guidelines, packaging and labels, illustration, posters, flyers, social media posts, banners and ads, and printed pieces like menus, business cards and letterheads. It is built for work in English, Kurdish and Arabic, with right-to-left done properly: real Kurdish fonts, optical size matching, mirrored layouts, digits and mixed-direction text.

It is for graphic design only. Websites, apps and other software screens are not its job, neither how they look nor how they work: asked to restyle a site, it says so and stops. Graphic pieces *for* a product are in scope: its logo, its app icon, its illustrations, a post announcing it.

It blends the best parts of design skills (impeccable, taste-skill, ui-ux-pro-max, unslop-ui, Anthropic's frontend-design, and for brand, packaging and illustration work, RampStack's logo and identity skills plus open packaging, poster and SVG skills) with lessons from real client projects. See the credits below.

## Install

**Claude app, updating itself:** go to Customize > Plugins > Add > Add marketplace, enter `mshmsh03/mshmsh-skills`, turn on Sync automatically, and install mshmsh-visual-design from it. Every new version arrives by itself. It shows up as `mshmsh-visual-design:mshmsh-visual-design`. If you uploaded the zip before, delete that copy so the skill doesn't load twice.

**Claude Code, as a plugin that updates itself:**

```bash
claude plugin marketplace add mshmsh03/mshmsh-skills
claude plugin install mshmsh-visual-design@mshmsh-skills
```

Then turn on updates once: type `/plugin`, open the Marketplaces tab, pick mshmsh-skills and turn auto-update on (it is off by default for marketplaces outside Anthropic's). Without it, `claude plugin update mshmsh-visual-design@mshmsh-skills` gets the newest version. Use the plugin or the plain skill below, not both.

**Claude app, by hand:** download [mshmsh-visual-design.zip](https://github.com/mshmsh03/mshmsh-visual-design/releases/download/latest/mshmsh-visual-design.zip) and upload it in your skill settings. To update, upload the new zip in place of the old one. Comparison pages, the logo sheet, the pack mockup and the scripts need Claude Code (or any computer with Node.js and Python).

**Claude Code, as a plain skill (full version with scripts):**

```bash
npx skills add mshmsh03/mshmsh-visual-design
```

Or by hand: download this repo and put its `skills/mshmsh-visual-design` folder at

- Windows: `C:\Users\<you>\.claude\skills\mshmsh-visual-design`
- macOS / Linux: `~/.claude/skills/mshmsh-visual-design`

Restart Claude Code, then type `/mshmsh-visual-design`, or just ask for design help ("design a logo for my bakery", "a label for a 500 g honey jar", "an Instagram post for Friday's event", "design a bilingual menu"). To update, run the install command again.

**Renamed:** this skill was called `designa-xoshaka` until 2026-11-20. If you have the old one, remove it after installing this one so the two don't both load. In the Claude app, delete designa-xoshaka. In Claude Code, run `npx skills remove designa-xoshaka -g`.

## What you need

- Node.js 22 or newer and Chrome or Edge, for rendering pieces, comparison pages, logo sheets and pack mockups (`scripts/shoot.mjs`), and for the print-piece check (`scripts/tells.mjs`).
- Python 3.8 or newer for the direction dealer, the recommendation check, the contrast checker, the barcode tool, the print-colour tool and the hand-off check. `python -m pip install fonttools brotli` adds the font glyph checker, `uharfbuzz` its joining check (`--joins`), and `pillow` the logo gap check.

## How it works

1. **It looks first.** It reads the brand files and any `DESIGN.md`, and renders the client's existing pieces at their real size in each language. For brand and print work it looks for the old logo, product photos, the printer's dieline and the legal text.
2. **A short brief.** It asks only what it couldn't find: who it's for, what they should do, the brand, the languages, the print sizes or platforms, and where the work gets made (code, Canva or Figma). The answers are saved in `DESIGN.md`.
3. **Directions** (for new work and redesigns). It deals five directions that differ in structure, not just colour, and grounds each in what only this client has. The recommendation goes, by a fixed rule, to the one only this client has that passes the tests, not to the familiar one. Logos first differ in architecture (wordmark, letter symbol, seal...), packs in the structure of the front shown as a range, illustration in style family, posters and print in layout. They are built as real mockups and shown side by side in your browser, next to the current version.
4. **One decision at a time.** Every change becomes a question with 2 to 4 options. Each option has a preview, its cost, and a recommendation.
5. **Only what you pick.** The picked option is applied, rendered again to prove it worked, and logged in `DESIGN.md`. Things you decline are remembered and never offered again.
6. **Review.** A look score out of 20 (hierarchy, type, colour, layout, and how specific it is to the client), a visual-load check at the real sizes, and the checklists for logos, packs, illustration and graphic pieces, with every finding offered as a choice, never fixed silently. Logos are scored too. The score and what couldn't be checked go into `DESIGN.md`, and the hand-off check fails without them.

Say "you decide" to hand a decision back, mix options ("A's colours with C's type"), or answer "not nice" to go back and get fresh options.

## What it designs

- **Logos and identities:** the brief ("this, not that", the competitor wall), mark architectures with a primary, compact and favicon-grade mark, Kurdish and Latin lockups designed together, drawing marks as clean SVG, a test sheet for every candidate (16 px, app icon masks, one colour, reversed, blur, print size, competitor wall), colour values in HEX, RGB, CMYK and Pantone, a guidelines document and a hand-off package sized to the client (a one-shop business gets about 30 files).
- **Packaging and labels:** the converter's dieline and its layers, the front's hierarchy with shelf, arm's-length and thumbnail tests, ranges and variants, the legal information (including Iraq's Arabic labelling rules), barcodes at exact GS1 sizes, inks, white ink and finishes, Kurdish on packs, a 3D box and jar mockup, and a preflight list.
- **Illustration:** a written style sheet, ten style families, production routes (SVG in code, drawn, generated then rebuilt), characters, local motifs and patterns, and rules for generated images.
- **Graphic pieces:** one message and three reading levels, grids and mirrored reading paths, type sizes for distance and phones, current social sizes and safe zones (including Instagram's 3:4 grid), templates and series, and making it in code, Canva or Figma.
- **Print:** menus, business cards, letterheads and flyers, with bleed, type on paper, building and checking print-ready PDFs, and what each colour will look like on paper, with RGB PDFs turned into CMYK.
- **Free resources:** a vetted list of free tools, fonts, icons, illustration and photo sources with their licences, packaging tools, references and learning resources (`references/resources.md`).

## Kurdish fonts that really work

Google's "Arabic" label doesn't mean a font can write Kurdish. Thirty-five Arabic-script Google Fonts were checked against every Sorani letter. Many popular ones fail: Cairo, Almarai, Alexandria, Changa, El Messiri, Lalezar, Lemonada, Markazi Text, Rakkas and Rubik lack ڕ ڵ ە ۆ ێ, and Readex Pro and Tajawal lack even پ چ ژ ک گ ی. The skill only offers fonts that pass, and `scripts/glyph_check.py` checks any other. The full list is in `references/catalogs.md`.

## Tested

- **Asking first** (October 2026, when the skill still covered screens): tested against plain Claude with skill-creator's method on four tasks, a simulated user who always takes the recommended option, and an independent grader reading every diff. With the skill every change was asked first and the grader found no unasked changes; plain Claude made 8 to 13 unasked changes per task when changing existing work. Checks passed: 95% with the skill, 67% without. Three of those four tasks were about screens, so they are no longer in `evals/`.
- **The tools** (November 2026): 28 barcodes from `ean13.py` (random numbers at 80, 100 and 150%) all decoded back to the right number with a barcode reader; the logo sheet and pack mockup were rendered and inspected.
- **Now:** seven test tasks in `evals/evals.json`: a bilingual business card, a honey label and gift box, a kiosk logo, an event post and story, illustrations for empty screens, a website request the skill must decline, and a request for a symbol-only logo (added in 3.1.0 and not run yet). `python tests/run.py` (run by GitHub on every push) checks the references, the dealer, the barcode tool and the preview pages.

## What is in this folder

| Path | What it is |
| --- | --- |
| `skills/mshmsh-visual-design/SKILL.md` | The workflow and the one rule |
| `skills/mshmsh-visual-design/references/choices.md` | How every change is asked: options, previews, comparison pages, reading answers |
| `skills/mshmsh-visual-design/references/directions.md` | Making options that really differ: inventory, dealing, option cards, ruts to avoid |
| `skills/mshmsh-visual-design/references/craft.md` | Type, colour, layout, surfaces, imagery and the words on a piece |
| `skills/mshmsh-visual-design/references/review.md` | The look score (/20), visual load, AI-look tells (including logos, packs, illustration and posters) |
| `skills/mshmsh-visual-design/references/rtl-kurdish-arabic.md` | Fonts, sizing, mirroring, numbers, Word and PDF traps |
| `skills/mshmsh-visual-design/references/print.md` | Bleed, sizes, type on paper, building and checking print files, Canva exports |
| `skills/mshmsh-visual-design/references/identity.md` | Logos and brand identities: brief, architectures, bilingual lockups, tests, colour values, guidelines, hand-off |
| `skills/mshmsh-visual-design/references/packaging.md` | Boxes, labels and pouches: dielines, the front, ranges, legal information, barcodes, inks, finishes, preflight |
| `skills/mshmsh-visual-design/references/illustration.md` | Style sheets, style families, SVG craft, characters, patterns, generated images |
| `skills/mshmsh-visual-design/references/graphic.md` | Posters, flyers, social posts and ads: hierarchy, type for distance, sizes, safe zones, templates |
| `skills/mshmsh-visual-design/references/resources.md` | Free tools, fonts, icons, assets with licences, packaging tools, references, learning |
| `skills/mshmsh-visual-design/references/catalogs.md` | Style families, palettes by trade, type pairings, Arabic-script fonts, print identity styles |
| `skills/mshmsh-visual-design/scripts/glyph_check.py` | Finds characters a font can't draw (boxes), and with `--joins` letters that are in the font but don't join |
| `skills/mshmsh-visual-design/scripts/rtl_text.py` | Finds Persian digits, mixed digit systems, ASCII punctuation, tatweel and Arabic yeh and kaf in Kurdish or Arabic text |
| `skills/mshmsh-visual-design/scripts/contrast.py` | WCAG contrast ratios |
| `skills/mshmsh-visual-design/scripts/palette.py` | Even OKLCH steps of one colour (`ramp`: 11 steps, 50 to 950, chroma lowered instead of clipped) and the nearest colour of the same hue that reaches 4.5:1 and 3:1 on a ground (`pair`) |
| `skills/mshmsh-visual-design/scripts/shoot.mjs` | Renders an HTML or SVG piece to PNG at any size, right-to-left, and to PDF for print |
| `skills/mshmsh-visual-design/scripts/deal.py` | Deals five design directions at random, each from a different family (print, identities, packs, illustration, graphic pieces), so options aren't the usual default |
| `skills/mshmsh-visual-design/scripts/recommend.py` | Marks the option a comparison page recommends by a fixed rule: something only this client has, passes its tests, looks like nothing known |
| `skills/mshmsh-visual-design/scripts/ean13.py` | Checks a GTIN's check digit and draws its EAN-13 barcode at exact GS1 size; refuses bars shorter than GS1 allows, a label too small, and red, orange or yellow bars |
| `skills/mshmsh-visual-design/scripts/logo_gaps.py` | Finds gaps in a logo too thin to survive engraving, embossing or a small print size, with their place in mm |
| `skills/mshmsh-visual-design/scripts/scan_check.py` | Reads back every QR code and barcode in an exported file: what it says, its printed size, contrast (barcodes in red light, as shop scanners read), quiet zone, and a phone's view from 10 times its width (zxing-cpp and Pillow) |
| `skills/mshmsh-visual-design/scripts/cmyk.py` | Print colour on coated or uncoated paper: what a screen colour prints as and how far it shifts, RGB PDFs made CMYK (brand colours pinned with `--map`, TrimBox and BleedBox with `--bleed`), a PDF colour check, and screen-beside-print swatches |
| `skills/mshmsh-visual-design/scripts/handoff.py` | A hand-off sized to the client (a shop about 30 files, a business 60 to 90, an organisation up to about 150), a check that the review was written down, what a print PDF really is (`pdf`), and whether a picture has the pixels for its size and viewing distance (`ppi`) |
| `skills/mshmsh-visual-design/scripts/tells.mjs` | Flags repeated identical panels, web-button shapes and tight Kurdish or Arabic lines on a print piece or post made in HTML, and, with `--brief`, text the client never wrote |
| `skills/mshmsh-visual-design/assets/compare.html` | The side-by-side comparison page |
| `skills/mshmsh-visual-design/assets/logo-sheet.html` | Every logo test on one sheet |
| `skills/mshmsh-visual-design/assets/pack-mockup.html` | A 3D box and jar mockup from flat panel artwork |
| `skills/mshmsh-visual-design/assets/DESIGN-template.md` | The design contract every project gets |
| `evals/` | Test tasks for the skill |
| `tests/` | `run.py` and its fixtures: the checks GitHub runs on every push |
| `CHANGELOG.md` | What changed in each version |
| `skills/mshmsh-visual-design/THIRD-PARTY-NOTICES.md` | The projects this skill learned from, and their licences |
| `.github/` | The tests GitHub runs on every push, and the job that builds the release zip |

## Credits

See [THIRD-PARTY-NOTICES.md](skills/mshmsh-visual-design/THIRD-PARTY-NOTICES.md) for the projects this skill learned from and their licences.

## Licence

MIT. See [LICENSE](LICENSE).
