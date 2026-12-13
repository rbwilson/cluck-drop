// Cluck Drop for the Nintendo 64.
//
// The world is the web game's own Farm, exported from the running game and
// converted by tools/world_build.py: the same terrain, colours, trees,
// windmill, cottage and farm buildings, with the web game's lighting baked
// into vertex colours. Flight handling and the chase camera use the web
// game's numbers. Built with libdragon (preview).

#include <math.h>
#include <string.h>
#include <libdragon.h>
#include <GL/gl.h>
#include <GL/gl_integration.h>
#include <model64.h>

#define FONT_HUD 1
#define UNITS 16.0f            // world positions are int16 sixteenths of a metre
#define TEX_BITS 8             // texture coordinates have 8 fractional bits

// ---- Values from the web game (index.html) ----
#define MIN_CLEAR 6.0f
#define MAX_ALT 70.0f
#define BOUND 210.0f
#define WATER_Y (-3.0f)
#define MODEL_SCALE 2.4f
#define FOV_Y 62.0f

// ---- N64 budget ----
// The web game fogs from 120 to 420 m. The N64 draws about 75,000 triangles
// a second through libdragon's GL, so the fog comes in closer and distant
// chunks use their simplified version.
#define FOG_NEAR 60.0f
#define FOG_FAR 180.0f
#define LOD_DIST 65.0f
static const float FARM_X = 100.0f, FARM_Z = -112.0f;

// ---- World file (see tools/world_build.py for the layout) ----
typedef struct __attribute__((packed)) {
    int16_t x, y, z, pad;
    int16_t s, t;
    uint8_t r, g, b, a;
} tvert_t;

typedef struct __attribute__((packed)) {
    int16_t x, y, z, pad;
    uint8_t r, g, b, a;
} overt_t;

// A 50 m chunk of the world, recorded as two display lists: full detail
// for near the camera, and a simplified one for the distance.
typedef struct {
    float cx, cz, y0, y1;
    GLuint list[2];
    int tris[2];
} tile_t;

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
    tile_t *tiles;
} world;

static model64_t *copter;
static model64_node_t *props[4];
static sprite_t *grass_sprite;
static GLuint grass_tex;

// ---- Player and camera ----
static float px, py, pz, vx, vy, vz;
static float heading, pitch, roll, prop_angle;
static float cam[3], look[3];
static bool title = true;
static float clock_s;
static int drawn_tiles, drawn_tris;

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

// ---- Loading ----
static float rd_f(const uint8_t **p) { float f; memcpy(&f, *p, 4); *p += 4; return f; }
static uint32_t rd_u32(const uint8_t **p) { uint32_t v; memcpy(&v, *p, 4); *p += 4; return v; }
static uint16_t rd_u16(const uint8_t **p) { uint16_t v; memcpy(&v, *p, 2); *p += 2; return v; }

// Records one level of detail of a chunk: terrain (textured), then scenery.
// Returns where the next block starts.
static const uint8_t *build_list(const uint8_t *q, GLuint *list, int *tris)
{
    const uint8_t *start = q;
    uint16_t nv = rd_u16(&q), ni = rd_u16(&q);
    const tvert_t *tv = (const tvert_t *)q;
    q += nv * sizeof(tvert_t);
    const uint16_t *idx = (const uint16_t *)q;
    q += ni * 2;
    uint16_t no = rd_u16(&q);
    while ((q - start) % 4) q++;        // scenery vertices start word-aligned
    const overt_t *ov = (const overt_t *)q;
    q += no * sizeof(overt_t);
    while ((q - start) % 8) q++;

    *list = glGenLists(1);
    glNewList(*list, GL_COMPILE);
    if (ni) {
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D, grass_tex);
        glEnableClientState(GL_TEXTURE_COORD_ARRAY);
        glVertexPointer(3, GL_HALF_FIXED_N64, sizeof(tvert_t), &tv->x);
        glTexCoordPointer(2, GL_HALF_FIXED_N64, sizeof(tvert_t), &tv->s);
        glColorPointer(4, GL_UNSIGNED_BYTE, sizeof(tvert_t), &tv->r);
        glDrawElements(GL_TRIANGLES, ni, GL_UNSIGNED_SHORT, idx);
        glDisableClientState(GL_TEXTURE_COORD_ARRAY);
        glDisable(GL_TEXTURE_2D);
    }
    if (no) {
        glVertexPointer(3, GL_HALF_FIXED_N64, sizeof(overt_t), &ov->x);
        glColorPointer(4, GL_UNSIGNED_BYTE, sizeof(overt_t), &ov->r);
        glDrawArrays(GL_TRIANGLES, 0, no);
    }
    glEndList();
    *tris = ni / 3 + no / 3;
    return q;
}

