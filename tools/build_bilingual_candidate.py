"""Add French/English/Spanish resources and a session menu to exact V328."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from finalize_md_rom import md_checksum

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--base',type=Path);p.add_argument('--sdk-bin',type=Path);a=p.parse_args()
    out=(ROOT/a.out).resolve();assert out.is_relative_to(ROOT/'validation') and not out.exists();out.mkdir(parents=True)
    sdk=(a.sdk_bin or ROOT/'../../work/sgdk/bin').resolve();overlay=ROOT/'megadrive/overlays';source=ROOT/'megadrive/languages'
    base=(a.base or ROOT/'versions/v0328-368c003f/gaw-megadrive-v0328.bin').read_bytes();catalog=json.loads((source/'hooks.json').read_bytes())
    assert hashlib.sha256(base).hexdigest()==catalog['base_sha256']
    spanish=json.loads((source/'es/manifest.json').read_text(encoding='utf8'))
    def spanish_reference(symbol,offset):
        name=symbol.removeprefix('EN_')
        if name=='native_yes_no':return 'ES_native_yes_no',0
        if name=='intro_bank6' and offset==0x39ce:return 'ES_intro_text',0
        if name not in spanish['symbols']:return symbol,offset
        if offset>=0 and name in spanish['offsets']:
            mapping=spanish['offsets'][name]
            if str(offset) in mapping:offset=mapping[str(offset)]
            else:
                assert offset==1,(name,offset,'unmapped text interior')
        return 'ES_'+name,offset
    pairs=[];fast=[];slow=[]
    for n,h in enumerate(catalog['hooks']):
        code=bytes.fromhex(h['before']);op=int.from_bytes(code[:2],'big');replacement=None
        if len(code)==6 and len(h.get('replacements',[]))==1 and h['replacements'][0]['byte_offset']==2:
            x=h['replacements'][0];pair=(int.from_bytes(code[2:6],'big'),x['symbol'],x['offset'])
            if op&0xf1ff==0x41f9:replacement=0x2079|((op>>9)&7)<<9
            elif op&0xf1ff==0x203c:replacement=0x2039|((op>>9)&7)<<9
            elif op&0xfff8==0x0680:replacement=0xd0b9|(op&7)<<9
            elif op&0xfff8==0x0c80:replacement=0xb0b9|(op&7)<<9
            if replacement is not None:
                if pair not in pairs:pairs.append(pair)
                slot=pairs.index(pair);fast.append((h,replacement.to_bytes(2,'big')+(0xffe9d4+slot*4).to_bytes(4,'big')));continue
        slow.append((n,h))
    heap_start=0xffe4d0
    assert heap_start<=0xffe700,'Keep sufficient native DMA/font heap space'
    asm=['.text','.global language_minigame_hook','language_minigame_hook:',
         'move.w %sr,-(%sp)','ori.w #0x0700,%sr','movem.l %d0-%d7/%a0-%a6,-(%sp)',
         'jsr language_minigame_extra','movem.l (%sp)+,%d0-%d7/%a0-%a6','move.w (%sp)+,%sr']
    entry=catalog['minigame_entry']['address'];prologue=base[entry:entry+8]
    assert prologue[:2]==bytes.fromhex('48e7') and prologue[4:6]==bytes.fromhex('4a2f')
    asm+=['.word '+','.join('0x'+prologue[i:i+2].hex()for i in range(0,8,2)),f'jmp 0x{entry+8:x}']
    def displaced(h,language):
        code=bytes.fromhex(h['before'])
        if language==0:return ['.word '+','.join('0x'+code[i:i+2].hex() for i in range(0,len(code),2))]
        if 'english_bytes' in h:
            data=bytearray.fromhex(h['english_bytes']);at=h['address']
            if language==2:
                if at in range(0x25380,0x253ab,6):data[3]=ord('PARTIDA '[(at-0x25380)//6])
                if at==0x253d8:data[1]=ord('P')
                if at==0x24d2e:data[-1]=ord('S')
            return ['.word '+','.join('0x'+data[i:i+2].hex() for i in range(0,len(data),2))]
        result=[];repl={x['byte_offset']:x for x in h['replacements']};at=0
        while at<len(code):
            if at in repl:
                x=repl[at];symbol,offset=x['symbol'],x['offset']
                if language==2:symbol,offset=spanish_reference(symbol,offset)
                result.append(f'.long {symbol}+({offset})');at+=4
            else:result.append('.word 0x'+code[at:at+2].hex());at+=2
        return result
    for n,h in slow:
        back=f'jmp 0x{h["address"]+len(bytes.fromhex(h["before"])):x}'
        asm += [f'.global language_hook_{n}',f'language_hook_{n}:','move.w %sr,-(%sp)',
                'tst.b 0xffe4c8',f'bne.s .Lforeign{n}','move.w (%sp)+,%sr',*displaced(h,0),back,
                f'.Lforeign{n}:','cmpi.b #2,0xffe4c8',f'beq.s .Lspanish{n}','move.w (%sp)+,%sr',*displaced(h,1),back,
                f'.Lspanish{n}:','move.w (%sp)+,%sr',*displaced(h,2),back]
    asm += ['.section .rodata','.balign 4','.global language_pointer_count,language_pointer_pairs,EN_native_yes_no,ES_native_yes_no',
            f'language_pointer_count: .long {len(pairs)}','language_pointer_pairs:']
    for fr,en,offset in pairs:
        es,es_offset=spanish_reference(en,offset)
        asm.append(f'.long 0x{fr:x},{en}+({offset}),{es}+({es_offset})')
    asm+=['EN_native_yes_no: .byte 89,69,83,255,78,79,0','ES_native_yes_no: .byte 83,73,255,78,79,0']
    (out/'hooks.s').write_text('\n'.join(asm)+'\n',newline='\n')
    objects=[]
    for c in [*sorted((source/'en').glob('*.c')),*sorted((source/'es').glob('*.c')),overlay/'language_menu.c']:
        target=out/(c.parent.name+'-'+c.stem+'.o');subprocess.run([str(sdk/'gcc.exe'),'-B'+str(sdk)+'/', '-m68000','-Os','-fno-common','-fomit-frame-pointer','-fno-builtin','-I'+str(overlay),'-c',str(c),'-o',str(target)],check=True);objects.append(str(target))
    subprocess.run([str(sdk/'as.exe'),'-m68000',str(out/'hooks.s'),'-o',str(out/'hooks.o')],check=True)
    script=out/'language.ld';script.write_text('SECTIONS { .text 0x148000 : { *(.text*) } .rodata 0x150000 : { *(.rodata*) *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.comment) *(.debug*) *(.eh_frame*) } }\n')
    subprocess.run([str(sdk/'ld.exe'),'-T',str(script),'-e','language_boot','-o',str(out/'language.out'),*objects,str(out/'hooks.o')],check=True)
    subprocess.run([str(sdk/'objcopy.exe'),'-O','binary','--gap-fill=0xff',str(out/'language.out'),str(out/'language.bin')],check=True)
    names={m[2]:int(m[1],16)for line in subprocess.check_output([str(sdk/'nm.exe'),str(out/'language.out')],text=True).splitlines()if(m:=re.match(r'([0-9a-fA-F]+)\s+\w\s+(\S+)',line))}
    payload=(out/'language.bin').read_bytes();raw=bytearray(base);start=0x148000;assert start+len(payload)<0x1f0000 and raw[start:start+len(payload)]==b'\xff'*len(payload);raw[start:start+len(payload)]=payload
    patches=[]
    def patch(at,before,after,label):
        assert raw[at:at+len(before)]==before,(hex(at),label)
        assert len(before)==len(after);raw[at:at+len(after)]=after;patches.append(dict(address=at,before=before.hex(),after=after.hex(),label=label))
    for h,code in fast:patch(h['address'],bytes.fromhex(h['before']),code,h['asm'])
    for n,h in slow:
        b=bytes.fromhex(h['before']);after=bytes.fromhex('4ef9')+names[f'language_hook_{n}'].to_bytes(4,'big')+bytes.fromhex('4e71')*((len(b)-6)//2);patch(h['address'],b,after,h['asm'])
    patch(entry,prologue,bytes.fromhex('4ef9')+names['language_minigame_hook'].to_bytes(4,'big')+bytes.fromhex('4e71'),'English fifth confirmation glyph')
    calls=[m.start()+0x120000 for m in re.finditer(re.escape(bytes.fromhex('4eb90003271c')),base[0x120000:0x144000])];assert len(calls)==1
    patch(calls[0],bytes.fromhex('4eb90003271c'),bytes.fromhex('4eb9')+names['language_boot'].to_bytes(4,'big'),'Language menu after splash')
    # Build the same Konami entry ABI with optional translated panel text.
    subprocess.run([str(sdk/'gcc.exe'),'-B'+str(sdk)+'/', '-DGAW_BILINGUAL','-m68000','-Os','-fomit-frame-pointer','-fno-builtin','-fno-common','-c',str(overlay/'konami_menu.c'),'-o',str(out/'konami.o')],check=True)
    hooks=(overlay/'konami_hooks.s').read_text()
    (out/'konami.s').write_text(hooks,newline='\n');subprocess.run([str(sdk/'as.exe'),'-m68000',str(out/'konami.s'),'-o',str(out/'konami-hooks.o')],check=True)
    subprocess.run([str(sdk/'ld.exe'),'-Ttext=0x1f0400','-e','konami_boot','-o',str(out/'konami.out'),str(out/'konami-hooks.o'),str(out/'konami.o')],check=True)
    subprocess.run([str(sdk/'objcopy.exe'),'-O','binary',str(out/'konami.out'),str(out/'konami.bin')],check=True)
    konami=(out/'konami.bin').read_bytes();assert 3728<=len(konami)<0xfc00 and base[0x1f0400+3728:0x1f0400+len(konami)]==b'\xff'*(len(konami)-3728)
    raw[0x1f0400:0x1f0400+len(konami)]=konami
    raw[0x18e:0x190]=md_checksum(raw).to_bytes(2,'big');(out/'candidate.bin').write_bytes(raw)
    allowed={0x18e,0x18f}|set(range(start,start+len(payload)))|set(range(0x1f0400,0x1f0400+len(konami)))
    for h in patches:allowed.update(range(h['address'],h['address']+len(bytes.fromhex(h['before']))))
    assert all(i in allowed for i,(x,y)in enumerate(zip(base,raw))if x!=y)
    report=dict(passed=True,md_sha256=hashlib.sha256(raw).hexdigest(),base_sha256=catalog['base_sha256'],bytes=len(raw),checksum=f'{md_checksum(raw):04X}',language_data_bytes=len(payload),pointer_pairs=len(pairs),pointer_table_start=0xffe9d4,heap_start=heap_start,language_flag=0xffe4c8,resources=catalog['resources'],patches=patches,konami_bilingual=True,sram_format_unchanged=True,default_language='fr',selection_persists='until reset',languages=['fr','en','es'],pointer_stride=12,runtime_validation_required=True)
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n');print(json.dumps({k:report[k]for k in ['passed','md_sha256','bytes','checksum','language_data_bytes','pointer_pairs','heap_start']}),flush=True)


if __name__=='__main__':main()
