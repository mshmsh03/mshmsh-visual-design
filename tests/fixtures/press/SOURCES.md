# Press reference files for `tests/checks/press_fogra.py`

The check compares `cmyk.py`'s press model with two ICC profiles of real, measured offset presses. The profiles are **not in git**: their licence forbids redistribution. `py tests/fixtures/press/fetch.py` downloads them into this folder (git ignores `*.icc`). Without them the check skips and says so.

| File | What it is | Source address |
|---|---|---|
| `PSOcoated_v3.icc` | ECI PSO Coated v3, the profile for FOGRA51 (ISO 12647-2:2013 printing condition 1, premium coated) | https://www.eci.org/lib/exe/pso-coated_v3.zip (page: https://www.eci.org/doku.php?id=en:downloads) |
| `PSOuncoated_v3_FOGRA52.icc` | ECI PSO Uncoated v3 (FOGRA52, printing condition 5, wood-free uncoated) | https://www.eci.org/lib/exe/pso-uncoated_v3_fogra52.zip |

**Licence**, from the copyright tag inside both profiles (also on https://registry.color.org/profile-registry/PSOuncoated_v3_FOGRA52): "This profile is made available by ECI European Color Initiative (www.eci.org), with permission of Heidelberger Druckmaschinen AG (www.heidelberg.com), and may be used, embedded and exchanged without restriction. It may not be distributed, sold or altered without written permission of ECI European Color Initiative. Color Toolbox 17.0.0 - (c) Copyright 2015 Heidelberger Druckmaschinen AG. All Rights Reserved."

So: use it freely, but do not commit it or ship it in the skill. The check reads the profile's `A2B1` table (relative colorimetric, white is the paper) itself, in plain Python.

Fogra's own FOGRA51 and FOGRA52 measurement files (the patch data the profiles were built from) were not found at a free address, so the profiles stand in for them.

The numbers `cmyk.py` is built on are the public ISO 12647-2 aims, copied from the ICC registry: https://registry.color.org/printing-conditions/pc1 (coated) and https://registry.color.org/printing-conditions/pc5 (uncoated).