static void load_world(const char *path)
{
    int size;
    uint8_t *data = asset_load(path, &size);
    const uint8_t *p = data;
    assertf(memcmp(p, "CDW2", 4) == 0, "bad world file");
    p += 4;
    world.x0 = rd_f(&p); world.step = rd_f(&p); world.extent = rd_f(&p); world.tile = rd_f(&p);
    world.n = rd_u32(&p);
    world.lake_x = rd_f(&p); world.lake_z = rd_f(&p); world.lake_r = rd_f(&p); world.lake_y = rd_f(&p);
    for (int i = 0; i < 3; i++) world.horizon[i] = rd_f(&p);
    world.fog_near = rd_f(&p); world.fog_far = rd_f(&p);
    world.tiles_x = rd_u32(&p);
    int nn = world.n * world.n;
    int16_t *h = malloc(nn * sizeof(int16_t));
    memcpy(h, p, nn * sizeof(int16_t));
    world.height = h;
    p += nn * sizeof(int16_t);
    world.num_targets = rd_u32(&p);
    if (world.num_targets > 16) world.num_targets = 16;
    for (int t = 0; t < world.num_targets; t++)
        for (int k = 0; k < 3; k++) world.targets[t][k] = rd_f(&p);
    while ((p - data) % 8) p++;

    int nt = world.tiles_x * world.tiles_x;
    const uint32_t *offsets = (const uint32_t *)p;
    world.tiles = calloc(nt, sizeof(tile_t));

    glEnableClientState(GL_VERTEX_ARRAY);
    glEnableClientState(GL_COLOR_ARRAY);
    for (int t = 0; t < nt; t++) {
        const uint8_t *q = data + offsets[t];
        tile_t *tile = &world.tiles[t];
        tile->cx = rd_f(&q);
        tile->cz = rd_f(&q);
        tile->y0 = rd_f(&q);
        tile->y1 = rd_f(&q);
        for (int lod = 0; lod < 2; lod++)
            q = build_list(q, &tile->list[lod], &tile->tris[lod]);
    }
    glDisableClientState(GL_COLOR_ARRAY);
    glDisableClientState(GL_VERTEX_ARRAY);
    // The display lists hold their own copy of the vertices.
    free(data);
}

// ---- Drawing helpers ----
static void disc(float x, float y, float z, float radius, int segs)
{
    glBegin(GL_TRIANGLE_FAN);
    glVertex3f(x, y, z);
    for (int s = 0; s <= segs; s++) {
        float a = -s * (2.0f * (float)M_PI / segs);
        glVertex3f(x + cosf(a) * radius, y, z + sinf(a) * radius);
    }
    glEnd();
}

static void draw_target(void)
{
    // A bullseye on a low stump, at the origin. (Drawn directly: recording
    // glBegin/glEnd into a display list hangs the RSP pipeline.)
    static const float rings[4][4] = {
        {4.6f, 0.85f, 0.16f, 0.12f},
        {3.4f, 0.98f, 0.96f, 0.90f},
        {2.2f, 0.85f, 0.16f, 0.12f},
        {1.0f, 0.99f, 0.82f, 0.10f},
    };
    glColor3f(0.55f, 0.36f, 0.20f);
    glBegin(GL_TRIANGLE_STRIP);
    for (int s = 0; s <= 12; s++) {
        float a = s * (2.0f * (float)M_PI / 12);
        glVertex3f(cosf(a) * 4.8f, -1.5f, sinf(a) * 4.8f);
        glVertex3f(cosf(a) * 4.8f, 0.4f, sinf(a) * 4.8f);
    }
    glEnd();
    for (int r = 0; r < 4; r++) {
        glColor3f(rings[r][1], rings[r][2], rings[r][3]);
        disc(0, 0.45f + r * 0.1f, 0, rings[r][0], 18);
    }
}

