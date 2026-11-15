"""Exercise the real confirmation routine in a clearly separated UI-fixture ROM."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from run_core import ROOT,run
from finalize_md_rom import md_checksum


def main():
    p=argparse.ArgumentParser();p.add_argument('--rom',required=True);p.add_argument('--out',required=True);p.add_argument('--sdk-bin',type=Path);a=p.parse_args()
    rom=ROOT/a.rom;out=ROOT/a.out;out.mkdir();sdk=(a.sdk_bin or ROOT/'../../work/sgdk/bin').resolve();raw=rom.read_bytes()
    # The fixture substitutes only the inventory action. Pressing its normal
    # game button calls the actual minigame confirmation with relative=FALSE.
    # It does not bypass that routine or inject its resulting font/tilemap.
    text='''.text
.global fixture_inventory
fixture_inventory:
 movem.l %d0-%d7/%a0-%a6,-(%sp)
 clr.l -(%sp)
 jsr 0x2c662
 addq.l #4,%sp
 move.w #12,0xff074c
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rts
'''
    (out/'fixture.s').write_text(text,newline='\n')
    subprocess.run([str(sdk/'as.exe'),'-m68000',str(out/'fixture.s'),'-o',str(out/'fixture.o')],check=True)
    subprocess.run([str(sdk/'ld.exe'),'-Ttext=0x1e0000','-e','fixture_inventory',str(out/'fixture.o'),'-o',str(out/'fixture.out')],check=True)
    subprocess.run([str(sdk/'objcopy.exe'),'-O','binary',str(out/'fixture.out'),str(out/'fixture.bin')],check=True)
    code=(out/'fixture.bin').read_bytes();fixture=bytearray(raw);assert fixture[0x1e0000:0x1e0000+len(code)]==bytes([255])*len(code)
    fixture[0x1e0000:0x1e0000+len(code)]=code;fixture[0x1dda8:0x1ddae]=bytes.fromhex('4ef9001e0000');fixture[0x18e:0x190]=md_checksum(fixture).to_bytes(2,'big')
    testrom=out/'ui-fixture.bin';testrom.write_bytes(fixture);results=[]
    for region,off in [('ntsc',489),('pal',491)]:
        for lang in ['fr','en','es']:
            presses=[(500,505,8)]+([(400,405,5)]if lang=='en'else[(400,405,5),(450,455,5)]if lang=='es'else[])
            for row in csv.DictReader((ROOT/f'testkit/routes/md_{region}.csv').open()):
                lo,hi,mask=(int(row[k])for k in ['start','end','mask'])
                if lo>2800:break
                presses.extend((lo+off,min(hi,2800)+off,b)for b in range(16)if mask&(1<<b))
            presses.extend([(4000,4004,0),(4300,4304,8)]);seen=False

            def observe(f,r):
                nonlocal seen
                if f!=4100:return
                sms=bytes(r[(0x8b1c+i)^1]for i in range(16384));source=(ROOT/('input/english.sms'if lang=='en'else'input/original.sms')).read_bytes()
                expected=source[0x614e:0x615a] if lang!='es' else bytes.fromhex('cb18cc18ff18cd18ce18ff18')
                assert sms[0x3c36:0x3c3c]==expected[:6],(region,lang,'game',int.from_bytes(r[0x74c:0x74e],'little'),'helper',int.from_bytes(r[0xe4cc:0xe4ce],'little'),sms[0x3c36:0x3c3c].hex())
                assert sms[0x3c76:0x3c7c]==expected[6:]
                if lang=='en':
                    assert int.from_bytes(r[0xe4cc:0xe4ce],'little')==1
                    for y,bits in enumerate(source[0xc7c6+14*8:0xc7c6+15*8]):
                        assert sms[207*32+y*4:207*32+y*4+4]==bytes([255,bits,0,0])
                seen=True

            folder=out/(region+'-'+lang);run(testrom,4500,folder,{4100},presses,skip_intro=False,ram_observer=observe,
                core_options={'genesis_plus_gx_region_detect':'pal'if region=='pal'else'auto'})
            assert seen
            results.append(dict(passed=True,region=region,language=lang,official_confirmation_words=lang!='es',translated_spanish_words=lang=='es',fifth_english_glyph_checked=lang=='en'))
    result=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),fixture_rom_sha256=hashlib.sha256(fixture).hexdigest(),cases=results,
                scope='Explicit UI fixture: inventory action temporarily calls the actual existing minigame confirmation. Native language dispatch, words and fifth English glyph are executed and read back; no RAM font injection. This fixture ROM is not published as the playable game and is not a natural minigame-access or gameplay-completion proof.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
