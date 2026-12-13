// Cluck Drop for the Nintendo 64.
//
// The world is the web game's own Farm, exported from the running game and
// converted by tools/world_build.py: the same terrain, colours, trees, barn,
// cottage, windmill and fences, with the web game's lighting baked into the
// vertex colours. Flight handling and the chase camera use the web game's
// numbers. Drawn with Tiny3D on libdragon. Needs the Expansion Pak.

#include <math.h>
#include <string.h>
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>

#define FONT_HUD 1
#define FB_COUNT 3
#define UNITS 16.0f            // world positions are int16 sixteenths of a metre

// ---- Values from the web game (index.html) ----
#define MIN_CLEAR 6.0f
#define MAX_ALT 70.0f
#define BOUND 210.0f
#define WATER_Y (-3.0f)
#define MODEL_SCALE 2.4f
#define FOV_Y 62.0f
static const float FARM_X = 100.0f, FARM_Z = -112.0f;

// ---- N64 budget ----
// The web game fogs from 120 to 420 m. Distant chunks use their simplified
// version; the fog hides where the world stops.
#define FOG_NEAR 90.0f
#define FOG_FAR 260.0f
#define LOD_DIST 90.0f

// A mesh recorded once as a Tiny3D command block (see tools/n64mesh.py).
typedef struct {
    rspq_block_t *block;
    int tris;
} cmesh_t;

// A 50 m chunk of the world: terrain and scenery, near and far versions.
typedef struct {
    float cx, cz, y0, y1;
    cmesh_t ter[2], scn[2];
} chunk_t;

static struct {
    float x0, step, extent, tile;
    int n;
    float lake_x, lake_z, lake_r, lake_y;
    float horizon[3];
    float fog_near, fog_far;
    int tiles_x;
    const int16_t *height;
    int num_targets;
    float targets[16][3];
    chunk_t *chunks;
} world;

typedef struct {
    float origin[3];
    float scale;
    cmesh_t mesh;
} part_t;

static part_t parts[5];            // Body, Prop0..Prop3
static int num_parts;
static sprite_t *grass;
static cmesh_t sky_mesh, lake_mesh, shadow_mesh;

static T3DViewport viewport;
static T3DMat4FP *world_mat;       // world units to metres
static T3DMat4FP *frame_mats;      // per frame: sky, lake, shadow, 5 copter parts
#define MATS_PER_FRAME 8

// ---- Player and camera ----
static float px, py, pz, vx, vy, vz;
static float heading, pitch, roll, prop_angle;
static float cam[3], look[3];
static bool title = true;
static float clock_s;
static int drawn_chunks, drawn_tris;

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

// Terrain height, bilinear on the web game's 5 m grid.
static float height(float x, float z)
{
    int n = world.n;
    float fx = clampf((x - world.x0) / world.step, 0, n - 1.001f);
    float fz = clampf((z - world.x0) / world.step, 0, n - 1.001f);
    int i = (int)fx, j = (int)fz;
    float tx = fx - i, tz = fz - j;
    const int16_t *h = world.height;
    float a = h[j * n + i] * (1 - tx) + h[j * n + i + 1] * tx;
    float b = h[(j + 1) * n + i] * (1 - tx) + h[(j + 1) * n + i + 1] * tx;
    return (a * (1 - tz) + b * tz) / UNITS;
}

static float flight_floor(float x, float z)
{
    return fmaxf(height(x, z), WATER_Y) + MIN_CLEAR;
}

static float rd_f(const uint8_t **p) { float f; memcpy(&f, *p, 4); *p += 4; return f; }
static uint32_t rd_u32(const uint8_t **p) { uint32_t v; memcpy(&v, *p, 4); *p += 4; return v; }
static uint16_t rd_u16(const uint8_t **p) { uint16_t v; memcpy(&v, *p, 2); *p += 2; return v; }

static void reset_player(void)
{
    // As the web game: above home, heading out toward the middle of the map.
    heading = atan2f(-FARM_X, -FARM_Z);
    px = FARM_X + sinf(heading) * 8;
    pz = FARM_Z + cosf(heading) * 8;
    py = fmaxf(height(FARM_X, FARM_Z), 1.5f) + 16;
    vx = vy = vz = pitch = roll = 0;
    cam[0] = px - sinf(heading) * 20; cam[1] = py + 8; cam[2] = pz - cosf(heading) * 20;
    look[0] = px; look[1] = py; look[2] = pz;
}

