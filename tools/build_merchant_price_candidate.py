"""Build the isolated merchant-price correction on a freshly rebuilt exact V332."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from finalize_md_rom import md_checksum

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA256 = '1969714be9341688c0dd446b8e973f6415f4bb8a1e7ffa3195326ef21ddb701b'
HOOK = 0x2ab48
BEFORE = bytes.fromhex('197c00180059')
ENTRY = 0x1f0300
LIMIT = 0x1f0400


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--sdk-bin', required=True, type=Path)
    args = parser.parse_args()
    base = args.base.resolve().read_bytes()
    assert len(base) == 2097152 and hashlib.sha256(base).hexdigest() == BASE_SHA256, 'Expected exact V332'
    assert base[HOOK:HOOK + len(BEFORE)] == BEFORE, 'Unexpected merchant hook instructions'
    assert base[ENTRY:LIMIT] == b'\xff' * (LIMIT - ENTRY), 'Reserved overlay space not empty'
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'validation') and not out.exists()
    out.mkdir(parents=True)
    sdk = args.sdk_bin.resolve()
    src = ROOT / 'megadrive/overlays/merchant_price_format.s'
    obj = out / 'price.o'
    elf = out / 'price.out'
    binary = out / 'price.bin'
    subprocess.run([str(sdk / 'as.exe'), '-m68000', str(src), '-o', str(obj)], check=True)
    subprocess.run([str(sdk / 'ld.exe'), '-Ttext=0x1f0300', '-e', 'merchant_price_format',
                    '-o', str(elf), str(obj)], check=True)
    subprocess.run([str(sdk / 'objcopy.exe'), '-O', 'binary', str(elf), str(binary)], check=True)
    code = binary.read_bytes()
    assert 0 < len(code) <= LIMIT - ENTRY
    after = bytes.fromhex('4eb9') + ENTRY.to_bytes(4, 'big')
    raw = bytearray(base)
    raw[HOOK:HOOK + len(BEFORE)] = after
    raw[ENTRY:ENTRY + len(code)] = code
    raw[0x18e:0x190] = md_checksum(raw).to_bytes(2, 'big')
    allowed = set(range(HOOK, HOOK + len(BEFORE))) | set(range(ENTRY, ENTRY + len(code))) | {0x18e, 0x18f}
    changed = {i for i, (old, new) in enumerate(zip(base, raw)) if old != new}
    assert changed <= allowed and len(raw) == len(base)
    assert raw[0x1b0:0x1bc] == base[0x1b0:0x1bc], 'SRAM header changed'
    target = out / 'candidate.bin'
    target.write_bytes(raw)
    report = dict(passed=True, base_sha256=BASE_SHA256, md_sha256=hashlib.sha256(raw).hexdigest(),
                  bytes=len(raw), checksum=f'{md_checksum(raw):04X}', changed_bytes=len(changed),
                  hook_address=f'0x{HOOK:06x}', before=BEFORE.hex(), after=after.hex(),
                  overlay_address=f'0x{ENTRY:06x}', overlay_bytes=len(code), sram_format_unchanged=True,
                  scope='merchant price cells only; fixed-width HUD and transaction code retain original bytes',
                  runtime_validation_required=True)
    (out / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n', newline='\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
