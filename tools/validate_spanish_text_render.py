"""Run every Spanish catalog string through the actual native dialogue renderer.

The separate fixture ROM invokes text resources directly. It does not claim
that every NPC condition was reached naturally in gameplay.
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path
from generate_spanish_assets import read_arrays
from run_core import ROOT,run
from finalize_md_rom import md_checksum


def main():
    p=argparse.ArgumentParser();p.add_argument('--rom',required=True);p.add_argument('--build',required=True);p.add_argument('--out',required=True);p.add_argument('--sdk-bin',type=Path);a=p.parse_args()
    out=ROOT/a.out;out.mkdir();sdk=(a.sdk_bin or ROOT/'../../work/sgdk/bin').resolve();raw=(ROOT/a.rom).read_bytes()
    symbols={line.split()[-1]:int(line.split()[0],16) for line in subprocess.check_output([str(sdk/'nm.exe'),str(ROOT/a.build/'language.out')],text=True).splitlines() if len(line.split())==3}
    entries=json.loads((ROOT/'megadrive/languages/es/translations.json').read_text(encoding='utf8'));meta=json.loads((ROOT/'megadrive/languages/es/manifest.json').read_text(encoding='utf8'));arrays=read_arrays();pointers=[]
    for entry in entries:
        name,index=entry['id'].split(':');parts=bytes(arrays[name][1]).split(b'\0');old=sum(len(b)+1 for b in parts[:int(index)])
        pointers.append(symbols['ES_'+name]+meta['offsets'][name][str(old)])
    source='''.text
.global entry
entry:
 movem.l %d0-%d7/%a0-%a6,-(%sp)
 move.w #22,0xff074c
 move.w #1,0xffe404
 clr.w 0xffe4ce
 lea texts,%a6
 move.w #COUNT,%d7
next:
 pea 1
 move.l (%a6)+,-(%sp)
 jsr 0x28d26
 addq.l #8,%sp
 addq.w #1,0xffe4ce
 dbra %d7,next
 move.w #65535,0xffe4ce
 clr.w 0xffe404
 move.w #12,0xff074c
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rts
.balign 4
texts:
'''.replace('COUNT',str(len(pointers)-1))+'\n'.join('.long 0x%x'%v for v in pointers)+'\n'
    (out/'fixture.s').write_text(source,newline='\n')
    subprocess.run([str(sdk/'as.exe'),'-m68000',str(out/'fixture.s'),'-o',str(out/'fixture.o')],check=True)
    subprocess.run([str(sdk/'ld.exe'),'-Ttext=0x1e0000','-e','entry',str(out/'fixture.o'),'-o',str(out/'fixture.out')],check=True)
    subprocess.run([str(sdk/'objcopy.exe'),'-O','binary',str(out/'fixture.out'),str(out/'fixture.bin')],check=True)
    code=(out/'fixture.bin').read_bytes();b=bytearray(raw);assert b[0x1e0000:0x1e0000+len(code)]==bytes([255])*len(code)
    b[0x1e0000:0x1e0000+len(code)]=code;b[0x1dda8:0x1ddae]=bytes.fromhex('4ef9001e0000');b[0x18e:0x190]=md_checksum(b).to_bytes(2,'big');rom=out/'fixture-rom.bin';rom.write_bytes(b)
    presses=[(400,405,5),(450,455,5),(500,505,8),(4000,4004,0)]
    for row in csv.DictReader((ROOT/'testkit/routes/md_ntsc.csv').open()):
        lo,hi,mask=(int(row[k]) for k in ['start','end','mask'])
        if lo>2800:break
        presses.extend((lo+489,min(hi,2800)+489,k) for k in range(16) if mask&(1<<k))
    completed=0;done=False;finish=None
    def observe(f,r):
        nonlocal completed,done,finish
        count=int.from_bytes(r[0xe4ce:0xe4d0],'little')
        assert int.from_bytes(r[0x2d12:0x2d14],'little')==0,(f,'audio error')
        if count==65535:done=True;finish=f
        else:completed=max(completed,count)
    run(rom,60000,out/'run',set(),presses,skip_intro=False,ram_observer=observe,
        input_provider=lambda f:[8] if f>4100 and f%20<3 else [],stop_when=lambda:done)
    assert done and completed>=len(entries)-1,(completed,done)
    result=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),language='es',rendered_strings=len(entries),completed_frame=finish,
                ids=[e['id'] for e in entries],scope='Separate UI-fixture ROM directly invokes all catalog Spanish strings in the existing native proportional-dialogue renderer, with ordinary C-button advances. All calls return, no audio-command errors. Reward/mono strings also pass through this proportional renderer; this does not validate their natural acquisition or every monospace layout, all NPC triggers, a full campaign, or hardware.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