static void lerp3(float *a, const float *b, float k)
{
    for (int i = 0; i < 3; i++) a[i] += (b[i] - a[i]) * k;
}

static void update(float h, joypad_inputs_t in)
{
    prop_angle += h * 40.0f;

    if (title) {
        // The web game's menu camera: a slow orbit round the hovering chicken.
        float a = clock_s * 0.15f;
        cam[0] = px + sinf(a) * 13; cam[1] = py + 3.5f; cam[2] = pz + cosf(a) * 13;
        look[0] = px; look[1] = py - 0.5f; look[2] = pz;
        return;
    }

    float sx = in.stick_x / 80.0f, sy = in.stick_y / 80.0f;
    if (fabsf(sx) < 0.12f) sx = 0;
    if (fabsf(sy) < 0.12f) sy = 0;
    float turn = -clampf(sx, -1, 1), fwd = clampf(sy, -1, 1);
    float lift = (in.btn.c_up ? 1.0f : 0.0f) - (in.btn.c_down ? 1.0f : 0.0f);

    // Flight, with the web game's numbers.
    heading += turn * 1.8f * h;
    float fx = sinf(heading), fz = cosf(heading);
    vx += fx * fwd * 26 * h; vz += fz * fwd * 26 * h;
    float drag = expf(-1.6f * h);
    vx *= drag; vz *= drag;
    vy += (lift * 11 - vy) * fminf(1, 4 * h);
    px += vx * h; py += vy * h; pz += vz * h;
    float floor = flight_floor(px, pz);
    if (py < floor) { py += (floor - py) * fminf(1, 10 * h); vy = fmaxf(0, vy); }
    if (py > MAX_ALT) { py = MAX_ALT; vy = fminf(0, vy); }
    float r = sqrtf(px * px + pz * pz);
    if (r > BOUND) {
        px *= BOUND / r; pz *= BOUND / r;
        float rv = (vx * px + vz * pz) / BOUND;
        if (rv > 0) { vx -= px / BOUND * rv; vz -= pz / BOUND * rv; }
    }
    float spd = sqrtf(vx * vx + vz * vz);
    pitch += (fwd * 0.3f - pitch) * fminf(1, 5 * h);
    roll += (-turn * 0.38f * clampf(spd / 8, 0.3f, 1) - roll) * fminf(1, 5 * h);

    // The web game's chase camera: 15 back, 7 up, looking ahead and down.
    float agl = py - fmaxf(height(px, pz), WATER_Y);
    float want[3] = {px - fx * 15, py + 7, pz - fz * 15};
    float lk[3] = {px + fx * 9, py - 5 - clampf(agl * 0.25f, 0, 10), pz + fz * 9};
    lerp3(cam, want, 1 - expf(-4 * h));
    float cg = height(cam[0], cam[2]) + 3;
    if (cam[1] < cg) cam[1] = cg;
    lerp3(look, lk, 1 - expf(-12 * h));
}

// ---- Loading ----
// Records a packed mesh as a command block. Returns where the next data starts.
static const uint8_t *load_mesh(const uint8_t *p, cmesh_t *m)
{
    uint32_t batches = rd_u32(&p);
    m->tris = rd_u32(&p);
    m->block = NULL;
    if (!batches) return p;
    rspq_block_begin();
    for (uint32_t b = 0; b < batches; b++) {
        uint16_t nv = rd_u16(&p), nt = rd_u16(&p);
        p += 4;
        const T3DVertPacked *verts = (const T3DVertPacked *)p;
        p += ((nv + 1) / 2) * sizeof(T3DVertPacked);
        const uint8_t *idx = p;
        p += (nt * 3 + 7) & ~7;
        t3d_vert_load(verts, 0, nv);
        for (int t = 0; t < nt; t++)
            t3d_tri_draw(idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]);
        t3d_tri_sync();
    }
    m->block = rspq_block_end();
    return p;
}

static void *load_file(const char *path, int *size)
{
    void *data = asset_load(path, size);
    // The RSP reads vertices straight from this memory.
    data_cache_hit_writeback(data, *size);
    return data;
}

