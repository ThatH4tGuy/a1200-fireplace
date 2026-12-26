| ============================================================================
|  Hardware registers, as offsets from CUSTOM, and calls of the system
| ============================================================================
        .equ    CUSTOM,   0xdff000
        .equ    CIAA,     0xbfe001
        .equ    CIAA_KEY,     0xbfec01
        .equ    CIAA_ICR,     0xbfed01
        .equ    CIAA_CRA,     0xbfee01
        .equ    CIAB_PRB,     0xbfd100

        .equ    DMACONR,  0x002
        .equ    VHPOSR,   0x006
        .equ    INTENAR,  0x01c
        .equ    LISAID,   0x07c
        .equ    COP1LC,   0x080
        .equ    COP2LC,   0x084
        .equ    COPJMP1,  0x088
        .equ    COPJMP2,  0x08a
        .equ    DIWSTRT,  0x08e
        .equ    DIWSTOP,  0x090
        .equ    DDFSTRT,  0x092
        .equ    DDFSTOP,  0x094
        .equ    DMACON,   0x096
        .equ    INTENA,   0x09a
        .equ    INTREQ,   0x09c
        .equ    AUD0,     0x0a0         | next channel: + 0x10
        .equ    AUD_LC,   0
        .equ    AUD_LEN,  4
        .equ    AUD_PER,  6
        .equ    AUD_VOL,  8
        .equ    BPL1PT,   0x0e0
        .equ    BPLCON0,  0x100
        .equ    BPLCON1,  0x102
        .equ    BPLCON2,  0x104
        .equ    BPLCON3,  0x106
        .equ    BPL1MOD,  0x108
        .equ    BPL2MOD,  0x10a
        .equ    BPLCON4,  0x10c
        .equ    COLOR00,  0x180
        .equ    BEAMCON0, 0x1dc
        .equ    DIWHIGH,  0x1e4
        .equ    FMODE,    0x1fc

| exec.library
        .equ    Supervisor,   -30
        .equ    Forbid,       -132
        .equ    Permit,       -138
        .equ    AllocMem,     -198
        .equ    FreeMem,      -210
        .equ    FindTask,     -294
        .equ    GetMsg,       -372
        .equ    ReplyMsg,     -378
        .equ    WaitPort,     -384
        .equ    CloseLibrary, -414
        .equ    OpenLibrary,  -552
        .equ    ATTN_FLAGS,   296       | in ExecBase
        .equ    PR_MSGPORT,   92        | in the process
        .equ    PR_CLI,       172
        .equ    MEMF_CHIP_CLEAR, 0x10002

| graphics.library
        .equ    LoadView,     -222
        .equ    WaitBlit,     -228
        .equ    WaitTOF,      -270
        .equ    OwnBlitter,   -456
        .equ    DisownBlitter, -462
        .equ    GB_ACTIVIEW,  34        | in GfxBase
        .equ    GB_COPINIT,   38
        .equ    GB_DISPLAYFLAGS, 206
