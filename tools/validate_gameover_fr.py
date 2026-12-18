"""Exercise the actual V332 death menu in native emulator fixtures.
No natural death is simulated: inventory calls the real death menu.
"""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from finalize_md_rom import md_checksum
from run_core import ROOT, run

LETTERS = 'FINDUJECOTR'
FRAME = bytes.fromhex('fa18fc1cfa1afb18ff18fb1afa1cfc18fa1e')
BLANK = bytes.fromhex('ff18')
CURSOR = bytes.fromhex('8219')
FRAMES = (4300, 4450, 4550)


def fixture(raw, sdk, folder):
    folder.mkdir(parents=True)
    source = folder/'entry.s'
    source.write_text('''.text
.global entry
entry:
    movem.l %d0-%d7/%a0-%a6,-(%sp)
    clr.w 0xffe4ce
    jsr 0x12cbe
    move.b %d0,0xffe4cf
    move.b #123,0xffe4ce
    move.w #12,0xff074c
    movem.l (%sp)+,%d0-%d7/%a0-%a6
    rts
''', newline='\n')
    obj, elf, payload = (folder/n for n in ('entry.o','entry.out','entry.bin'))
    subprocess.run([str(sdk/'as.exe'),'-m68000',str(source),'-o',str(obj)],check=True)
    subprocess.run([str(sdk/'ld.exe'),'-Ttext=0x1e0000','-e','entry',str(obj),'-o',str(elf)],check=True)
    subprocess.run([str(sdk/'objcopy.exe'),'-O','binary',str(elf),str(payload)],check=True)
    code=payload.read_bytes()
    b=bytearray(raw)
    assert b[0x1dda8:0x1ddae]==bytes.fromhex('4feffff448e7')
    assert b[0x1e0000:0x1e0000+len(code)]==b'\xff'*len(code)
    b[0x1e0000:0x1e0000+len(code)]=code
    b[0x1dda8:0x1ddae]=bytes.fromhex('4ef9001e0000')
    b[0x18e:0x190]=md_checksum(b).to_bytes(2,'big')
    rom=folder/'fixture.bin'
    rom.write_bytes(b)
    return rom


