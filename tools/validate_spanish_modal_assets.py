"""Exercise Spanish game-over words and every credit row in native ROM routines.

Separate fixture ROMs call the real routines from the inventory action. This
does not claim a natural death or a complete Spanish campaign to the ending.
"""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from run_core import ROOT,run
from finalize_md_rom import md_checksum
from generate_spanish_assets import read_arrays


def main():
    p=argparse.ArgumentParser();p.add_argument('--rom',required=True);p.add_argument('--out',required=True);p.add_argument('--sdk-bin',type=Path);a=p.parse_args()
    out=ROOT/a.out;out.mkdir();raw=(ROOT/a.rom).read_bytes();sdk=(a.sdk_bin or ROOT/'../../work/sgdk/bin').resolve()
    en=read_arrays();results=[]
    def fixture(name,body):
        folder=out/name;folder.mkdir()
        source='.text\n.global entry\nentry:\n movem.l %d0-%d7/%a0-%a6,-(%sp)\n'+body+'\n move.w #12,0xff074c\n movem.l (%sp)+,%d0-%d7/%a0-%a6\n rts\n'
        (folder/'entry.s').write_text(source,newline='\n')
        subprocess.run([str(sdk/'as.exe'),'-m68000',str(folder/'entry.s'),'-o',str(folder/'entry.o')],check=True)
        subprocess.run([str(sdk/'ld.exe'),'-Ttext=0x1e0000','-e','entry',str(folder/'entry.o'),'-o',str(folder/'entry.out')],check=True)
        subprocess.run([str(sdk/'objcopy.exe'),'-O','binary',str(folder/'entry.out'),str(folder/'entry.bin')],check=True)
        code=(folder/'entry.bin').read_bytes();b=bytearray(raw);assert b[0x1e0000:0x1e0000+len(code)]==bytes([255])*len(code)
        b[0x1e0000:0x1e0000+len(code)]=code;b[0x1dda8:0x1ddae]=bytes.fromhex('4ef9001e0000');b[0x18e:0x190]=md_checksum(b).to_bytes(2,'big')
        rom=folder/'fixture.bin';rom.write_bytes(b);return rom
    def controls(region):
        off=489 if region=='ntsc' else 491;presses=[(400,405,5),(450,455,5),(500,505,8),(4000,4004,0)]
        for row in csv.DictReader((ROOT/f'testkit/routes/md_{region}.csv').open()):
            lo,hi,mask=(int(row[k]) for k in ['start','end','mask'])
            if lo>2800:break
            presses.extend((lo+off,min(hi,2800)+off,k) for k in range(16) if mask&(1<<k))
        return presses
    rom=fixture('gameover',' jsr 0x12cbe')
    for region in ['ntsc','pal']:
        seen=False
        def observe(f,r):
            nonlocal seen
            if f!=4300:return
            sms=bytes(r[(0x8b1c+i)^1] for i in range(16384));letters='FINJUEGOCTUA'
            for at,text in [(0x3a18,'FIN JUEGO'),(0x3a9a,'CONTINUA'),(0x3ada,'FIN')]:
                for i,c in enumerate(text):
                    expected=bytes.fromhex('ff18') if c==' ' else bytes([0xb0+letters.index(c),0x19])
                    assert sms[at+i*2:at+i*2+2]==expected,(region,text,i,sms[at:at+20].hex())
            seen=True
        run(rom,4400,out/('gameover-'+region),{4300},controls(region),skip_intro=False,ram_observer=observe,
            core_options={'genesis_plus_gx_region_detect':'pal' if region=='pal' else 'auto'})
        assert seen;results.append(dict(region=region,game_over_text_checked=True))
    body=''' clr.l 0xffd3d4
 clr.l 0xffd3d8
 clr.w 0xffd3dc
 clr.w 0xffe4ce
.Lrow:
 pea 0xffe000
 jsr 0x37bd6
 addq.l #4,%sp
 addq.w #1,0xffe4ce
 jsr 0x47fb4
 tst.b 0xffd3d5
 beq .Lrow
 move.w #65535,0xffe4ce'''
    rom=fixture('credits',body);rows=[];previous=0;done=False
    glyphs=bytes(en['ending_credit_glyphs'][1])
    def observe_credit(f,r):
        nonlocal previous,done
        count=int.from_bytes(r[0xe4ce:0xe4d0],'little')
        if count==65535:done=True;return
        if not count or count==previous:return
        previous=count;line=bytes(r[(0xe000+i)^1] for i in range(64))
        text=''
        for i in range(2,64,2):
            if line[i]==255:text+=' ';continue
            index=line[i]-0xb0;assert 0<=index<len(glyphs),(count,line.hex())
            text+=chr(glyphs[index])
        if text:rows.append(text.strip())
    run(rom,4600,out/'credits-run',set(),controls('ntsc'),skip_intro=False,ram_observer=observe_credit)
    assert done and rows and any('PROGRAMACION' in row for row in rows) and any('FIN' in row for row in rows),(done,rows)
    assert all(not any(word in row for word in ['PROGRAMMERS','PLANNER','DESIGNERS','THANKS','THE END']) for row in rows)
    result=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),cases=results,credit_parser_finished=True,credit_rows=rows,
                scope='Separate UI fixture ROMs call the real native death menu and credit-row parser. Spanish game-over tile words checked PAL/NTSC; credit rows decoded from the native output buffer through its terminator. Not a natural death, scrolling-credit display/video or Spanish ending campaign proof.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
