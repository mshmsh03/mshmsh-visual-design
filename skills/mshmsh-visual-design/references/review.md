# Review: the look score and the AI-look tells

A review finds things and offers them. It never fixes anything by itself. Every finding ends as a decision card (see `choices.md`).

## Contents
1. How a review runs
2. The look score (/20)
3. Severity
4. Visual load
5. The AI-look tells
6. The report and the questions
7. Brand, pack, illustration and graphic pieces

---

## 1. How a review runs

1. **Render first.** Export or render every piece at its real size and in every language, plus a phone thumbnail for posts and pack fronts. Judge the renders, not the source files: you will read your own intentions into them.
2. **Check.** `scripts/glyph_check.py --scan` if there are fonts, and `scripts/contrast.py` for any colour pair in doubt. For a print piece or post made in HTML, run `node scripts/tells.mjs <the HTML source>` (section 5).
3. **Look score** (section 2) and **visual load** (section 4), with the tells (section 5) and the checklist at the end of the matching file (section 7). A logo gets the look score too, and is never skipped for being "only a logo": score it from the logo tests (`identity.md` section 5), so hierarchy is whether it reads at 16 px and blurred, type is the wordmark and the Kurdish next to it, colour is one-colour, reversed and on the brand colour, layout is clear space and the lockups, and "specific" is the cover test and the competitor wall.
4. **Verify every finding before offering it.** Critiques have been wrong before. A defect on one piece of a series is usually in all of them, so when asked to check everything, check every piece, not a sample.
5. **Report, then ask** (section 6). Be bounded: one batched inspection, one round of picked fixes, one confirming capture. Don't loop on your own.
6. **Write it down in DESIGN.md.** Under `## Review`: the line `Look score: N/20` (or `Review skipped:` and the reason), what was fixed and what was left. Under `## Could not check`: what only a proof, the material or the client can show (print colour, the sign material, a scan in the shop). `python scripts/handoff.py review DESIGN.md` checks both are there; for a logo package, `handoff.py check` checks them too.

## 2. The look score (/20)

This skill judges how the work looks, so the critique scores the look. Five parts, 0 to 4 each. 4 means genuinely excellent; most real work lands between 10 and 16.

| # | Part | 0 | 4 | Look for |
|---|---|---|---|---|
| 1 | Hierarchy | everything competes | the main thing and the main action read first | one focal point per piece, a clear order of reading, 5 text sizes or fewer, the call to action seen without hunting |
| 2 | Type | defaults, mismatched | a deliberate pairing, set with care | the pairing and its reason, sizes on a scale, line length, line height, Kurdish and Arabic faces matched in size and weight to the Latin |
| 3 | Colour | random or default | a palette grown from the subject, used with purpose | contrast (4.5:1 for text), one accent used on purpose, neutrals chosen, both themes designed where there are two |
| 4 | Layout and spacing | crowded or uneven | a grid you can feel, even and calm | equal outer margins, consistent spacing steps, alignment, grouping that matches the content, no near-empty or overfull areas |
| 5 | Specific to this client | interchangeable | authored for this client | cover the logo: could a competitor use it as is? Real content and photos, no AI-look tells (section 5) |

**Bands:** 18 to 20 excellent · 14 to 17 good · 10 to 13 acceptable · 6 to 9 poor · 0 to 5 critical.

**Earlier reviews** gave a usability score out of 40. This skill no longer judges screens, so don't compare the look score with those numbers. Start a new series.

Alongside the number, give two plain verdicts:
- **Specific or interchangeable?** "Authored for this product, or could a competitor's logo sit on it?" Cover the logo and check.
- **What a stranger gets in 5 seconds:** what it is, who it's for, what to do next.

Things that cap the look, whatever the score (say them plainly): a 3+ line headline, unequal outer margins, near-empty areas, small grey text, placeholder or invented content, text in a platform's safe zone or across a fold, no visible action on a piece whose job is an action.

## 3. Severity

| Level | Meaning | When |
|---|---|---|
| P0 blocking | stops the task | now |
| P1 major | real difficulty, or a WCAG AA failure | before release |
| P2 minor | a workaround exists | next pass |
| P3 polish | no real user impact | if wanted |

Tie-break: "would someone contact support about this?" If yes, it's at least P1. Not everything can be P0.

## 4. Visual load

Judge how much the eye has to do on each piece:
- one focus per piece or panel, and the eye knows where to go next
- related things grouped, with space between the groups larger than inside them
- chunks of 4 or fewer before a visual break
- 4 or fewer equally loud elements competing for attention
- decoration never louder than the content

0 to 1 failures is a calm piece, 2 to 3 busy, 4+ crowded. Check it at the real sizes: a poster across the room, a post as a phone thumbnail, a pack at shelf distance, a card in the hand.

## 5. The AI-look tells

A tell is a default nobody chose, not a banned look. If the brand owns it (the client's purple, the client's Montserrat), it's a decision: mark the line `dx-ignore` and move on.

