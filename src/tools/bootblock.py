"""Makes a disk image bootable: bootblock.py IMAGE BOOT_BLOCK

The boot block comes from src/boot.s. The ROM only accepts it if all its 256
longwords, added with the carry going back in at the bottom, give 0xffffffff.
"""
import struct
import sys

SIZE = 1024
CHECKSUM = 1        # the longword it is in

image, boot_block = sys.argv[1:]
with open(boot_block, 'rb') as file:
    code = file.read()
if len(code) > SIZE:
    sys.exit(f'{boot_block}: {len(code)} bytes, only {SIZE} fit')

words = list(struct.unpack('>256L', code.ljust(SIZE, b'\0')))
words[CHECKSUM] = 0
total = sum(words)
while total >> 32:
    total = (total & 0xffffffff) + (total >> 32)
words[CHECKSUM] = total ^ 0xffffffff

with open(image, 'r+b') as file:
    if file.read(4) != code[:4]:
        sys.exit(f'{image}: has another file system than the boot block')
    file.seek(0)
    file.write(struct.pack('>256L', *words))