def controls(region,lang,confirm):
    off=489 if region=='ntsc' else 491
    presses=[(500,505,8),(4000,4004,0),(4400,4404,5),(4500,4504,4)]
    if lang in ('en','es'): presses.append((400,405,5))
    if lang=='es': presses.append((450,455,5))
    if confirm is not None:
        if not confirm: presses.append((4600,4604,5))
        presses.append((4700,4704,8))
    with (ROOT/f'testkit/routes/md_{region}.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            lo,hi,mask=(int(row[k]) for k in ('start','end','mask'))
            if lo>2800: break
            presses.extend((lo+off,min(hi,2800)+off,k) for k in range(16) if mask&(1<<k))
    return presses


def encode(s,letters=LETTERS):
    return b''.join(BLANK if c==' ' else bytes([0xb0+letters.index(c),0x19]) for c in s)


def read(r,at,n):
    return bytes(r[(at+i)^1] for i in range(n))


def case(raw, sdk, folder, region, lang, fixed, confirm=None):
    rom=fixture(raw,sdk,folder)
    seen={}
    result=None
    def observe(f,r):
        nonlocal result
        if f in FRAMES:
            assert r[0xe4c8^1]==('fr','en','es').index(lang),(lang,f,r[0xe4c8^1])
            sms=read(r,0x8b1c,16384)
            width,left=(13,10) if fixed and lang=='fr' else (11,11)
            rows=[sms[0x3800+(7+y)*64+left*2:0x3800+(7+y)*64+(left+width)*2] for y in range(6)]
            for y,row in enumerate(rows):
                for x in range(width):
                    tile=row[x*2:x*2+2]
                    if y in (0,5) or x in (0,width-1):
                        kind=(0 if y==0 else 6 if y==5 else 3)+(0 if x==0 else 2 if x==width-1 else 1)
                        assert tile==FRAME[kind*2:kind*2+2],(lang,region,f,x,y,tile.hex())
                    # The exact same tile word must be in the MD plane-A shadow.
                    w=int.from_bytes(tile,'little')
                    md=16+(w&511)+(0x8000 if w&0x1000 else 0)+(0x2000 if w&0x0800 else 0)+((w&0x0600)<<2)
                    at=0x451a+2*((7+y)*32+left+x)
                    assert int.from_bytes(r[at:at+2],'little')==md,(lang,region,f,x,y,tile.hex(),r[at:at+2].hex())
            active=f!=4450
            assert sms[0x3a98:0x3a9a]==(CURSOR if active else BLANK),(lang,region,f,'continue cursor')
            assert sms[0x3ad8:0x3ada]==(BLANK if active else CURSOR),(lang,region,f,'end cursor')
            if lang=='fr' and fixed:
                for at,s in [(0x3a18,'FIN DU JEU'),(0x3a9a,'CONTINUER'),(0x3ada,'FIN')]:
                    assert sms[at:at+2*len(s)]==encode(s),(lang,region,f,s,sms[at:at+2*len(s)].hex())
            elif lang=='es':
                for at,s in [(0x3a18,'FIN JUEGO'),(0x3a9a,'CONTINUA'),(0x3ada,'FIN')]:
                    assert sms[at:at+2*len(s)]==encode(s,'FINJUEGOCTUA'),(lang,region,f,s)
            seen[f]=[row.hex() for row in rows]
        if f>=4700 and confirm is not None and r[0xe4ce^1]==123:
            result=r[0xe4cf^1]
    run(rom,4800 if confirm is not None else 4570,folder/'run',set(FRAMES),controls(region,lang,confirm),
        core=ROOT/'testkit/runtime/genesis_plus_gx_libretro.dll',skip_intro=False,ram_observer=observe,
        core_options={'genesis_plus_gx_region_detect':'pal' if region=='pal' else 'auto'})
    assert len(seen)==len(FRAMES),(region,lang,'missing frame')
    # The libretro capture contains physical VRAM, not just the SMS/MD
    # software tilemap. Independently check every rendered panel word.
    width,left=(13,10) if fixed and lang=='fr' else (11,11)
    for f in FRAMES:
        capture=folder/'run'
        ram=(capture/f'ram_{f:05d}.bin').read_bytes()
        vram=(capture/f'vram_{f:05d}.bin').read_bytes()
        plane_a=int.from_bytes(ram[0x4508:0x450a],'little')
        plane_b=int.from_bytes(ram[0x450e:0x4510],'little')
        shift=int.from_bytes(ram[0x4510:0x4512],'little')
        expected=[]
        bg_expected=[]
        for y in range(6):
            offset=2*(((9+y)<<shift)+left)
            for x in range(width):
                md_at=0x451a+2*((7+y)*32+left+x)
                md=int.from_bytes(ram[md_at:md_at+2],'little')
                v=vram[plane_a+offset+2*x:plane_a+offset+2*x+2]
                expected.append((v,md))
                bg=vram[plane_b+offset+2*x:plane_b+offset+2*x+2]
                bg_expected.append((bg,0x6001))
        assert any(all(v==word.to_bytes(2,order) for v,word in expected+bg_expected)
                   for order in ('little','big')),(lang,region,f,'physical VRAM mismatch',expected[:5],bg_expected[:5])
    if confirm is not None: assert result==int(confirm),(region,lang,'confirm result',result)
    print(json.dumps(dict(region=region,language=lang,fixed=fixed,width=13 if fixed and lang=='fr' else 11,
                          selection_confirmed=result,frames=list(seen))),flush=True)
    return seen


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',required=True,type=Path)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--sdk-bin',required=True,type=Path)
    a=p.parse_args()
    base=a.base.resolve().read_bytes(); raw=a.rom.resolve().read_bytes()
    out=a.out.resolve();out.mkdir(parents=True)
    sdk=a.sdk_bin.resolve()
    cases=[]
    for region in ('ntsc','pal'):
        case(raw,sdk,out/f'fr-{region}',region,'fr',True,confirm=region=='ntsc')
        cases.append(dict(region=region,language='fr',frame_width=13,strings=['FIN DU JEU','CONTINUER','FIN'],
                          cursor_up_down=True,confirm='continue' if region=='ntsc' else 'end'))
        for lang in ('en','es'):
            expected=case(base,sdk,out/f'{lang}-{region}-reference',region,lang,False)
            actual=case(raw,sdk,out/f'{lang}-{region}-candidate',region,lang,True)
            assert actual==expected,(region,lang,'localized frame differs from reference')
            cases.append(dict(region=region,language=lang,unchanged=True,frame_width=11,cursor_up_down=True))
    report=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),cases=cases,
                scope='Native death menu invoked by test-only inventory fixture; SMS, MD shadow, and physical VRAM tile words checked, cursor and confirmation tested. Not a natural death or hardware validation.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
