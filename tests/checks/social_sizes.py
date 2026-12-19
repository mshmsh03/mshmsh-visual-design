"""catalogs.md section 6: social sizes and safe zones from the December 2026 research, each number with its
source address, platform pages first, secondary sources and press reports marked."""
import re


def run(ctx):
    cat = (ctx.sd / "references" / "catalogs.md").read_text(encoding="utf-8")
    m = re.search(r"^## 6\. [^\n]*\n(.*?)(?=^## |\Z)", cat, re.S | re.M)
    sec = m.group(1) if m else ""
    low = sec.lower()
    ctx.step("catalogs.md has a section 6 on social sizes and safe zones, listed in its contents",
             bool(m) and "social" in cat.split("---")[0].lower().split("## contents")[-1], "no '## 6.' heading")

    def has(label, *needles, anywhere=None):
        ok = all(n in sec for n in needles)
        ctx.step(label, ok, "missing: " + ", ".join(n for n in needles if n not in sec))

    has("YouTube thumbnail: 3840 x 2160 for videos, 2160 x 3840 for Shorts, 640 px minimum, with YouTube's help page",
        "3840 x 2160", "2160 x 3840", "640", "support.google.com/youtube/answer/72431")
    has("Reels ad: 1440 x 2560 and keep 14% top, 35% bottom and 6% sides clear, with Meta's ads guide page",
        "1440 x 2560", "14%", "35%", "6%", "facebook.com/business/ads-guide/update/image/instagram-reels")
    has("Stories ad: 1080 x 1920 with 14% (250 px) at the top and bottom, with Meta's help page marked secondary",
        "1080 x 1920", "250 px", "facebook.com/business/help/2222978001316177")
    ctx.step("Stories and Reels are separate rows: Stories carry no 35% bottom rule and Reels do",
             bool(re.search(r"\|\s*Stories[^\n]*250 px", sec)) and bool(re.search(r"\|\s*Reels[^\n]*35%", sec)) and
             not re.search(r"\|\s*Stories[^\n]*35%", sec), sec[:400])
    ctx.step("it says which figures are for ads, and that no organic source was found",
             "ad" in low and "organic" in low and "no organic" in low)
    has("LinkedIn: 1200 x 627 (the page says 628), 1200 x 1200, 720 x 900, 5 MB, with LinkedIn's help page",
        "1200 x 627", "628", "1200 x 1200", "720 x 900", "5 MB", "linkedin.com/help/lms/answer/a426534")
    has("X: 1200 x 1200, 1200 x 628, 5 MB, with the X Business page",
        "1200 x 628", "1200 x 1200", "5 MB", "business.x.com/en/help/campaign-setup/creative-ad-specifications")
    has("Instagram: 1080 px wide, ratios 1.91:1 to 4:5 keep their resolution, JPEG 8 MB sRGB, with Instagram's and Meta's pages",
        "1080", "1.91:1", "4:5", "8 MB", "sRGB", "help.instagram.com/1631821640426723",
        "developers.facebook.com/documentation/instagram-platform")
    has("Instagram profile grid 3:4: a centred 1012 px area of a 1080 x 1350 post, with the PetaPixel report",
        "3:4", "1012", "petapixel.com/2025/01/23/instagram-swaps-square-profile-grids-for-rectangles")
    ctx.step("the 3:4 grid is marked as press-reported only, with no Instagram help page, and tells the designer to check the live profile",
             "press" in low and "no instagram help page" in low and "check" in low and "live profile" in low)
    has("TikTok: 540 x 960 minimum, the safe zone is not a fixed number, and TikTok publishes template files with an Arabic (RTL) version",
        "540 x 960", "RTL", "ads.tiktok.com/help/article/tiktok-auction-in-feed-ads")
    ctx.step("WhatsApp Status: 1080 x 1920 as a convention, no official source, check in the app",
             "whatsapp" in low and "1080 x 1920" in sec and "no official" in low and "convention" in low and "in the app" in low)
    ctx.step("it says sRGB is the only space the platforms promise to keep, and that Instagram turns PNG into JPEG (secondary)",
             "srgb" in low and "png" in low and "jpeg" in low)
    ctx.step("it says no platform publishes a word limit, so 'about 20 words' is the skill's own rule",
             "word limit" in low and "20 words" in low and "own rule" in low)

    rows = [ln for ln in sec.splitlines() if ln.startswith("|") and not ln.startswith("|---") and not ln.startswith("| Placement")]
    bare = [ln[:60] for ln in rows if "http" not in ln and "no source" not in ln.lower()]
    ctx.step(f"every one of the {len(rows)} table rows carries a source address (or says plainly that there is none)",
             len(rows) >= 10 and not bare, "\n".join(bare))
    ctx.step("secondary sources are marked as such", sec.lower().count("secondary") >= 4)

    # the numbers the research found out of date must not appear in this file
    ctx.step("old numbers are gone: no 1280 x 720 thumbnail and no '20%' bottom rule for stories",
             not re.search(r"1280\s*x\s*720", cat) and "bottom ~20%" not in cat and "20% (stories)" not in cat)
    ctx.step("the section names its date and says platforms change", "december 2026" in low and "change" in low)

    # graphic.md section 4 must agree with catalogs.md section 6 and point there for the sources
    gr = (ctx.sd / "references" / "graphic.md").read_text(encoding="utf-8")
    g4 = re.search(r"^## 4\. [^\n]*\n(.*?)(?=^## |\Z)", gr, re.S | re.M)
    g4 = g4.group(1) if g4 else ""
    ctx.step("graphic.md section 4 points to catalogs.md section 6 for each platform's numbers and source",
             "catalogs.md` section 6" in g4, g4[:300])
    ctx.step("graphic.md section 4 has no old numbers: no 'bottom ~20%' for stories, and the YouTube thumbnail is 3840 x 2160",
             "bottom ~20%" not in g4 and "3840 x 2160" in g4 and not re.search(r"\|\s*YouTube thumbnail\s*\|\s*1280 x 720\s*\|", g4), g4[:600])
    ctx.step("graphic.md section 4 calls the 3:4 profile grid press-reported, to check on the live profile",
             "press" in g4.lower() and "live profile" in g4.lower(), g4[:600])