static void load_world(const char *path)
{
    int size;
    const uint8_t *data = load_file(path, &size);
    const uint8_t *p = data;
    assertf(memcmp(p, "CDW3", 4) == 0, "bad world file");
    p += 4;
    world.x0 = rd_f(&p); world.step = rd_f(&p); world.extent = rd_f(&p); world.tile = rd_f(&p);
    world.n = rd_u32(&p);
    world.lake_x = rd_f(&p); world.lake_z = rd_f(&p); world.lake_r = rd_f(&p); world.lake_y = rd_f(&p);
    for (int i = 0; i < 3; i++) world.horizon[i] = rd_f(&p);
    world.fog_near = rd_f(&p); world.fog_far = rd_f(&p);
    world.tiles_x = rd_u32(&p);
    world.height = (const int16_t *)p;
    p += world.n * world.n * sizeof(int16_t);
    world.num_targets = rd_u32(&p);
    if (world.num_targets > 16) world.num_targets = 16;
    for (int t = 0; t < world.num_targets; t++)
        for (int k = 0; k < 3; k++) world.targets[t][k] = rd_f(&p);
    while ((p - data) % 8) p++;

    int nt = world.tiles_x * world.tiles_x;
    const uint32_t *offsets = (const uint32_t *)p;
    world.chunks = calloc(nt, sizeof(chunk_t));
    for (int t = 0; t < nt; t++) {
        const uint8_t *q = data + offsets[t];
        chunk_t *c = &world.chunks[t];
        c->cx = rd_f(&q); c->cz = rd_f(&q); c->y0 = rd_f(&q); c->y1 = rd_f(&q);
        for (int lod = 0; lod < 2; lod++) {
            q = load_mesh(q, &c->ter[lod]);
            q = load_mesh(q, &c->scn[lod]);
        }
    }
    // The vertex data stays loaded: the recorded blocks point into it.
}

static void load_model(const char *path)
{
    int size;
    const uint8_t *data = load_file(path, &size);
    const uint8_t *p = data;
    assertf(memcmp(p, "CDM1", 4) == 0, "bad model file");
    p += 4;
    num_parts = rd_u32(&p);
    assertf(num_parts <= 5, "too many parts");
    for (int i = 0; i < num_parts; i++) {
        p += 8;   // name: Body, Prop0..Prop3, in that order
        for (int k = 0; k < 3; k++) parts[i].origin[k] = rd_f(&p);
        parts[i].scale = rd_f(&p);
        p = load_mesh(p, &parts[i].mesh);
    }
}

// ---- Shapes made at start-up: sky dome, lake and shadow discs ----
#define SHAPE_R 1000.0f        // shapes are built at this radius, then scaled

static void set_vert(T3DVertPacked *buf, int i, float x, float y, float z, uint32_t rgba)
{
    int16_t *pos = t3d_vertbuffer_get_pos(buf, i);
    pos[0] = (int16_t)x; pos[1] = (int16_t)y; pos[2] = (int16_t)z;
    *t3d_vertbuffer_get_norm(buf, i) = 0;
    *t3d_vertbuffer_get_color(buf, i) = rgba;
    int16_t *uv = t3d_vertbuffer_get_uv(buf, i);
    uv[0] = uv[1] = 0;
}

static uint32_t rgba_of(float r, float g, float b, float a)
{
    return ((uint32_t)(r * 255) << 24) | ((uint32_t)(g * 255) << 16) | ((uint32_t)(b * 255) << 8) | (uint32_t)(a * 255);
}

static cmesh_t make_disc(uint32_t rgba, int segs)
{
    T3DVertPacked *v = malloc_uncached(sizeof(T3DVertPacked) * ((segs + 2) / 2 + 1));
    set_vert(v, 0, 0, 0, 0, rgba);
    for (int s = 0; s < segs; s++) {
        float a = s * (2.0f * (float)M_PI / segs);
        set_vert(v, s + 1, cosf(a) * SHAPE_R, 0, sinf(a) * SHAPE_R, rgba);
    }
    cmesh_t m = {.tris = segs};
    rspq_block_begin();
    t3d_vert_load(v, 0, segs + 1);
    for (int s = 0; s < segs; s++)
        t3d_tri_draw(0, 1 + (s + 1) % segs, 1 + s);
    t3d_tri_sync();
    m.block = rspq_block_end();
    return m;
}

