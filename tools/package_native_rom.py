"""Equivalent V319 packaging without Java: 128KiB zero alignment, then 2MiB fill."""
import argparse
from pathlib import Path
from finalize_md_rom import finalize
p=argparse.ArgumentParser();p.add_argument('rom',type=Path);p.add_argument('--padding-byte',type=int,default=255);a=p.parse_args()
b=bytearray(a.rom.read_bytes());assert len(b)<=2097152 and 0<=a.padding_byte<=255
b.extend(bytes((-len(b))%131072));b.extend(bytes([a.padding_byte])*(2097152-len(b)))
a.rom.write_bytes(b);finalize(a.rom)
