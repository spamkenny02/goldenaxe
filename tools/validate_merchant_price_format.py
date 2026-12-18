"""Run the actual native merchant menu in separate, instrumented UI-fixture ROMs.

The test-only inventory entry calls the real merchant with a selected town
and 100 units of test gold. No price tiles or resulting inventory values are
injected. This is a component test, not a natural route to the NPC.
"""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from finalize_md_rom import md_checksum
from run_core import ROOT, run

SMS_VRAM = 0x8b1c
INVENTORY_HOOK = 0x1dda8
FIXTURE = 0x1e0000
EXPECTED_HOOK = bytes.fromhex('4feffff448e7')
SHOPS = {
    'potion': (52, 1, [40]),
    'goods': (249, 0, [250, 30, 110]),
    'magic': (35, 2, [20, 30, 50]),
}


def cpu_byte(raw, addr):
    return raw[addr ^ 1]


def cpu_word(raw, addr):
    return raw[addr] | (raw[addr + 1] << 8)


def make_fixture(base, town, sdk, folder):
    folder.mkdir(parents=True)
    asm = folder / 'fixture.s'
    asm.write_text(f'''.text
.global fixture_inventory
fixture_inventory:
    movem.l %d0-%d7/%a0-%a6,-(%sp)
    move.w #{town},0xff0052
    move.w #100,0xffda0e
    move.b #0,0xff2b3c
    jsr 0x2a87a
    move.w #12,0xff074c
    movem.l (%sp)+,%d0-%d7/%a0-%a6
    rts
''', newline='\n')
    obj = folder / 'fixture.o'
    elf = folder / 'fixture.out'
    code = folder / 'fixture.bin'
    subprocess.run([str(sdk / 'as.exe'), '-m68000', str(asm), '-o', str(obj)], check=True)
    subprocess.run([str(sdk / 'ld.exe'), '-Ttext=0x1e0000', '-e', 'fixture_inventory', str(obj), '-o', str(elf)], check=True)
    subprocess.run([str(sdk / 'objcopy.exe'), '-O', 'binary', str(elf), str(code)], check=True)
    payload = code.read_bytes()
    raw = bytearray(base)
    assert raw[INVENTORY_HOOK:INVENTORY_HOOK + 6] == EXPECTED_HOOK
    assert raw[FIXTURE:FIXTURE + len(payload)] == b'\xff' * len(payload)
    raw[INVENTORY_HOOK:INVENTORY_HOOK + 6] = bytes.fromhex('4ef9001e0000')
    raw[FIXTURE:FIXTURE + len(payload)] = payload
    raw[0x18e:0x190] = md_checksum(raw).to_bytes(2, 'big')
    rom = folder / 'ui-fixture.bin'
    rom.write_bytes(raw)
    return rom


def expected_digits(price, fixed):
    word = str(price).rjust(3) if fixed else f'{price:03d}'
    return bytes(b for char in word for b in (0xff if char == ' ' else 0xf0 + int(char), 0x18))