static cmesh_t make_sky(void)
{
    // The web game's sky dome: horizon colour rising to deep blue overhead.
    static const float top[3] = {0x2a / 255.0f, 0x7c / 255.0f, 1.0f};
    enum { SEGS = 16, RINGS = 5 };
    float elev[RINGS + 1] = {-0.35f, 0.0f, 0.25f, 0.55f, 0.95f, 1.57f};
    cmesh_t m = {.tris = 0};
    rspq_block_begin();
    for (int r = 0; r < RINGS; r++) {
        T3DVertPacked *v = malloc_uncached(sizeof(T3DVertPacked) * (SEGS + 1));
        for (int k = 0; k < 2; k++) {
            float e = elev[r + k];
            float t = clampf(sinf(e) * 1.7f, 0, 1);
            uint32_t c = rgba_of(world.horizon[0] + (top[0] - world.horizon[0]) * t,
                                 world.horizon[1] + (top[1] - world.horizon[1]) * t,
                                 world.horizon[2] + (top[2] - world.horizon[2]) * t, 1);
            for (int s = 0; s < SEGS; s++) {
                float a = s * (2.0f * (float)M_PI / SEGS);
                set_vert(v, k * SEGS + s, cosf(a) * cosf(e) * SHAPE_R, sinf(e) * SHAPE_R,
                         sinf(a) * cosf(e) * SHAPE_R, c);
            }
        }
        t3d_vert_load(v, 0, SEGS * 2);
        for (int s = 0; s < SEGS; s++) {
            int a0 = s, a1 = (s + 1) % SEGS;
            t3d_tri_draw(a0, a1, SEGS + a0);
            t3d_tri_draw(a1, SEGS + a1, SEGS + a0);
            m.tris += 2;
        }
        t3d_tri_sync();
    }
    m.block = rspq_block_end();
    return m;
}

// ---- Drawing ----
static T3DMat4FP *frame_mat(int frame, int i) { return &frame_mats[frame * MATS_PER_FRAME + i]; }

static void place(T3DMat4FP *out, float x, float y, float z, float scale)
{
    t3d_mat4fp_from_srt_euler(out, (float[3]){scale, scale, scale}, (float[3]){0, 0, 0}, (float[3]){x, y, z});
}

