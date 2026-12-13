# Cluck Drop for the Nintendo 64. Needs libdragon (preview branch) with
# N64_INST pointing at its install. `make` builds cluckdrop.z64.
BUILD_DIR = build
# OpenGL and model64 are libdragon preview APIs.
LIBDRAGON_PREVIEW = 2
include $(N64_INST)/include/n64.mk

src = src/main.c

# Models: each web model is baked (colours into vertices, propellers split
# out) by tools/bake_model.py, then converted by libdragon's mkmodel.
models = cluck
models_conv = $(addprefix filesystem/,$(addsuffix .model64,$(models)))

all: cluckdrop.z64

assets/cluck.glb: ../chicken_copter.glb tools/bake_model.py
	@mkdir -p $(dir $@)
	@echo "    [BAKE] $@"
	@python3 tools/bake_model.py --reduce 0.2 $< $@ > /dev/null

filesystem/%.model64: assets/%.glb
	@mkdir -p $(dir $@)
	@echo "    [MODEL] $@"
	@$(N64_MKMODEL) --compress 1 -o $(dir $@) $<

# The world: the web game's Farm, exported by tools/export/export_world.js into
# data/farm.json.gz, then lit, tiled and simplified by tools/world_build.py.
filesystem/farm.world: data/farm.json.gz tools/world_build.py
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
