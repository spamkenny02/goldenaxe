"""Rebuild V329 from native sources, then verify the immutable release hash."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXPECTED='5a9383622b810d2b25de371fee5ddeb3d56424c6c7e0123d0397fb742307e899'


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--sgdk',type=Path,required=True);p.add_argument('--java',default='none');a=p.parse_args()
    out=(ROOT/a.out).resolve();assert out.is_relative_to(ROOT/'validation') and not out.exists();out.mkdir(parents=True)
    sdk=a.sgdk.resolve()
    for script,args in [
        ('build_final_rom.py',['--out',str(out/'native'),'--sgdk',str(sdk),'--java',a.java]),
        ('build_bilingual_candidate.py',['--out',str(out/'bilingual'),'--base',str(out/'native/gaw-megadrive-v0328.bin'),'--sdk-bin',str(sdk/'bin')])]:
        with (out/(script+'.log')).open('wb') as log:
            subprocess.run([sys.executable,str(ROOT/'tools'/script),*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    data=(out/'bilingual/candidate.bin').read_bytes();digest=hashlib.sha256(data).hexdigest()
    assert digest==EXPECTED and len(data)==2097152
    (out/'gaw-megadrive-v0329.bin').write_bytes(data)
    report=dict(passed=True,md_sha256=digest,bytes=len(data),source_build=True,prebuilt_game_rom_used=False,
                chain=['native V328 rebuilt from sources','official English resources and language selector'],
                english_source_sha256=hashlib.sha256((ROOT/'input/english.sms').read_bytes()).hexdigest())
    (out/'source-build-report.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
