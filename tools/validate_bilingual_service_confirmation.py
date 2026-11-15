"""Exercise the real save-service confirmation routine in a clearly separated UI-fixture ROM."""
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
    # game button calls the actual save service, including its font setup and common confirmation.
    # It does not bypass that routine or inject its resulting font/tilemap.
    text='''.text
.global fixture_inventory
fixture_inventory:
 movem.l %d0-%d7/%a0-%a6,-(%sp)
 jsr 0x2a1b2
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
            presses.extend([(4000,4004,0),(5100,5104,5),(5200,5204,4),(5300,5304,8),(5500,5504,0),(5700,5704,8)]);seen=False

            def observe(f,r):
                nonlocal seen
                if f not in [5000,5150,5250,5400]:return
                sms=bytes(r[(0x8b1c+i)^1]for i in range(16384))
                w=lambda n:int.from_bytes(r[n:n+2],'little')
                if f==5400:
                    assert w(0xde5a)==2,(region,lang,f,'Yes not accepted',w(0xde5a))
                    return
                first='YES' if lang=='en' else 'SI ' if lang=='es' else 'OUI';second='NON' if lang=='fr' else 'NO '
                charset=bytes(range(65,91))+b'&.,?!_'+b'^'*30+b'0123456789'+b'^'*4+b'- '
                for at,text in [(0x3c36,first),(0x3c76,second)]:
                    # NO's trailing cell keeps the empty frame tile, not a text space.
                    for i,c in enumerate(text.encode()):
                        if c==32:continue
                        assert sms[at+i*2:at+i*2+2]==bytes([0xb0+charset.index(c),8]),(region,lang,f,text,i,sms[at:at+6].hex())
                yes=0 if f==5150 else 1
                assert w(0xe496)==yes,(region,lang,f,'selection')
                assert sms[0x3c34:0x3c36]==(bytes.fromhex('8219') if yes else bytes.fromhex('ff18'))
                seen=True

            folder=out/(region+'-'+lang);run(testrom,5900,folder,{5000,5150,5250,5400},presses,skip_intro=False,ram_observer=observe,
                core_options={'genesis_plus_gx_region_detect':'pal'if region=='pal'else'auto'})
            assert seen
            results.append(dict(passed=True,region=region,language=lang,save_service_words_checked=True,no_then_yes_navigation=True,yes_accepted=True))
    result=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),fixture_rom_sha256=hashlib.sha256(fixture).hexdigest(),cases=results,
                scope='UI fixture ROM calls the actual save service from the inventory action. Original font setup, shared confirmation, Down/Up selection and Yes acceptance execute normally. Not a natural walk to the NPC; no RAM font or tilemap injection.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
