"""Actual cold-boot language selection, official UI tiles and SRAM preservation."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from run_core import ROOT,run


def main():
    p=argparse.ArgumentParser();p.add_argument('--sdk-bin',type=Path);p.add_argument('--rom',required=True);p.add_argument('--build',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    rom=ROOT/a.rom;build=ROOT/a.build;out=ROOT/a.out;out.mkdir()
    # The linker map is enough to locate the read-only selected-pointer pairs.
    nm=((a.sdk_bin or ROOT/'../../work/sgdk/bin')/'nm.exe').resolve()
    names={line.split()[-1]:int(line.split()[0],16)for line in subprocess.check_output([str(nm),str(build/'language.out')],text=True).splitlines()if len(line.split())==3}
    raw=rom.read_bytes();count=int.from_bytes(raw[names['language_pointer_count']:names['language_pointer_count']+4],'big');pairs=names['language_pointer_pairs'];stride=json.loads((build/'build-report.json').read_bytes()).get('pointer_stride',8)
    source=ROOT/'testkit/fixtures/continue/game-written.srm';saved=source.read_bytes();results=[]
    cases=[('default-fr',0,[(500,505,3)]),('english',1,[(400,405,5),(500,505,8)]),
           ('back-to-fr',0,[(400,405,5),(450,455,4),(500,505,8)]),
           ('held-down',1,[(400,480,5),(500,505,8)]),
           ('held-entry-start',0,[(200,450,3),(500,505,8)])]
    if stride==12:cases.extend([('spanish',2,[(400,405,5),(450,455,5),(500,505,8)]),('wrap-to-fr',0,[(380,385,5),(420,425,5),(460,465,5),(500,505,8)])])
    for region in ['ntsc','pal']:
        for label,expected,presses in cases:
            folder=out/(region+'-'+label);events=[];first=None;last=None

            def observe(f,r):
                nonlocal first,last
                w=lambda n:int.from_bytes(r[n:n+2],'little');long=lambda n:(w(n)<<16)|w(n+2)
                phase=w(0xe4ca)
                assert phase!=0x80,'Language pointer allocation failed'
                if phase!=last:events.append(dict(frame=f,phase=phase));last=phase
                if phase==2:
                    assert r[0xe4c9]==expected
                    for n in range(count):
                        at=pairs+n*stride+expected*4
                        assert long(0xe9d4+n*4)==int.from_bytes(raw[at:at+4],'big'),(region,label,n)
                if first is None and w(0xd310):first=f
                assert not w(0x2d12)

            run(rom,900,folder,{350,450,850},presses,skip_intro=False,sram_in=source,sram_out=folder/'after.srm',ram_observer=observe,
                core_options={'genesis_plus_gx_region_detect':'pal'if region=='pal'else'auto'})
            assert [x['phase']for x in events]==[0,1,2] and first
            after=(folder/'after.srm').read_bytes();assert len(after)>=len(saved) and after[:len(saved)]==saved and all(x==255 for x in after[len(saved):])
            results.append(dict(passed=True,region=region,case=label,language=['fr','en','es'][expected],first_intro=first,events=events,pointer_count_checked=count,sram_unchanged=True))
        for lang in (['fr','en','es'] if stride==12 else ['fr','en']):
            off=489 if region=='ntsc'else 491;prefix=[(500,505,8)]+([(400,405,5)]if lang=='en'else[(400,405,5),(450,455,5)]if lang=='es'else[])
            presses=prefix+[(200+off,220+off,0),(920+off,935+off,0)]
            # First observe the real New Game / Load Data menu, then name entry.
            presses += [(1050+off,1065+off,0)]
            folder=out/(region+'-texts-'+lang);seen=[]

            def observe_text(f,r):
                if f not in [off+990,off+1150]:return
                sms=bytes(r[(0x8b1c+i)^1]for i in range(16384))
                source_rom=(ROOT/('input/english.sms'if lang=='en'else'input/original.sms')).read_bytes();charset=source_rom[0xca5e:0xca8e]
                if f==off+990:at=0x3a98;start=0xfe13
                else:at=0x3890;start=0xcaea
                text=source_rom[start:source_rom.index(0,start)]
                if lang=='es':text=b'NUEVO\xffCARGAR' if f==off+990 else b'ELIGE UN NOMBRE'
                line=at
                for c in text:
                    if c==255:line+=64;at=line;continue
                    assert sms[at:at+2]==bytes([(0xd0+charset.index(c))&255,8]),(region,lang,f,hex(at),c)
                    at+=2
                seen.append(f)

            run(rom,off+1180,folder,{off+990,off+1150},presses,skip_intro=False,ram_observer=observe_text,
                core_options={'genesis_plus_gx_region_detect':'pal'if region=='pal'else'auto'})
            assert len(seen)==2
            results.append(dict(passed=True,region=region,case='official-menu-and-name-text',language=lang,checked_frames=seen,english_source_official=lang!='es'))
    result=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),cases=results,selection_cases=len(cases)*2,ui_cases=6 if stride==12 else 4,
                source_english_sha256=hashlib.sha256((ROOT/'input/english.sms').read_bytes()).hexdigest(),scope='Actual boot/controller input and tilemap checks, both regions/languages. No imported CPU state or RAM writes. Existing test SRAM is only read and is preserved; this does not qualify an entire English campaign or physical hardware.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