static void draw_sky(void)
{
    // The web game's sky dome: horizon colour rising to deep blue overhead.
    static const float top[3] = {0x2a / 255.0f, 0x7c / 255.0f, 1.0f};
    const float R = FOG_FAR;
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_FOG);
    glPushMatrix();
    glTranslatef(cam[0], cam[1], cam[2]);
    for (int ring = 0; ring < 4; ring++) {
        float e0 = ring * 0.4f, e1 = (ring + 1) * 0.4f;  // elevation, radians
        float k0 = clampf(sinf(e0) * 1.7f, 0, 1), k1 = clampf(sinf(e1) * 1.7f, 0, 1);
        glBegin(GL_TRIANGLE_STRIP);
        for (int s = 0; s <= 16; s++) {
            float a = s * (2.0f * (float)M_PI / 16);
            glColor3f(world.horizon[0] + (top[0] - world.horizon[0]) * k1,
                      world.horizon[1] + (top[1] - world.horizon[1]) * k1,
                      world.horizon[2] + (top[2] - world.horizon[2]) * k1);
            glVertex3f(cosf(a) * cosf(e1) * R, sinf(e1) * R, sinf(a) * cosf(e1) * R);
            glColor3f(world.horizon[0] + (top[0] - world.horizon[0]) * k0,
                      world.horizon[1] + (top[1] - world.horizon[1]) * k0,
                      world.horizon[2] + (top[2] - world.horizon[2]) * k0);
            glVertex3f(cosf(a) * cosf(e0) * R, sinf(e0) * R - (ring == 0 ? 60.0f : 0), sinf(a) * cosf(e0) * R);
        }
        glEnd();
    }
    glPopMatrix();
    glEnable(GL_FOG);
    glEnable(GL_DEPTH_TEST);
}

static void draw_world(void)
{
    // Chunks inside the view (a box test against the four sides of the view
    // and the fog distance), near ones in full detail.
    float f[3] = {look[0] - cam[0], look[1] - cam[1], look[2] - cam[2]};
    float fl = sqrtf(f[0] * f[0] + f[1] * f[1] + f[2] * f[2]);
    for (int k = 0; k < 3; k++) f[k] /= fl;
    float sl = sqrtf(f[0] * f[0] + f[2] * f[2]);
    float r[3] = {-f[2] / sl, 0, f[0] / sl};                      // camera right
    float u[3] = {r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]};
    float ty = tanf(FOV_Y * 0.5f * (float)M_PI / 180.0f) * 1.05f;
    float tx = ty * (float)display_get_width() / (float)display_get_height();
    float planes[4][3];
    for (int k = 0; k < 3; k++) {
        planes[0][k] = f[k] * tx - r[k];
        planes[1][k] = f[k] * tx + r[k];
        planes[2][k] = f[k] * ty - u[k];
        planes[3][k] = f[k] * ty + u[k];
    }
    float half = world.tile * 0.5f;
    drawn_tiles = drawn_tris = 0;
    for (int t = 0; t < world.tiles_x * world.tiles_x; t++) {
        tile_t *tile = &world.tiles[t];
        float c[3] = {tile->cx - cam[0], (tile->y0 + tile->y1) * 0.5f - cam[1], tile->cz - cam[2]};
        float e[3] = {half, (tile->y1 - tile->y0) * 0.5f + 0.5f, half};
        float dx = fmaxf(0, fabsf(c[0]) - half), dz = fmaxf(0, fabsf(c[2]) - half);
        float d = sqrtf(dx * dx + dz * dz);
        if (d > FOG_FAR) continue;
        bool out = false;
        for (int pl = 0; pl < 4 && !out; pl++) {
            const float *n = planes[pl];
            float reach = c[0] * n[0] + c[1] * n[1] + c[2] * n[2]
                + e[0] * fabsf(n[0]) + e[1] * fabsf(n[1]) + e[2] * fabsf(n[2]);
            out = reach < 0;
        }
        if (out) continue;
        int lod = d > LOD_DIST ? 1 : 0;
        glCallList(tile->list[lod]);
        drawn_tiles++;
        drawn_tris += tile->tris[lod];
    }

    for (int t = 0; t < world.num_targets; t++) {
        glPushMatrix();
        glTranslatef(world.targets[t][0], world.targets[t][1], world.targets[t][2]);
        draw_target();
        glPopMatrix();
    }

    // The lake: a see-through sheet of blue over the lake bed.
    {
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    glColor4f(0.42f, 0.95f, 1.0f, 0.42f);
    disc(world.lake_x, world.lake_y, world.lake_z, world.lake_r, 20);
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
    }
}

