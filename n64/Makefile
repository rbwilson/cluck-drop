# Cluck Drop for the Nintendo 64. Needs libdragon (preview branch) with
# N64_INST pointing at its install, and Tiny3D built, with T3D_INST pointing
# at it. `make` builds cluckdrop.z64.
BUILD_DIR = build
T3D_INST ?= $(N64_INST)/../tiny3d
include $(N64_INST)/include/n64.mk
include $(T3D_INST)/t3d.mk

N64_CFLAGS += -std=gnu2x -O2

src = src/main.c

# Models: each web model is baked (colours into vertices, propellers split
# out) by tools/bake_model.py, then packed for Tiny3D by tools/model_build.py.
models = cluck
models_conv = $(addprefix filesystem/,$(addsuffix .mesh,$(models)))

all: cluckdrop.z64

assets/cluck.glb: ../chicken_copter.glb tools/bake_model.py
	@mkdir -p $(dir $@)
	@echo "    [BAKE] $@"
	@python3 tools/bake_model.py --reduce 0.4 $< $@ > /dev/null

filesystem/%.mesh: assets/%.glb tools/model_build.py tools/n64mesh.py
	@mkdir -p $(dir $@)
	@echo "    [MODEL] $@"
	@python3 tools/model_build.py $< $@ > /dev/null

# The world: the web game's Farm, exported by tools/export/export_world.js into
# data/farm.json.gz, then lit, tiled and simplified by tools/world_build.py.
filesystem/farm.world: data/farm.json.gz tools/world_build.py tools/n64mesh.py
	@mkdir -p $(dir $@)
	@echo "    [WORLD] $@"
	@python3 tools/world_build.py $< $@ > /dev/null

assets/grass.png: tools/make_grass.py
	@mkdir -p $(dir $@)
	@python3 $< $@

filesystem/grass.sprite: assets/grass.png
	@mkdir -p $(dir $@)
	@echo "    [SPRITE] $@"
	@$(N64_MKSPRITE) -f RGBA16 -o $(dir $@) $<

$(BUILD_DIR)/cluckdrop.dfs: $(models_conv) filesystem/farm.world filesystem/grass.sprite
$(BUILD_DIR)/cluckdrop.elf: $(src:%.c=$(BUILD_DIR)/%.o)

cluckdrop.z64: N64_ROM_TITLE = "Cluck Drop"
cluckdrop.z64: $(BUILD_DIR)/cluckdrop.dfs

clean:
	rm -rf $(BUILD_DIR) filesystem cluckdrop.z64

-include $(wildcard $(BUILD_DIR)/*.d $(BUILD_DIR)/src/*.d)

.PHONY: all clean
