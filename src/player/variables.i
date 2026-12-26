| ============================================================================
|  Constants for both programs, and variables as offsets from a5
| ============================================================================
        .equ    PLANE_SIZE, BITMAP_BYTES*SCREEN_HEIGHT
        .equ    FIRE_SIZE, PLANE_SIZE*FIRE_PLANES
        .equ    PICTURE_SIZE, PLANE_SIZE*PICTURE_PLANES
        .equ    FIRE_OFFSET, FIRE_Y*BITMAP_BYTES+FIRE_X/8
        .equ    COLOUR_COUNT, 256
        .equ    FIELDS_PER_FRAME, 2     | 25 flame frames per second
        .equ    KEY_Q, 0x10
        .equ    KEY_F9, 0x58
        .equ    KEY_F10, 0x59

        .equ    SPARK_COUNT, 24
        .equ    SPARK_X, 0              | 16.16 bitmap coordinates
        .equ    SPARK_Y, 4
        .equ    SPARK_SPEED_X, 8        | 16.16 pixels per frame
        .equ    SPARK_SPEED_Y, 12
        .equ    SPARK_LIFE, 16          | frames; 0: waits to be born
        .equ    SPARK_SIZE, 18

        .equ    CRACKLE_WAIT, 0         | fields until the next one
        .equ    CRACKLE_STATE_SIZE, 2

        .struct 0
exec_base:      .struct .+4
gfx_base:       .struct .+4
wb_message:     .struct .+4
old_view:       .struct .+4
old_vbr:        .struct .+4
old_vector:     .struct .+4
old_dmacon:     .struct .+2
old_intena:     .struct .+2
old_filter:     .struct .+2
chip_memory:    .struct .+4
picture_planes: .struct .+4
fire_buffers:   .struct .+8             | the two buffers for the fire
screen_lists:   .struct .+8             | the copper list for each of them
colour_lists:   .struct .+4             | copper lists, one per brightness
random_seed:    .struct .+4
frame:          .struct .+2
hidden:         .struct .+2             | the buffer that is not visible, 0 or 1
fields:         .struct .+2             | counts up in the interrupt
shown_at:       .struct .+2
light:          .struct .+2             | brightness the room should have
light_now:      .struct .+2             | and the one it has
| Only used by the Workbench version, see workbench.s
intuition_base: .struct .+4
problem:        .struct .+4             | what to tell the user if the next step fails
details:        .struct .+5*4           | text and numbers for this message
screen:         .struct .+4
window:         .struct .+4
screen_buffers: .struct .+8
bitmap_pointers: .struct .+8            | the bitmaps of the two buffers
colour_tables:  .struct .+4             | for LoadRGB32, one per brightness
safe_port:      .struct .+4             | says when the old buffer is free
audio_port:     .struct .+4
audio_open:     .struct .+1             | the sound channels are ours
interrupt_on:   .struct .+1
aga_enabled:    .struct .+2             | not zero if it was switched off before
old_chip_rev:   .struct .+4
late:           .struct .+2             | frames in a row that took too long

spark_burst:    .struct .+2             | frames in which many sparks are born
longest_time:   .struct .+2             | only used by the timing build
pace:           .struct .+2             | see video.i
pace_rest:      .struct .+2
ntsc:           .struct .+1             | not zero: 60 fields per second, 240 lines
field_of_six:   .struct .+1
quit:           .struct .+1
muted:          .struct .+1
crackles:       .struct .+2*CRACKLE_STATE_SIZE
sparks:         .struct .+SPARK_COUNT*SPARK_SIZE
stars:          .struct .+STAR_COUNT*2  | see stars.i
VARIABLES_SIZE:

        .section .bss
        .balign 4
variables:
        .space  VARIABLES_SIZE
