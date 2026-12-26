"""Turns an ELF object file for the 68k into a program for AmigaOS.

    python3 elf2hunk.py program.o program

Every section becomes a hunk. Sections whose name starts with .chip are loaded
to chip memory. There is no linker: the source has to be a single object file.
"""
import struct
import sys

HUNK_CODE, HUNK_DATA, HUNK_BSS, HUNK_RELOC32, HUNK_END = 0x3E9, 0x3EA, 0x3EB, 0x3EC, 0x3F2
HUNK_HEADER, MEMF_CHIP = 0x3F3, 1 << 30
SHT_PROGBITS, SHT_SYMTAB, SHT_RELA, SHT_NOBITS = 1, 2, 4, 8
SHF_ALLOC, SHF_EXECINSTR = 2, 4
R_68K_32 = 1


def longs(*values):
    return struct.pack(f'>{len(values)}I', *values)


def convert(elf):
    assert elf[:6] == b'\x7fELF\x01\x02', 'not a big endian ELF file'
    table_offset, = struct.unpack_from('>I', elf, 32)
    entry_size, count, names_index = struct.unpack_from('>HHH', elf, 46)
    headers = [struct.unpack_from('>10I', elf, table_offset + i * entry_size)
               for i in range(count)]
    names = headers[names_index][4]

    def name_of(header):
        start = names + header[0]
        return elf[start:elf.index(b'\0', start)].decode()

    hunk_of, hunks = {}, []
    for index, (header, name) in enumerate((h, name_of(h)) for h in headers):
        _, kind, flags, _, offset, size = header[:6]
        if kind in (SHT_PROGBITS, SHT_NOBITS) and flags & SHF_ALLOC and size:
            data = bytearray(elf[offset:offset + size]) if kind == SHT_PROGBITS else None
            if data is not None:
                data += bytes(-len(data) % 4)
            hunk_of[index] = len(hunks)
            hunks.append(dict(name=name, flags=flags, data=data, longs=(size + 3) // 4,
                              relocations={}))
    assert hunks[0]['name'] == '.text', 'the program starts with the first hunk'

    for header in headers:
        if header[1] != SHT_RELA or header[7] not in hunk_of:
            continue
        symbols = headers[header[6]][4]
        hunk = hunks[hunk_of[header[7]]]
        for position in range(header[4], header[4] + header[5], 12):
            offset, info, addend = struct.unpack_from('>IIi', elf, position)
            assert info & 255 == R_68K_32, f'relocation type {info & 255} at {offset:#x}'
            _, value, _, _, _, section = struct.unpack_from('>IIIBBH', elf,
                                                            symbols + (info >> 8) * 16)
            assert section in hunk_of, f'undefined symbol at {offset:#x}'
            struct.pack_into('>I', hunk['data'], offset, value + addend)
            hunk['relocations'].setdefault(hunk_of[section], []).append(offset)

    sizes = [h['longs'] | (MEMF_CHIP if h['name'].startswith('.chip') else 0) for h in hunks]
    result = longs(HUNK_HEADER, 0, len(hunks), 0, len(hunks) - 1, *sizes)
    for hunk in hunks:
        if hunk['data'] is None:
            result += longs(HUNK_BSS, hunk['longs'])
        else:
            kind = HUNK_CODE if hunk['flags'] & SHF_EXECINSTR else HUNK_DATA
            result += longs(kind, hunk['longs']) + hunk['data']
        if hunk['relocations']:
            result += longs(HUNK_RELOC32)
            for target, offsets in hunk['relocations'].items():
                result += longs(len(offsets), target, *offsets)
            result += longs(0)
        result += longs(HUNK_END)
    return result


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as source:
        program = convert(source.read())
    with open(sys.argv[2], 'wb') as target:
        target.write(program)
