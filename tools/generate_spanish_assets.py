"""Compile reviewed English-to-Spanish text and native bitmap assets."""
import json
import re
import textwrap
from pathlib import Path
from extract_title import rle_planes

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'megadrive/languages/es'


def read_arrays():
    arrays={}
    for p in (ROOT/'megadrive/languages/en').glob('*.c'):
        for m in re.finditer(r'const\s+(u8|u16)\s+EN_(\w+)\s*\[[^;=]*?=\s*\{(.*?)\};',p.read_text(),re.S):
            arrays[m[2]]=(m[1],[int(x,0) for x in re.findall(r'0x[0-9a-fA-F]+|\b\d+\b',m[3])])
    return arrays


def pack_planes(raw,stride):
    out=bytearray()
    for plane in range(stride):
        data=raw[plane::stride]
        for i in range(0,len(data),127):out.extend(bytes([128+len(data[i:i+127])])+data[i:i+127])
        out.append(0)
    return bytes(out)


def main():
    a=read_arrays();changes={};offsets={};translations=json.loads((DEST/'translations.json').read_text(encoding='utf8'))
    chars='áéíóúñüÁÉÍÓÚÑÜ¡¿';codes=list(range(0xa6,0xb0))+list(range(0xb1,0xb7));encoding=dict(zip(chars,codes))
    def encode(s):
        s=s.replace('<BR>','\xff')
        return bytes(encoding.get(c,ord(c)) for c in s)
    def put(n,v,ty='u8'):changes[n]=(ty,list(v))
    grouped={}
    for entry in translations:
        assert entry['es'],entry['id']
        for control in ['%','#','$']:
            assert entry['en'].count(control)==entry['es'].count(control),(entry['id'],control)
        grouped.setdefault(entry['id'].split(':')[0],[]).append(entry)
    for name,entries in grouped.items():
        old=bytes(a[name][1]);source=old.split(b'\0');new=bytearray();mapping={};at=0
        for i,entry in enumerate(entries):
            assert source[i].decode('latin1').replace('\xff','<BR>')==entry['en']
            mapping[at]=len(new);b=encode(entry['es']);assert len(b)<480,(name,i,'dialogue expansion buffer')
            new.extend(b+b'\0');at+=len(source[i])+1
        mapping[len(old)]=len(new);offsets[name]=mapping;put(name,new)
    # Offset tables refer to string starts, not to the old pool byte positions.
    for pool,index,style in [
        ('conditional_house_text','conditional_house_offsets','words'),
        ('house_quest_text','house_quest_text_index','le'),
        ('house_quest_labels','house_quest_label_index','words'),
        ('house_npc_text','house_npc_text_index','le'),
        ('reward_labels','reward_label_index','le'),
        ('gem_labels','gem_label_index','le'),
        ('minigame_text','minigame_text_index','words'),
        ('spell_teacher_text','spell_teacher_text_index','pairs')]:
        ty,old=a[index];v=old[:];m=offsets[pool]
        if style=='le':
            v=[]
            for i in range(0,len(old),2):v.extend(m[old[i]|old[i+1]<<8].to_bytes(2,'little'))
        elif style=='pairs':
            for i in range(1,len(v),2):v[i]=m[v[i]]
        else:v=[m[x] for x in v]
        put(index,v,ty)
    v=a['plain_house_dialogues'][1][:]
    for i in range(3,len(v),5):v[i]=offsets['plain_house_text'][v[i]]
    put('plain_house_dialogues',v,'u16')
    # Existing renderer folds large indices 136..190 to small indices 81..135.
    # Reserve matching glyph pairs for Spanish diacritics; FR/EN stay untouched.
    font=bytearray(a['dialog_font'][1]);widths=bytearray(a['dialog_widths'][1]);charset=bytes(a['dialog_charset'][1])
    lookup=[int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',(ROOT/'megadrive/src/dialogue_glyph_lookup.inc').read_text())]
    import unicodedata
    for c,code in encoding.items():
        base=unicodedata.normalize('NFD',c)[0] if c not in '¡¿' else ('!' if c=='¡' else '?')
        original=lookup[ord(base)];glyph=bytearray(font[original*10:original*10+10]);width=widths[original]
        if c in '¡¿':glyph.reverse()
        else:
            first=next(i for i,v in enumerate(glyph) if v)
            if first<2:glyph=bytearray([0,0])+glyph[:8];first=2
            if c in 'ñÑ':glyph[first-2]=0x50;glyph[first-1]=0xa0
            elif c in 'üÜ':glyph[first-2]=0xa0
            else:glyph[first-2]=0x20;glyph[first-1]=0x40
        large=lookup[code];small=large-0x37
        assert 136<=large<191 and charset[large]==code
        for index in [large,small]:font[index*10:index*10+10]=glyph;widths[index]=max(width,3)
    put('dialog_font',font);put('dialog_widths',widths)
    # Four glyphs SI/NO fit the original 32-byte native font transfer.
    mono=bytes(a['normal_font'][1]);confirm=b''.join(mono[(ord(c)-65)*8:(ord(c)-64)*8] for c in 'SINO')
    assert len(confirm)==32;put('minigame_confirm_font',confirm)
    put('minigame_confirm_words',bytes.fromhex('cb18cc18ff18cd18ce18ff188219ff188219'))
    # Inventory labels retain the original little-endian pointer representation.
    labels=['COTA DE<BR>MALLA','CORAZA<BR>DE PLACA','CORAZA<BR>DRAGON','ESCUDO<BR>PEQUEÑO','ESCUDO<BR>CABALL.','ESCUDO<BR>DRAGON']
    labels=[s.replace('Ñ','N') for s in labels];pool=bytearray(16);positions=[]
    for s in labels:positions.append(len(pool));pool.extend(encode(s)+b'\0')
    for i,index in enumerate([0,0,1,2,3,3,4,5]):pool[i*2:i*2+2]=(0xbe3c+positions[index]).to_bytes(2,'little')
    put('inventory_equipment_words',pool)
    # Native currency suffix is C(uernos), selected independently of dialogues.
    cur=a['currency_charset'][1][:];cur[2],cur[7]=cur[7],cur[2];put('currency_charset',cur)
    extras=json.loads((DEST/'cinematics.json').read_text(encoding='utf8'))
    intro=[]
    for paragraph,rows in zip(extras['intro'],[18,19,23]):
        lines=textwrap.wrap(paragraph,29,break_long_words=False);assert len(lines)<=rows
        intro.extend(lines+['']*(rows-len(lines)));intro.append('')
    assert len(intro)==63
    put('intro_text',b'\xff'.join(line.encode('ascii') for line in intro)+b'\0')
    credits=bytearray()
    for paragraph in extras['ending']:
        credits.extend(b'\xff'.join(line.encode('ascii') for line in textwrap.wrap(paragraph,29)));credits.append(254)
    credits.extend(bytes(a['ending_text'][1])[bytes(a['ending_text'][1]).index(b'          - STAFF -')-1:])
    for old,new in [(b'- STAFF -',b'- EQUIPO -'),(b'PROGRAMMERS',b'PROGRAMACION'),(b'PLANNER',b'PLANIFICACION'),(b'DESIGNERS',b'DISENO'),(b'SOUND',b'SONIDO'),(b'SPECIAL THANKS TO',b'AGRADECIMIENTOS'),(b'THE END',b'FIN')]:credits=credits.replace(old,new)
    put('ending_text',credits)
    # Fixed-size game-over menu: 9 / 8 / 3 letters and original cursor cells.
    letters='FINJUEGOCTUA';assert len(letters)<=13
    put('world_gameover_font',b''.join(mono[(ord(c)-65)*8:(ord(c)-64)*8] for c in letters).ljust(104,b'\0'))
    words=bytearray()
    for line in ['FIN JUEGO','CONTINUA','FIN']:
        if line!='FIN JUEGO':words.extend(bytes.fromhex('8219') if line=='CONTINUA' else bytes.fromhex('ff18'))
        for c in line:words.extend(bytes.fromhex('ff18') if c==' ' else bytes([0xb0+letters.index(c),0x19]))
    assert len(words)==44;put('world_gameover_words',words)
    # HUD text is packed: LIFE uses two tiles, MAGIC three. Adjacent
    # tiles are repeated gauge borders and must never be overwritten.
    source=bytes(a['world_hud_font_rle'][1]);v=bytearray(16384);_,size=rle_planes(source,0,v,0,4)
    tiny={'V':[5,5,5,5,2],'I':[7,2,2,2,7],'D':[6,5,5,5,6],
          'A':[2,5,7,5,5],'M':[5,7,7,5,5],'G':[3,4,5,5,3]}
    for start,text,count in [(4,'VIDA',2),(12,'MAGIA',3)]:
        for t in range(count):
            for y in range(8):
                bits=0
                for x in range(8):
                    column=t*8+x;letter=column//4;part=column%4
                    if letter<len(text) and part<3 and 1<=y<6 and tiny[text[letter]][y-1]&(4>>part):bits|=128>>x
                v[(start+t)*32+y*4:(start+t)*32+y*4+4]=bytes([bits,bits,0,0])
    put('world_hud_font_rle',pack_planes(v[:size],4))
    lines=['typedef unsigned char u8;typedef unsigned short u16;typedef unsigned long u32;']
    for name,(ty,v) in changes.items():
        lines.append('const '+ty+' ES_'+name+'[]={'+','.join(str(x) for x in v)+'};')
    for name,count in [('merchant_labels',6),('merchant_group_prompts',6)]:
        prefix='merchant_label_' if name=='merchant_labels' else 'merchant_group_prompt_'
        lines.append('const u8 * const ES_'+name+'[]={'+','.join('ES_'+prefix+str(i) for i in range(count))+'};')
    (DEST/'spanish_data.c').write_text('\n'.join(lines)+'\n',newline='\n')
    meta=dict(symbols=sorted([*changes,'merchant_labels','merchant_group_prompts']),offsets={n:{str(k):v for k,v in m.items()} for n,m in offsets.items()},accent_encoding=encoding,translation_entries=len(translations),source_language='en',status='translation authored for this port; not an official Spanish release')
    (DEST/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Spanish assets:',len(changes),'arrays;',len(translations),'translations')


if __name__=='__main__':main()
