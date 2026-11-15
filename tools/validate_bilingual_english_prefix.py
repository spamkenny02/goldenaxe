"""Replay the usable English prefix of the French route; not a full EN route."""
import argparse
import csv
import hashlib
import json
from run_core import ROOT,run,FrameWrites


def main():
    p=argparse.ArgumentParser();p.add_argument('--language',choices=['en','es'],default='en');p.add_argument('--min-crystals',type=int,default=4);p.add_argument('--rom',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    rom=ROOT/a.rom;out=ROOT/a.out;off=489;end=125489
    presses=[(400,405,5),(500,505,8)]+([(450,455,5)] if a.language=='es' else []);writes=FrameWrites()
    for row in csv.DictReader((ROOT/'testkit/routes/md_ntsc.csv').open()):
        lo,hi,mask,guard=(int(row[k]) for k in ['start','end','mask','guard']);lo+=off;hi=min(int(hi)+off,end)
        if lo>end:break
        presses.extend((lo,hi,k) for k in range(16) if mask&(1<<k))
        if guard!=-1:writes.extend((f,0x2b1a,guard.to_bytes(2,'big')) for f in range(lo,hi+1))
    state={};peak=0;deaths=0;previous=None
    def observe(f,r):
        nonlocal peak,deaths,previous
        w=lambda n:int.from_bytes(r[n:n+2],'little')
        assert w(0x2d12)==0,(f,'audio error')
        if f>510:assert r[0xe4c9]==(2 if a.language=='es' else 1)
        game=w(0x74c);deaths+=game==20 and previous!=20;previous=game
        count=sum(bool(r[(0x28be+0x1f+n)^1]&128) for n in range(9));peak=max(peak,count)
        state.update(game=game,room=w(0x28b4),crystals=count,health=w(0x2b16))
        if w(0x2b1a)>128:
            assert not any(r[(0xcffa+n*48+24)^1] and (0x63<=r[(0xcffa+n*48)^1]<=0x6d or 0x78<=r[(0xcffa+n*48)^1]<=0x7c) for n in range(16)),(f,'live boss guard')
    run(rom,end,out,{4500,25484,58577,81286,end},presses,skip_intro=False,ram_writes=writes,ram_observer=observe)
    assert peak>=a.min_crystals and not deaths,(peak,deaths,state)
    result=dict(passed=True,md_sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),language=a.language,region='ntsc',frames=end,
                peak_crystals=peak,deaths=deaths,final=state,approach_guard_writes=len(writes),live_boss_guard=False,
                scope='Actual translated-language gameplay prefix using recorded French controls and declared approach guard. Peak crystals reported; zero audio-command errors. Full translated campaign, all NPCs, PAL campaign and hardware are not certified by this test.')
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
