# Merchant price display fix (V332 candidate)

The shared three-digit number renderer is also used for the hero's gold HUD.
The V332 merchant panel incorrectly displays leading zeroes, e.g. 040C.
The correction is a native overlay at 0x1f0300 with a verified hook at 0x2ab48,
after the three digits and before the currency suffix in all merchant modes.
It changes only leading zero glyphs into blank tiles, leaving the units digit,
currency alignment, prices, purchases, HUD, SRAM and existing code layout intact.

The historical V332 build remains hash-checked and untouched. To build the
candidate on Windows with the pinned SGDK:

```powershell
.\BUILD_BILINGUAL.ps1 -Sgdk C:/dev/sgdk
python tools/build_merchant_price_candidate.py --base dist/gaw-megadrive-v0332.bin --out validation/price-fix-build --sdk-bin C:/dev/sgdk/bin
python -m pip install -r testkit/requirements.txt
python tools/validate_merchant_price_format.py --base dist/gaw-megadrive-v0332.bin --rom validation/price-fix-build/candidate.bin --out validation/price-fix-tests --sdk-bin C:/dev/sgdk/bin
```

The candidate ROM is created under validation only; this does not change the
published V332 or its hashes. The UI test fixtures call the real merchant menu
with a chosen town and test funds, not injected price graphics. They are separate
from the actual candidate and do not claim a natural campaign replay.