static void draw_shadow(void)
{
    float gy = fmaxf(height(px, pz), WATER_Y) + 0.1f;
    float r = clampf(2.2f - (py - gy) * 0.02f, 1.0f, 2.2f);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    glColor4f(0.0f, 0.0f, 0.0f, 0.3f);
    disc(px, gy, pz, r, 12);
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

static void draw_copter(void)
{
    for (int i = 0; i < 4; i++) {
        if (!props[i]) continue;
        float a = prop_angle * ((i == 0 || i == 3) ? 1.0f : -1.0f);
        model64_set_node_rot_quat(copter, props[i], 0, sinf(a * 0.5f), 0, cosf(a * 0.5f));
    }
    glPushMatrix();
    glTranslatef(px, py, pz);
    glRotatef(heading * (180.0f / (float)M_PI), 0, 1, 0);
    glRotatef(pitch * (180.0f / (float)M_PI), 1, 0, 0);
    glRotatef(roll * (180.0f / (float)M_PI), 0, 0, 1);
    glScalef(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE);
    glEnable(GL_LIGHTING);
    model64_draw(copter);
    glDisable(GL_LIGHTING);
    glPopMatrix();
}

static void look_at(const float *e, const float *l)
{
    float fx = l[0] - e[0], fy = l[1] - e[1], fz = l[2] - e[2];
    float fl = sqrtf(fx * fx + fy * fy + fz * fz);
    fx /= fl; fy /= fl; fz /= fl;
    float sx = -fz, sz = fx;
    float sl = sqrtf(sx * sx + sz * sz);
    sx /= sl; sz /= sl;
    float ux = -sz * fy, uy = sz * fx - sx * fz, uz = sx * fy;
    GLfloat m[16] = {sx, ux, -fx, 0, 0, uy, -fy, 0, sz, uz, -fz, 0, 0, 0, 0, 1};
    glMultMatrixf(m);
    glTranslatef(-e[0], -e[1], -e[2]);
}

// ---- Game ----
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

static void render(float fps)
{
    surface_t *disp = display_get();
    surface_t *zbuf = display_get_zbuf();
    rdpq_attach(disp, zbuf);
    gl_context_begin();

    glClearColor(world.horizon[0], world.horizon[1], world.horizon[2], 1);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    look_at(cam, look);

    static const GLfloat sun_dir[] = {80.0f, 120.0f, 50.0f, 0.0f};
    glLightfv(GL_LIGHT0, GL_POSITION, sun_dir);

    draw_sky();
    draw_world();
    draw_shadow();
    draw_copter();

    gl_context_end();

    if (title) {
        rdpq_text_printf(NULL, FONT_HUD, 124, 50, "CLUCK DROP");
        rdpq_text_printf(NULL, FONT_HUD, 108, 64, "egg bombs away");
        if (((int)(clock_s * 2.0f)) & 1)
            rdpq_text_printf(NULL, FONT_HUD, 116, 200, "PRESS START");
    }
    rdpq_text_printf(NULL, FONT_HUD, 8, 224, "%2d fps  %d chunks  %d tris",
                     (int)(fps + 0.5f), drawn_tiles, drawn_tris);
    rdpq_detach_show();
}

static void setup_gl(void)
{
    float aspect = (float)display_get_width() / (float)display_get_height();
    float near = 1.0f, far = FOG_FAR + 40.0f;
    float top = near * tanf(FOV_Y * 0.5f * (float)M_PI / 180.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glFrustum(-top * aspect, top * aspect, -top, top, near, far);
    glMatrixMode(GL_MODELVIEW);

    // Lights for the chicken, close to the web game's hemisphere light and sun.
    static const GLfloat ambient[] = {0.62f, 0.66f, 0.56f, 1};
    static const GLfloat sun[] = {0.8f, 0.76f, 0.65f, 1};
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, ambient);
    glEnable(GL_LIGHT0);
    glLightfv(GL_LIGHT0, GL_DIFFUSE, sun);
    glEnable(GL_NORMALIZE);
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE);
    glEnable(GL_COLOR_MATERIAL);
    glDisable(GL_CULL_FACE);

    GLfloat fog[4] = {world.horizon[0], world.horizon[1], world.horizon[2], 1};
    glFogf(GL_FOG_START, FOG_NEAR);
    glFogf(GL_FOG_END, FOG_FAR);
    glFogfv(GL_FOG_COLOR, fog);
    glEnable(GL_FOG);
    glEnable(GL_DEPTH_TEST);
}