static void draw_world(void)
{
    const T3DFrustum *fr = &viewport.viewFrustum;
    float half = world.tile * 0.5f;
    static uint8_t lod_of[14 * 14 + 64];
    int nt = world.tiles_x * world.tiles_x;
    drawn_chunks = drawn_tris = 0;
    for (int t = 0; t < nt; t++) {
        chunk_t *c = &world.chunks[t];
        lod_of[t] = 0xFF;
        float dx = fmaxf(0, fabsf(c->cx - cam[0]) - half), dz = fmaxf(0, fabsf(c->cz - cam[2]) - half);
        float d = sqrtf(dx * dx + dz * dz);
        if (d > FOG_FAR) continue;
        T3DVec3 lo = {{c->cx - half, c->y0 - 0.5f, c->cz - half}};
        T3DVec3 hi = {{c->cx + half, c->y1 + 0.5f, c->cz + half}};
        if (!t3d_frustum_vs_aabb(fr, &lo, &hi)) continue;
        lod_of[t] = d > LOD_DIST ? 1 : 0;
        drawn_chunks++;
        drawn_tris += c->ter[lod_of[t]].tris + c->scn[lod_of[t]].tris;
    }

    t3d_matrix_push(world_mat);
    // Terrain: grass texture tinted by the baked colours.
    rdpq_mode_combiner(RDPQ_COMBINER_TEX_SHADE);
    rdpq_mode_filter(FILTER_BILINEAR);
    rdpq_sprite_upload(TILE0, grass, &(rdpq_texparms_t){.s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE});
    t3d_state_set_drawflags(T3D_FLAG_DEPTH | T3D_FLAG_SHADED | T3D_FLAG_TEXTURED | T3D_FLAG_NO_LIGHT);
    for (int t = 0; t < nt; t++)
        if (lod_of[t] != 0xFF && world.chunks[t].ter[lod_of[t]].block)
            rspq_block_run(world.chunks[t].ter[lod_of[t]].block);
    // Scenery: baked colours only.
    rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    t3d_state_set_drawflags(T3D_FLAG_DEPTH | T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    for (int t = 0; t < nt; t++)
        if (lod_of[t] != 0xFF && world.chunks[t].scn[lod_of[t]].block)
            rspq_block_run(world.chunks[t].scn[lod_of[t]].block);
    t3d_matrix_pop(1);
}

static void draw_sky(int frame)
{
    rdpq_mode_zbuf(false, false);
    rdpq_mode_fog(0);
    t3d_fog_set_enabled(false);
    rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    place(frame_mat(frame, 0), cam[0], cam[1], cam[2], (FOG_FAR + 20) / SHAPE_R);
    t3d_matrix_push(frame_mat(frame, 0));
    rspq_block_run(sky_mesh.block);
    t3d_matrix_pop(1);
}

static void draw_translucent(int frame)
{
    // Lake and shadow: see-through, depth-tested but not written.
    rdpq_mode_zbuf(true, false);
    rdpq_mode_combiner(RDPQ_COMBINER1((0, 0, 0, SHADE), (0, 0, 0, PRIM)));
    rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    t3d_state_set_drawflags(T3D_FLAG_DEPTH | T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);

    rdpq_set_prim_color(RGBA32(0, 0, 0, 107));      // the web lake's .42 opacity
    place(frame_mat(frame, 1), world.lake_x, world.lake_y, world.lake_z, world.lake_r / SHAPE_R);
    t3d_matrix_push(frame_mat(frame, 1));
    rspq_block_run(lake_mesh.block);
    t3d_matrix_pop(1);

    float gy = fmaxf(height(px, pz), WATER_Y) + 0.15f;
    float r = clampf(2.2f - (py - gy) * 0.02f, 1.0f, 2.2f);
    rdpq_set_prim_color(RGBA32(0, 0, 0, 77));
    place(frame_mat(frame, 2), px, gy, pz, r / SHAPE_R);
    t3d_matrix_push(frame_mat(frame, 2));
    rspq_block_run(shadow_mesh.block);
    t3d_matrix_pop(1);
    rdpq_mode_blender(0);
    rdpq_mode_zbuf(true, true);
}

static void quat_axis(T3DQuat *q, float x, float y, float z, float angle)
{
    t3d_quat_from_rotation(q, (float[3]){x, y, z}, angle);
}

static void draw_copter(int frame)
{
    // Orientation as in the web game: heading, then pitch, then roll.
    T3DQuat qy, qx, qz, qyx, q;
    quat_axis(&qy, 0, 1, 0, heading);
    quat_axis(&qx, 1, 0, 0, pitch);
    quat_axis(&qz, 0, 0, 1, roll);
    t3d_quat_mul(&qyx, &qy, &qx);
    t3d_quat_mul(&q, &qyx, &qz);
    T3DMat4 body;
    t3d_mat4_from_srt(&body, (float[3]){MODEL_SCALE, MODEL_SCALE, MODEL_SCALE}, q.v, (float[3]){px, py, pz});

    // Lights like the web game's: hemisphere (as ambient) and the sun.
    t3d_light_set_ambient((uint8_t[4]){150, 160, 135, 255});
    t3d_light_set_directional(0, (uint8_t[4]){205, 194, 166, 255}, &(T3DVec3){{80.0f / 152.3f, 120.0f / 152.3f, 50.0f / 152.3f}});
    t3d_light_set_count(1);
    rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    t3d_state_set_drawflags(T3D_FLAG_DEPTH | T3D_FLAG_SHADED);

    for (int i = 0; i < num_parts; i++) {
        part_t *pt = &parts[i];
        T3DMat4FP *m = frame_mat(frame, 3 + i);
        float s = MODEL_SCALE * pt->scale;
        if (i == 0) {
            t3d_mat4fp_from_srt(m, (float[3]){s, s, s}, q.v, (float[3]){px, py, pz});
        } else {
            // A propeller spins about its own hub; neighbours turn opposite ways.
            T3DVec4 hub;
            t3d_mat4_mul_vec3(&hub, &body, &(T3DVec3){{pt->origin[0], pt->origin[1], pt->origin[2]}});
            T3DQuat spin, qp;
            quat_axis(&spin, 0, 1, 0, prop_angle * ((i == 1 || i == 4) ? 1.0f : -1.0f));
            t3d_quat_mul(&qp, &q, &spin);
            t3d_mat4fp_from_srt(m, (float[3]){s, s, s}, qp.v, (float[3]){hub.v[0], hub.v[1], hub.v[2]});
        }
        t3d_matrix_push(m);
        rspq_block_run(pt->mesh.block);
        t3d_matrix_pop(1);
    }
}

static void render(int frame, float fps)
{
    rdpq_attach(display_get(), display_get_zbuf());
    t3d_frame_start();
    t3d_viewport_set_projection(&viewport, T3D_DEG_TO_RAD(FOV_Y), 1.0f, FOG_FAR + 40.0f);
    t3d_viewport_look_at(&viewport, &(T3DVec3){{cam[0], cam[1], cam[2]}},
                         &(T3DVec3){{look[0], look[1], look[2]}}, &(T3DVec3){{0, 1, 0}});
    t3d_viewport_attach(&viewport);

    color_t horizon = RGBA32((int)(world.horizon[0] * 255), (int)(world.horizon[1] * 255), (int)(world.horizon[2] * 255), 255);
    t3d_screen_clear_color(horizon);
    t3d_screen_clear_depth();
    t3d_light_set_count(0);

    draw_sky(frame);

    rdpq_mode_zbuf(true, true);
    rdpq_mode_fog(RDPQ_FOG_STANDARD);
    rdpq_set_fog_color(horizon);
    t3d_fog_set_range(FOG_NEAR, FOG_FAR);
    t3d_fog_set_enabled(true);
    draw_world();
    draw_copter(frame);
    draw_translucent(frame);

    if (title) {
        rdpq_text_printf(NULL, FONT_HUD, 124, 50, "CLUCK DROP");
        rdpq_text_printf(NULL, FONT_HUD, 108, 64, "egg bombs away");
        if (((int)(clock_s * 2.0f)) & 1)
            rdpq_text_printf(NULL, FONT_HUD, 116, 200, "PRESS START");
    }
    rdpq_text_printf(NULL, FONT_HUD, 8, 224, "%2d fps  %d chunks  %d tris",
                     (int)(fps + 0.5f), drawn_chunks, drawn_tris);
    rdpq_detach_show();
}

int main(void)
{
    debug_init_isviewer();
    debug_init_usblog();
    asset_init_compression(2);
    dfs_init(DFS_DEFAULT_LOCATION);
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FB_COUNT, GAMMA_NONE, FILTERS_RESAMPLE_ANTIALIAS);
    rdpq_init();
    joypad_init();
    timer_init();

    rdpq_font_t *font = rdpq_font_load_builtin(FONT_BUILTIN_DEBUG_MONO);
    rdpq_text_register_font(FONT_HUD, font);

    // Cluck Drop needs the Expansion Pak (8 MB) for the world.
    if (!is_memory_expanded()) {
        while (1) {
            rdpq_attach_clear(display_get(), NULL);
            rdpq_text_printf(NULL, FONT_HUD, 40, 110, "Cluck Drop needs the");
            rdpq_text_printf(NULL, FONT_HUD, 40, 124, "N64 Expansion Pak.");
            rdpq_detach_show();
        }
    }

    t3d_init((T3DInitParams){});
    viewport = t3d_viewport_create_buffered(FB_COUNT);

    grass = sprite_load("rom:/grass.sprite");
    load_model("rom:/cluck.mesh");
    load_world("rom:/farm.world");
    world_mat = malloc_uncached(sizeof(T3DMat4FP));
    place(world_mat, 0, 0, 0, 1.0f / UNITS);
    frame_mats = malloc_uncached(sizeof(T3DMat4FP) * MATS_PER_FRAME * FB_COUNT);
    sky_mesh = make_sky();
    lake_mesh = make_disc(rgba_of(0x5c / 255.0f, 0xc0 / 255.0f, 0xf6 / 255.0f, 1), 24);
    shadow_mesh = make_disc(rgba_of(0, 0, 0, 1), 12);
    reset_player();

    uint32_t last = get_ticks_ms();
    float fps = 0;
    for (int frame = 0;; frame = (frame + 1) % FB_COUNT) {
        uint32_t now = get_ticks_ms();
        float h = (now - last) / 1000.0f;
        static int count;
        if ((++count & 15) == 0)   // frame time to the debug log (ares, flashcarts)
            debugf("frame %lu ms, %d chunks, %d tris\n", (unsigned long)(now - last), drawn_chunks, drawn_tris);
        last = now;
        if (h > 0.1f) h = 0.1f;
        if (h > 0) fps += (1.0f / h - fps) * (1 - expf(-3 * h));
        clock_s += h;

        joypad_poll();
        joypad_inputs_t in = joypad_get_inputs(JOYPAD_PORT_1);
        if (joypad_get_buttons_pressed(JOYPAD_PORT_1).start) {
            title = false;
            reset_player();
        }
        update(h, in);
        render(frame, fps);
    }
}
