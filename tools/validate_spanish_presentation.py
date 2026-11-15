"""Actual Spanish intro and inventory controls from boot, without state fixtures."""
import argparse
import csv
import hashlib
import json
from run_core import ROOT,run
from generate_spanish_assets import read_arrays


def main():
    p=argparse.ArgumentParser();p.add_argument('--rom',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    rom=ROOT/a.rom;out=ROOT/a.out;out.mkdir();cases=[];charset=bytes(read_arrays()['inventory_charset'][1])
    prefix=[(400,405,5),(450,455,5),(500,505,8)]
    for region,off in [('ntsc',489),('pal',491)]:
        seen=[]
        def intro(f,r):
            assert int.from_bytes(r[0x2d12:0x2d14],'little')==0
            if f not in [1400,3400,5600]:return
            sms=bytes(r[(0x8b1c+i)^1] for i in range(16384));text=''
            for i in range(0x3800,0x3e00,2):text+=chr(sms[i]) if sms[i+1]==9 and 32<=sms[i]<=90 else ' '
            expected={1400:'ANCIANOS',3400:'CRISTALES',5600:'DOMINIO'}[f]
            assert expected in text,(region,f,text);seen.append(f)
        run(rom,6000,out/('intro-'+region),{1400,3400,5600},prefix,skip_intro=False,ram_observer=intro,
            core_options={'genesis_plus_gx_region_detect':'pal' if region=='pal' else 'auto'})
        assert len(seen)==3;cases.append(dict(region=region,intro_spanish_words_seen=seen))
        presses=list(prefix)+[(4000,4004,0)]
        for row in csv.DictReader((ROOT/f'testkit/routes/md_{region}.csv').open()):
            lo,hi,mask=(int(row[k]) for k in ['start','end','mask'])
            if lo>2800:break
            presses.extend((lo+off,min(hi,2800)+off,k) for k in range(16) if mask&(1<<k))
        checked=False
        def inventory(f,r):
            nonlocal checked
            assert int.from_bytes(r[0x2d12:0x2d14],'little')==0
            if f!=4100:return
            assert int.from_bytes(r[0x74c:0x74e],'little')==16
            sms=bytes(r[(0x8b1c+i)^1] for i in range(16384))
            for start,text in [(0x3c0c,b'COTA DE\xffMALLA'),(0x3c2a,b'ESCUDO\xffPEQUENO')]:
                at=start;line=start
                for c in text:
                    if c==255:line+=64;at=line;continue
                    assert sms[at:at+2]==bytes([0xb0+charset.index(c),8]),(region,text,hex(at),sms[at:at+2].hex())
                    at+=2
            checked=True
        run(rom,4200,out/('inventory-'+region),{2600,3500,4100},presses,skip_intro=False,ram_observer=inventory,
            core_options={'genesis_plus_gx_region_detect':'pal' if region=='pal' else 'auto'})
        assert checked;cases.append(dict(region=region,spanish_inventory_labels_checked=True))
    result=dict(passed=True,md_sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),cases=cases,
                scope='Actual boot, language selection, three intro scenes with Spanish words, New Game and inventory controls PAL/NTSC. No RAM/SRAM/state imports or approach guards. Inventory initial armor/shield labels checked in native tilemap. Full Spanish campaign, all acquired equipment, scrolling credits and hardware remain outside this check.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