static void setup_grass(void)
{
    grass_sprite = sprite_load("rom:/grass.sprite");
    glGenTextures(1, &grass_tex);
    glBindTexture(GL_TEXTURE_2D, grass_tex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glSpriteTextureN64(GL_TEXTURE_2D, grass_sprite,
                       &(rdpq_texparms_t){.s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE});
}

int main(void)
{
    debug_init_isviewer();
    debug_init_usblog();
    dfs_init(DFS_DEFAULT_LOCATION);
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, 3, GAMMA_NONE, FILTERS_RESAMPLE_ANTIALIAS);
    rdpq_init();
    gl_init();
    joypad_init();
    timer_init();

    // Cluck Drop needs the Expansion Pak (8 MB) for the world.
    if (!is_memory_expanded()) {
        rdpq_font_t *f = rdpq_font_load_builtin(FONT_BUILTIN_DEBUG_MONO);
        rdpq_text_register_font(FONT_HUD, f);
        while (1) {
            surface_t *disp = display_get();
            rdpq_attach_clear(disp, NULL);
            rdpq_text_printf(NULL, FONT_HUD, 40, 110, "Cluck Drop needs the");
            rdpq_text_printf(NULL, FONT_HUD, 40, 124, "N64 Expansion Pak.");
            rdpq_detach_show();
        }
    }

    rdpq_font_t *font = rdpq_font_load_builtin(FONT_BUILTIN_DEBUG_MONO);
    rdpq_text_register_font(FONT_HUD, font);

    copter = model64_load("rom:/cluck.model64");
    for (int i = 0; i < 4; i++) {
        char name[8] = {'P', 'r', 'o', 'p', (char)('0' + i), 0};
        props[i] = model64_search_node(copter, name);
    }

    // Vertex formats for the world: positions in sixteenths of a metre,
    // texture coordinates with TEX_BITS fractional bits.
    glVertexHalfFixedPrecisionN64(4);
    glTexCoordHalfFixedPrecisionN64(TEX_BITS);

    setup_grass();
    load_world("rom:/farm.world");
    setup_gl();
    reset_player();

    uint32_t last = get_ticks_ms();
    float fps = 0;
    while (1) {
        uint32_t now = get_ticks_ms();
        float h = (now - last) / 1000.0f;
        static int frame;
        if ((++frame & 15) == 0)   // frame time to the debug log (ares, flashcarts)
            debugf("frame %lu ms, %d chunks, %d tris\n", (unsigned long)(now - last), drawn_tiles, drawn_tris);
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
        render(fps);
    }
}