def case(base, fixed, region, lang, shop, folder, sdk, purchase=False):
    town, mode, prices = SHOPS[shop]
    rom = make_fixture(base, town, sdk, folder)
    offset = 489 if region == 'ntsc' else 491
    presses = [(500, 505, 8)]
    if lang in ('en', 'es'):
        presses.append((400, 405, 5))
    if lang == 'es':
        presses.append((450, 455, 5))
    with (ROOT / f'testkit/routes/md_{region}.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            lo, hi, mask = (int(row[k]) for k in ('start', 'end', 'mask'))
            if lo > 2800:
                break
            presses.extend((lo + offset, min(hi, 2800) + offset, bit)
                           for bit in range(16) if mask & (1 << bit))
    presses.append((4000, 4004, 0))
    captures = set()
    seen_frame = None
    last_frame = 0
    stable = 0
    purchase_done = False
    hud_verified = False
    last = {}

    def read(raw, at, size):
        return bytes(cpu_byte(raw, SMS_VRAM + at + i) for i in range(size))

    def observe(frame, raw):
        nonlocal seen_frame, last_frame, stable, purchase_done, hud_verified, last
        last_frame = frame
        if frame < 3950:
            return
        phase = cpu_word(raw, 0xe492)
        game = cpu_word(raw, 0x074c)
        actual_mode = cpu_word(raw, 0xe494)
        gold = cpu_word(raw, 0xda0e)
        item = cpu_byte(raw, 0x2b3c)
        rows = [read(raw, 0x38b4 + i * 0xc0, 8) for i in range(len(prices))]
        last = dict(frame=frame, game=game, phase=phase, mode=actual_mode, gold=gold,
                    item=item, price_rows=[r.hex() for r in rows], hud=read(raw, 0x3dd0, 6).hex())
        if seen_frame is not None:
            if purchase and gold == 60 and read(raw, 0x3dd0, 6) == expected_digits(60, False):
                hud_verified = True
            if purchase and gold == 60 and item == 1:
                purchase_done = True
            return
        # The suffix is written last for every offer, so wait for all rows
        # and a few stable frames beyond initial panel construction.
        ready = game == 22 and phase == 1 and actual_mode == mode and all(
            0xb0 <= r[6] <= 0xc9 and r[7] == 8 for r in rows)
        stable = stable + 1 if ready else 0
        if stable < 4:
            return
        for price, row in zip(prices, rows):
            assert row[:6] == expected_digits(price, fixed), (region, lang, shop, price, row.hex())
            if lang == 'fr':
                assert row[6:] == bytes.fromhex('b208'), ('French currency changed', row.hex())
        assert gold == 100 and item == 0, ('Menu display modified gold or item', last)
        seen_frame = frame
        captures.add(frame + 1)
        print(json.dumps(dict(region=region, language=lang, shop=shop,
                              fixed=fixed, prices=[str(p) if fixed else f'{p:03d}' for p in prices],
                              price_tiles=[r.hex() for r in rows], frame=frame)), flush=True)

    def controller(frame):
        if purchase and seen_frame is not None and seen_frame + 15 <= frame <= seen_frame + 20:
            return [8]
        return []

    def done():
        return (seen_frame is not None and last_frame >= seen_frame + 2 and
                (not purchase or (purchase_done and hud_verified)))

    run(rom, 6400, folder / 'run', captures, presses,
        core=ROOT / 'testkit/runtime/genesis_plus_gx_libretro.dll',
        skip_intro=False, ram_observer=observe, input_provider=controller, stop_when=done,
        core_options={'genesis_plus_gx_region_detect': 'pal' if region == 'pal' else 'auto'})
    assert done(), ('Merchant scenario incomplete', region, lang, shop, fixed, last)
    return dict(passed=True, region=region, language=lang, shop=shop, fixed=fixed,
                prices=prices, screen_frame=seen_frame + 1, purchase_verified=purchase_done,
                fixed_width_gold_hud_verified=hud_verified)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--base', required=True, type=Path)
    p.add_argument('--rom', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--sdk-bin', required=True, type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(ROOT / 'validation') and not out.exists()
    out.mkdir(parents=True)
    base, fixed = a.base.read_bytes(), a.rom.read_bytes()
    results = []
    # Negative control: demonstrate the original zero before the correction.
    results.append(case(base, False, 'ntsc', 'fr', 'potion', out / 'reference-fr-ntsc-potion', a.sdk_bin))
    # All three merchant types, both video regions, all supported languages
    # for the reported golden-apple case; a real purchase also verifies 100-40=60.
    for region in ('ntsc', 'pal'):
        for shop in SHOPS:
            results.append(case(fixed, True, region, 'fr', shop, out / f'fixed-fr-{region}-{shop}',
                                a.sdk_bin, purchase=region == 'ntsc' and shop == 'potion'))
        for lang in ('en', 'es'):
            results.append(case(fixed, True, region, lang, 'potion', out / f'fixed-{lang}-{region}-potion', a.sdk_bin))
    report = dict(passed=True, cases=results, base_sha256=hashlib.sha256(base).hexdigest(),
                  candidate_sha256=hashlib.sha256(fixed).hexdigest(),
                  scope='Actual native merchant menu from test-only inventory entry, not a natural NPC route')
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', newline='\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
