"""Draws the icon for the Workbench, in the four colours of the system.

    python3 icon.py SCENE FILE
"""
import struct
import sys

# . grey (background), # black, o white, x blue
PICTURES = {'fireplace': """
################################################
#oooooooooooooooooooooooooooooooooooooooooooooo#
#oxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxo#
#oooooooooooooooooooooooooooooooooooooooooooooo#
################################################
..#xxxxx######################################..
..#xxx######################################x#..
..#xx#################o######################x..
..#x##################oo#####################x..
..#x#################ooo#####################x..
..#x################oooo####o################x..
..#x###############oooooo###oo###############x..
..#x##########o####ooooooo#ooo###############x..
..#x##########oo##ooo..oooooooo##############x..
..#x#########ooo#ooo....oooo.ooo#############x..
..#x#########oooooo......oo...oo#############x..
..#x##########ooooo...........oo#############x..
..#x###########oooo..........oo##############x..
..#x########xxxxxxxxxxxxxxxxxxxxxxx##########x..
..#x#######xxooxxxxxxxxxxxxxxxxxooxx#########x..
..#x########xxxxxxxxxxxxxxxxxxxxxxx##########x..
..#x######o##o##o##o##o##o##o##o##o##o#######x..
..#x######oooooooooooooooooooooooooooo#######x..
################################################
################################################
""".split(), 'campfire': """
################################################
#xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx#
#xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx#
#xxxxxxxoooxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx#
#xxxxxxoooooxxxxxxxxxxxxxxxxxxoooooxxxxxxxxxxxx#
#xxxxxxoooooxxxxxxxxxxxxxxxxxoooooooxxxxxxxxxxx#
#xxxxxxoooooxxxxxxxxxxxxxxxxooo#oo#ooxxxxxxxxxx#
#xxxxxxxoooxxxxxxxxxxxxxxxoo#oo##o#ooooxxxxxxxx#
#xxxxxxxxxxxxxxxxxxxxxxxoooo########o#oooxxxxxx#
#xxxxxxxxxxxxxxxxxxxxxooo##o###########ooooxxxx#
#xxxxxxxxxxxxxxxxxxxxoooo##############o#oooxxx#
#xxxxxxxxxxxxxxxxxxooo##o#################o#oox#
#xxxxxxxxxxxxxxxxoo#oo####################o#ooo#
#######################o########################
######################oo########################
#xxxxoxxxxxxxxxxoxx###oo#x##xxxxxxxxxxoxxxxxxxx#
#xxxxxxxxoxxxxxxxx#o#oooo#o#xxxoxxxxxxxxxxoxxxx#
#xoxxxxxxxxxxoxxxx#oooooooo#xxxxxxxoxxxxxxxxxxo#
#................#oooo##oooo#..................#
#................#ooo#oo#ooo#..................#
#................#oo#oooo#oo#..................#
#..............#################...............#
#.............###################..............#
#..............................................#
################################################
""".split()}
COLOURS = '.#ox'
TOOL = 3


def main():
    picture = PICTURES[sys.argv[1]]
    width, height = len(picture[0]), len(picture)
    assert all(len(row) == width for row in picture), [len(row) for row in picture]
    row_bytes = (width + 15) // 16 * 2
    planes = b''
    for plane in range(2):
        for row in picture:
            bits = sum((COLOURS.index(pixel) >> plane & 1) << (row_bytes * 8 - 1 - x)
                       for x, pixel in enumerate(row))
            planes += bits.to_bytes(row_bytes, 'big')
    gadget = struct.pack('>I4h3H5IHI', 0, 0, 0, width, height + 1, 4, 3, 1, 1, 0, 0, 0, 0, 0, 1)
    anywhere = 0x80000000
    icon = (struct.pack('>2H', 0xE310, 1) + gadget
            + struct.pack('>2B7I', TOOL, 0, 0, 0, anywhere, anywhere, 0, 0, 8192))
    assert len(icon) == 78
    image = struct.pack('>5hI2BI', 0, 0, width, height, 2, 1, 3, 0, 0)
    with open(sys.argv[2], 'wb') as target:
        target.write(icon + image + planes)


if __name__ == '__main__':
    main()