**Wave 1 (2023 to 2024):** violet/indigo primary, purple-to-blue gradients, gradient text, a glowing button-shaped call to action, a grey shadow under every box, three icons in rounded squares, emoji as icons, glassmorphism as decoration.
**Wave 2 (2025):** a tracked-caps eyebrow label above every heading, a pill badge over the headline ("New"), one headline word in italic serif or another colour, bento tiles everywhere, near-black with neon glow, a fake grey-bar chart as decoration.
**Wave 3 (2025 to 2026), the fix that became the look:** cream or beige ground with a high-contrast serif display and a terracotta/clay accent (Anthropic's own palette: #F4F1EA, #D97757); a serif display as the shortcut to "premium"; oversized italic serif headlines; "broadsheet cosplay" (hairlines, zero radius, dense newspaper columns); fake-editorial labels ("Field notes"); meta strings joined with middle dots; a "→" on every link.
**Structural tells:** everything centred, stacked in a column (more than 70% of text centred); one soft radius on everything; nine near-equal type sizes; 01/02/03 numbering on things that aren't a sequence; the big-number template (big number, small label, three stats); a template's default colours and Inter/Geist left untouched; stock illustrations; device mockups instead of the real product.
**Print and poster tells:** three or more identical panels or a row of equal cards (a template, with no hero); a solid shape with rounded ends and a few words (a web button on paper); a poster built like a web page (nav bar, hero, row of cards, footer); template chrome (a drop shadow under every box, a thin frame inside the trim, badges and ribbons nobody asked for); one layout repeated down a series. Run `node scripts/tells.mjs <the HTML source>` (add `--size=WxH` if the page has no `@page` size): it finds repeated boxes, button shapes and tight Kurdish lines, and says where (with `--brief` it also finds text the client never wrote, below). Read its findings as questions, not verdicts: if the repeat is a real list, or the shape is a stamp the client owns, say so and move on. It cannot judge a design, so a clean run is not a pass.
**Text the client never wrote:** chatbots add taglines and filler nobody asked for ("A day of music making and family fun", "Taste the magic"). The rule: **every line of text on a piece is either in the brief or on a "Text to check" list that the client sees.** Put the client's words (names, dates, prices, the lines they wrote) in a plain text file and run `node scripts/tells.mjs <the HTML source> --brief=<that file>`: it lists every line of visible text with a word the brief doesn't have, under "Text the brief doesn't have: check each line with the client". Numbers and the brief's own words don't count, and case and punctuation are ignored, in Kurdish and Arabic too. For each line it lists, ask the client, take it out, or put it on the "Text to check" list in DESIGN.md. For a series, run it on every piece. It reads the HTML source, so for a piece made another way, read every line of text yourself against the brief. Sources: designers' lists of what makes AI posters look machine-made (secondary: agency and blog pages, see the December 2026 research round).
**Copy tells:** elevate, unleash, unlock, supercharge, seamless, empower, effortless, reimagine, cutting-edge, world-class, "take your X to the next level", "not just X, it's Y", "Fast. Simple. Secure.", "Welcome to", "Learn more" / "Get started" as the only call to action, invented testimonials, user counts or ratings, and an em dash in every other sentence.
Wikipedia's editors, who clean AI text out of articles, add three habits to that list: importance claimed with no fact behind it ("plays a vital role"), sentences that trail off into an "-ing" phrase, and a tidy closing line that repeats the point. The fix is a fact (a number, a name, a date), not a different adjective.

**Removal is not enough.** A page stripped of tells with nothing added is "an empty page with good manners". Each removal needs a replacement option grown from the subject: the idea, scale, real content, real photos, a colour field.

## 6. The report and the questions

Write the report first, then ask. A structured question can hide text written alongside it, so the question comes last and every option carries its own explanation.

```
Review: <surface>, <date>
Look: 14/20 (good).
Specific or interchangeable: <one line>
5-second test: <what a stranger gets>
What's working: <2-3 items, with why>
Top issues:
  [P1] <what> / <why it matters> / <the render>
  [P2] ...
Not checked: <print colour, the material, the real platform's crop, ...>
```

Then the decision cards:
- **Priority first:** "Which should we tackle first?" with the top 2 to 4 issue groups as options.
- **One question per real design choice,** with 2 to 4 ways to fix it (sketch or before/after in the preview), plus "Keep as is".
- **Mechanical fixes** (a missing bleed, `…` instead of three dots, a Kurdish letter in a fallback font) as a multiSelect checklist, one fix per option.
- Record unticked or skipped findings under Declined in DESIGN.md, and never raise them again unless asked.
- After the picked fixes, capture again and give the new score next to the old ones: "12 → 15 → 17 /20".

## 7. Brand, pack, illustration and graphic pieces

The look score works for every piece. For these pieces, also walk the checklist at the end of the matching file (`identity.md` section 11, `packaging.md` section 13, `illustration.md` section 11, `graphic.md` section 10), look for these tells, and use the same severity levels (section 3) and report format (section 6):

- **Logos:** a generic object for the category (coffee bean, tooth, house roof, leaf, chef's hat, globe), a letter in a circle presented as a symbol, gradients or gloss in the master mark, three metaphors in one symbol, a mark that only works in colour, an invented "since" year, a Kurdish name set in a fallback font next to a crafted Latin wordmark.
- **Packs:** designed on a mockup and never checked on the dieline, the category default (every honey jar gets a bee and a hexagon on cream; every organic pack gets kraft and a green leaf), fake craft textures, claims without the plain product name, legal text in light grey or over a picture, a barcode squeezed into a corner, over a pattern or across a fold.
- **Illustration:** the corporate flat look (tiny heads, noodle limbs, purple people), untouched stock or library scenes, generated images with broken lettering or hands, two styles in one project.
- **Graphic pieces:** everything centred, five focal points, a stock photo under a gradient, text hidden behind the platform's own buttons, the same layout for every post in a series, three identical panels or a row of equal cards, a solid pill that reads as a web button, a poster built like a web page (nav bar, hero, cards), template chrome (section 5). A looked-at render is not enough here: run `tells.mjs` on the source too, because a repeated box feels normal to the person who built it.
