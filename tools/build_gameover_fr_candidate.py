"""Build the French death-menu correction on the verified merchant-fix V332."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from finalize_md_rom import md_checksum

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA256 = 'd9c479f42f478b37b1ed01467b7be17044413f12fdff5ced4740017e0074e8a4'
HOOK = 0x12a00
BEFORE = bytes.fromhex('4fefff7c48e73f3e')
ENTRY = 0x1e1000
LIMIT = 0x1e3000
FONT = 0xd45e8
FONT_BEFORE = bytes.fromhex('007cc6c0dec6c67a00386cc6c6fec6c600c6eefed6c6c6c600fe62607c6062fe007cc6c6c6c6c67c00c6c6c6c6c66c3800fcc6c6fcc6c6c6007cc6c0c0c0c67c00c6e6f6decec6c600fc303030303030003c18181818183c00c6c6c6c6c6c67c00fe6260786060f0')
NORMAL_FONT = 0x4d787
LETTERS = 'FINDUJECOTR'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--sdk-bin', required=True, type=Path)
    args = parser.parse_args()
    base = args.base.resolve().read_bytes()
    assert len(base) == 2097152 and hashlib.sha256(base).hexdigest() == BASE_SHA256, 'Expected exact merchant-fix candidate'
    assert base[HOOK:HOOK + len(BEFORE)] == BEFORE
    assert base[FONT:FONT+104] == FONT_BEFORE
    assert base[ENTRY:LIMIT] == b'\xff'*(LIMIT-ENTRY)
    assert base[0x5abd7:0x5abd7+18] == bytes.fromhex('fa18fc1cfa1afb18ff18fb1afa1cfc18fa1e')
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'validation') and not out.exists()
    out.mkdir(parents=True)
    sdk = args.sdk_bin.resolve()
    src = ROOT / 'megadrive/overlays'
    entry = out / 'entry.o'
    obj = out / 'render.o'
    elf = out / 'gameover.out'
    binary = out / 'gameover.bin'
    script = out / 'overlay.ld'
    script.write_text('ENTRY(gameover_selection_hook)\nSECTIONS { .text 0x1e1000 : { *entry.o(.text) *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment) *(.eh_frame*) *(.note*) } }\n', newline='\n')
    subprocess.run([str(sdk/'as.exe'), '-m68000', str(src/'gameover_fr_entry.s'), '-o', str(entry)], check=True)
    subprocess.run([str(sdk/'gcc.exe'), '-B'+str(sdk)+'/', '-m68000', '-Os', '-ffreestanding', '-fno-builtin', '-fno-common',
                    '-fomit-frame-pointer', '-fno-pic', '-fno-unwind-tables', '-c', str(src/'gameover_fr.c'), '-o', str(obj)], check=True)
    subprocess.run([str(sdk/'ld.exe'), '-T', str(script), '-o', str(elf), str(entry), str(obj)], check=True)
    subprocess.run([str(sdk/'objcopy.exe'), '-O', 'binary', str(elf), str(binary)], check=True)
    code = binary.read_bytes()
    assert 0 < len(code) <= LIMIT-ENTRY
    assert code[:2] == bytes.fromhex('40e7'), 'Entry must start with move.w sr,-(sp)'
    raw = bytearray(base)
    raw[HOOK:HOOK+len(BEFORE)] = bytes.fromhex('4ef9') + ENTRY.to_bytes(4,'big') + bytes.fromhex('4e71')
    raw[ENTRY:ENTRY+len(code)] = code
    # Reuse the game's existing normal letter glyphs, identical to the
    # source Spanish asset generator's construction for the special font.
    glyphs = b''.join(base[NORMAL_FONT+(ord(c)-65)*8:NORMAL_FONT+(ord(c)-64)*8] for c in LETTERS).ljust(104,b'\0')
    raw[FONT:FONT+104] = glyphs
    raw[0x18e:0x190] = md_checksum(raw).to_bytes(2,'big')
    allowed = set(range(HOOK,HOOK+len(BEFORE))) | set(range(ENTRY,ENTRY+len(code))) | set(range(FONT,FONT+104)) | {0x18e,0x18f}
    changed = {i for i,(old,new) in enumerate(zip(base,raw)) if old != new}
    assert changed <= allowed and len(raw)==len(base)
    assert raw[0x1b0:0x1bc] == base[0x1b0:0x1bc]
    (out/'candidate.bin').write_bytes(raw)
    report = dict(passed=True, base_sha256=BASE_SHA256, md_sha256=hashlib.sha256(raw).hexdigest(),
                  bytes=len(raw), checksum=f'{md_checksum(raw):04X}', changed_bytes=len(changed),
                  overlay_address=f'0x{ENTRY:06x}', overlay_bytes=len(code), sram_format_unchanged=True,
                  scope='French death-menu frame, glyphs and selection; merchant fix included, EN/ES use original path')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    print(json.dumps(report),flush=True)


if __name__ == '__main__':
    main()
