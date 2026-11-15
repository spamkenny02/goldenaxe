"""Bind language resources to exact V328 instructions, keeping its engine layout."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def symbols(sdk,elf):
    result={}
    for line in subprocess.check_output([str(sdk/'objdump.exe'),'-t',str(elf)],text=True).splitlines():
        m=re.match(r'^([0-9a-fA-F]+)\s+(.+?)\s+(\.\S+)\s+([0-9a-fA-F]+)\s+(?:\.hidden\s+)?(\S+)$',line)
        if m:result[m[5]]=dict(address=int(m[1],16),size=int(m[4],16),flags=m[2])
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--spanish',action='store_true');p.add_argument('--elf',type=Path,required=True);p.add_argument('--english-elf',type=Path,required=True);p.add_argument('--sdk-bin',type=Path,required=True);a=p.parse_args()
    old=symbols(a.sdk_bin,a.elf);english=symbols(a.sdk_bin,a.english_elf)
    raw=(ROOT/'versions/v0328-368c003f/gaw-megadrive-v0328.bin').read_bytes()
    tmp=a.english_elf.with_suffix('.raw.bin')
    subprocess.run([str(a.sdk_bin/'objcopy.exe'),'-O','binary',str(a.english_elf),str(tmp)],check=True)
    en=tmp.read_bytes();origin=min(x['address'] for x in english.values() if 0<x['address']<0x200000)
    spanish=set(json.loads((ROOT/'megadrive/languages/es/manifest.json').read_text(encoding='utf8'))['symbols']) if a.spanish else set()
    changes=[];missing=[]
    for name,e in english.items():
        if not name.startswith('EN_'):continue
        name=name[3:]
        if name=='sound_low_rom':continue # Shared audio source is language-independent.
        o=old.get(name)
        b=en[e['address']-origin:e['address']-origin+e['size']]
        if not o:
            missing.append(name)
            # LTO can merge a string into another constant and remove its name.
            # Recover only literal byte arrays, never guessed pointer tables.
            matches=[]
            for file in (ROOT/'megadrive/src').glob('*.c'):
                m=re.search(r'const\s+u8\s+'+re.escape(name)+r'\[\]\s*=\s*\{([^}]+)\}',file.read_text(errors='replace'))
                if m:
                    value=bytes(int(x,16)for x in re.findall(r'0x([0-9a-fA-F]{2})',m[1]))
                    if len(value)>=3 and (value!=b or name in spanish):
                        matches=[x.start()for x in re.finditer(re.escape(value),raw)]
                        for n,at in enumerate(matches):
                            changes.append(dict(name=name+'_alias'+str(n),address=at,size=len(value),english_size=e['size'],english_symbol='EN_'+name))
                    break
            continue
        if b!=raw[o['address']:o['address']+o['size']] or name in spanish:
            changes.append(dict(name=name,address=o['address'],size=o['size'],english_size=e['size'],english_symbol='EN_'+name))
    # This UI string is native C rather than a ROM-derived named resource.
    positions=[m.start() for m in re.finditer(re.escape(b'OUI\xffNON\0'),raw)]
    assert positions
    for n,at in enumerate(positions):changes.append(dict(name='native_yes_no_'+str(n),address=at,size=8,english_size=7,english_symbol='EN_native_yes_no'))
    functions=[(o['address'],o['address']+o['size'],name) for name,o in old.items() if 'F' in o['flags'] and o['address']<0x120000]
    hooks=[];short=[];used=set()
    listing=subprocess.check_output([str(a.sdk_bin/'objdump.exe'),'-d','--insn-width=16',str(a.elf)],text=True)
    for line in listing.splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{4}\s+)+)\s*(.*)$',line)
        if not m:continue
        at=int(m[1],16);code=bytes.fromhex(m[2]);asm=m[3]
        if at==0x17802:continue # screen_spell_multiply_tstates-32, not game-over text.
        function=next((n for lo,hi,n in functions if lo<=at<hi),None)
        if not function:continue
        op=int.from_bytes(code[:2],'big');top=op>>12;positions=[]
        if top in [1,2,3]:
            if op&63==0x39:positions=[2] # absolute-long source address
            elif top==2 and op&63==0x3c:
                # A packed palette constant can coincidentally equal a ROM
                # address. This build has no direct global pointer assignment
                # to a localized resource; retain these scalar RAM stores.
                if not ((op>>6)&7==7 and (op>>9)&7==1):positions=[2]
        elif op==0x4879 or op&0xf1ff in [0x41f9,0xd1fc]:positions=[2]
        elif op>>12==0 and (op>>6)&3==2 and op&0xff00 in [0x0000,0x0200,0x0400,0x0600,0x0a00,0x0c00]:positions=[2]
        hits=[]
        for pos in positions:
            if pos+4>len(code):continue
            value=int.from_bytes(code[pos:pos+4],'big')
            matches=[x for x in changes if x['address']<=value<x['address']+x['size']]
            if not matches:continue
            x=next((x for x in matches if x['address']==value),matches[0]);offset=value-x['address']
            assert offset<x['english_size'],(function,x['name'],offset)
            hits.append(dict(byte_offset=pos,symbol=x['english_symbol'],offset=offset,name=x['name']))
        if not hits:continue
        if len(code)<6 or '%pc@' in asm:
            short.append(dict(at=at,asm=asm));continue
        assert raw[at:at+len(code)]==code,(hex(at),'Source ELF does not match V328')
        assert not any(x in asm for x in ['jsr','jmp','bra','bsr']),asm
        hooks.append(dict(address=at,before=code.hex(),asm=asm,function=function,replacements=hits))
        used.update(x['name'] for x in hits)
    assert not short,short
    # This indexed icon base was folded backwards by 27*128 bytes. It is
    # not a substring of the unrelated dialogue pool occupying that address.
    for h in hooks:
        if h['address']==0x2aa46:
            h['replacements']=[dict(byte_offset=2,symbol='EN_merchant_extra_icons',offset=-27*128,name='merchant_extra_icons_indexed_base')]
    # LTO folded the inventory text base minus the original SMS pointer origin.
    for at in [0x1e206,0x1e27a]:
        code=raw[at:at+6];assert code.hex()=='d9fc000c80cf'
        hooks.append(dict(address=at,before=code.hex(),function='show_inventory',asm='localized inventory string base minus SMS pointer origin',replacements=[dict(byte_offset=2,symbol='EN_inventory_equipment_words',offset=-0xbe3c,name='inventory_equipment_words_pointer_origin')]))
    # The game-over font copy also ends at the next, unrelated constant.
    code=raw[0x12ff0:0x12ff6];assert code.hex()=='203c000d4650'
    hooks.append(dict(address=0x12ff0,before=code.hex(),function='death_menu',asm='localized game-over font copy bound',replacements=[dict(byte_offset=2,symbol='EN_world_gameover_font',offset=104,name='world_gameover_font_end')]))
    # These immediate pointers terminate a 32-byte font copy. In the original
    # link, the next text array shares that address; it is not its source.
    for h in hooks:
        if h['address'] in [0x2c6c8,0x2cbb8]:
            h['replacements']=[dict(byte_offset=2,symbol='EN_minigame_confirm_font',offset=32,name='minigame_confirm_font_end')]
    # LTO cached the initial O from OUI in D1; localize it as well as the string.
    code=raw[0x24d2e:0x24d36];assert code.hex()=='327c3c363609724f'
    hooks.append(dict(address=0x24d2e,before=code.hex(),english_bytes='327c3c3636097259',function='save_confirm_yes_no',asm='localized cached first confirmation character O to Y'))
    # JEU NO. becomes GAME NO. with the same number byte and buffer length.
    for at,newchar in [(0x25380,'G'),(0x25386,'A'),(0x2538c,'M'),(0x25392,'E'),(0x25398,' '),(0x2539e,'N'),(0x253a4,'O'),(0x253aa,'.')]:
        code=raw[at:at+6];assert code[:2]==bytes.fromhex('1d7c')
        replacement=bytearray(code);replacement[3]=ord(newchar)
        hooks.append(dict(address=at,before=code.hex(),english_bytes=replacement.hex(),function='save_draw_slots',asm='native save-slot label'))
    code=raw[0x253d8:0x253e0];assert code.hex()=='724a45f9e0ff8b1c'
    hooks.append(dict(address=0x253d8,before=code.hex(),english_bytes='724745f9e0ff8b1c',function='save_draw_slots',asm='preloaded first letter of first save-slot label'))
    code=raw[0x2b64c:0x2b652];assert code.hex()=='41f9000d28d0'
    hooks.append(dict(address=0x2b64c,before=code.hex(),function='show_merchant_service',asm='localized native currency suffix',replacements=[dict(byte_offset=2,symbol='EN_currency_charset',offset=80,name='currency_suffix')]))
    result=dict(base_sha256=hashlib.sha256(raw).hexdigest(),resources=changes,hooks=hooks,
                minigame_entry=old['minigame_confirm'],used_resources=sorted(used),unreferenced_changed_resources=sorted({x['name'] for x in changes}-used),missing_symbols=missing,
                note='English resource references are selected by a fixed RAM language byte. Each trampoline preserves SR and executes the exact displaced instruction; no engine relink or SRAM format change.')
    output=ROOT/'megadrive/languages/hooks.json';output.write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print(json.dumps(dict(resources=len(changes),hooks=len(hooks),unreferenced=result['unreferenced_changed_resources'])),flush=True)


if __name__=='__main__':main()
