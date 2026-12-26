# make          everything in release/: a folder and a zip for each scene, with
#               the programs, the disk images and README.txt
# make run      starts a disk image in FS-UAE (make run SCENE=campfire)
# make timing   build/SCENE/timing.adf and timing-wb.adf, which show how long a
#               frame takes (see timing.i)
# make clean

SCENES  = fireplace campfire
SCENE   = fireplace

AS      = m68k-linux-gnu-as
OBJCOPY = m68k-linux-gnu-objcopy
PYTHON  = python3
XDFTOOL = xdftool
FSUAE   = fs-uae

PLAYER    = $(wildcard src/player/*)
GENERATOR = $(wildcard src/generator/*.py)
ASFLAGS   = -m68020 --register-prefix-optional --fatal-warnings -Isrc/player

# Files of the generator that only one scene uses
only_fireplace = src/generator/inside.py src/generator/grate.py
only_campfire  = src/generator/campfire.py src/generator/camp.py src/generator/animals.py

all: $(SCENES:%=release/%.zip)

timing: $(SCENES:%=build/%/timing.adf) $(SCENES:%=build/%/timing-wb.adf)

run: release/$(SCENE)/$(SCENE).adf
	$(FSUAE) --amiga-model=A1200 --floppy-drive-0=$(CURDIR)/$<

clean:
	rm -rf build

build/boot.bin: src/boot.s
	mkdir -p build
	$(AS) -m68000 --register-prefix-optional --fatal-warnings -o build/boot.o $<
	$(OBJCOPY) -O binary -j .text build/boot.o $@

# The rules for a scene. $(1): its name, $(2): its title, $(3): files it does not need
define scene_rules
build/$(1)/settings.i: $(filter-out $(3),$(GENERATOR))
	$(PYTHON) src/generator/gen.py $(1) build/$(1)

build/$(1)/player.o: src/player/fireplace.s $(PLAYER) build/$(1)/settings.i
	$(AS) $(ASFLAGS) -Ibuild/$(1) -o $$@ $$<
build/$(1)/player-wb.o: src/player/workbench.s $(PLAYER) build/$(1)/settings.i
	$(AS) $(ASFLAGS) -Ibuild/$(1) -o $$@ $$<
build/$(1)/timing.o: src/player/fireplace.s $(PLAYER) build/$(1)/settings.i
	$(AS) $(ASFLAGS) -Ibuild/$(1) --defsym TIMING=1 -o $$@ $$<
build/$(1)/timing-wb.o: src/player/workbench.s $(PLAYER) build/$(1)/settings.i
	$(AS) $(ASFLAGS) -Ibuild/$(1) --defsym TIMING=1 -o $$@ $$<

release/$(1)/$(1): build/$(1)/player.o src/tools/elf2hunk.py
	mkdir -p $$(@D)
	$(PYTHON) src/tools/elf2hunk.py $$< $$@
release/$(1)/$(1)-wb: build/$(1)/player-wb.o src/tools/elf2hunk.py
	mkdir -p $$(@D)
	$(PYTHON) src/tools/elf2hunk.py $$< $$@
build/$(1)/%: build/$(1)/%.o src/tools/elf2hunk.py
	$(PYTHON) src/tools/elf2hunk.py $$< $$@

release/$(1)/$(1)-wb.info: src/tools/icon.py
	mkdir -p $$(@D)
	$(PYTHON) src/tools/icon.py $(1) $$@

# Not bootable: for the Workbench
release/$(1)/$(1)-wb.adf: release/$(1)/$(1)-wb release/$(1)/$(1)-wb.info
	rm -f $$@
	$(XDFTOOL) $$@ create + format $(2)-WB ffs \
	    + write release/$(1)/$(1)-wb $(2) \
	    + write release/$(1)/$(1)-wb.info $(2).info
	$(XDFTOOL) $$@ list

build/$(1)/startup-sequence: src/startup-sequence build/$(1)/settings.i
	sed 's/Fireplace/$(2)/' $$< >$$@

release/$(1)/$(1).adf: release/$(1)/$(1) build/$(1)/startup-sequence build/boot.bin src/tools/bootblock.py
	$$(call boot_disk,$(1),$(2))
build/$(1)/%.adf: build/$(1)/% build/$(1)/startup-sequence build/boot.bin src/tools/bootblock.py
	$$(call boot_disk,$(1),$(2))

# The download. README.txt is written by hand
release/$(1).zip: $(addprefix release/$(1)/,README.txt $(1).adf $(1)-wb.adf $(1) $(1)-wb $(1)-wb.info)
	cd release/$(1) && zip -X -FS ../$(1).zip $$(notdir $$^)
endef

define boot_disk
	rm -f $@
	$(XDFTOOL) $@ create + format $(2) ffs \
	    + makedir S + write build/$(1)/startup-sequence S/Startup-Sequence \
	    + write $< $(2)
	$(PYTHON) src/tools/bootblock.py $@ build/boot.bin
	$(XDFTOOL) $@ list
endef

$(eval $(call scene_rules,fireplace,Fireplace,$(only_campfire)))
$(eval $(call scene_rules,campfire,Campfire,$(only_fireplace)))

# A disk image is left incomplete if the program does not fit
.DELETE_ON_ERROR:

.SECONDARY:

.PHONY: all timing run clean
