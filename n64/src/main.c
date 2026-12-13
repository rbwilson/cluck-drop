// Cluck Drop for the Nintendo 64: first milestone.
//
// Boots, shows Cluck on the quadcopter over a low-poly farm field with
// bullseye targets, and lets you fly: the stick flies forward and back and
// turns, C-up and C-down climb and descend. Built with libdragon (preview).

#include <math.h>
#include <libdragon.h>
#include <GL/gl.h>
#include <GL/gl_integration.h>
#include <model64.h>

#define FONT_HUD 1

// World size: the field runs from -WORLD to +WORLD on X and Z.
#define WORLD 60.0f
#define GRID 16
#define NUM_TARGETS 8

static const float SKY[4] = {0.55f, 0.78f, 0.96f, 1.0f};

typedef struct { float x, z; } target_t;

static const target_t targets[NUM_TARGETS] = {
    {12, 18}, {-20, 10}, {28, -14}, {-8, -26},
    {-34, -8}, {6, 40}, {38, 24}, {-26, 34},
};

static model64_t *copter;
static model64_node_t *props[4];
static GLuint world_list;

// Player state
static float px, py, pz;      // position
static float heading;         // radians, 0 = facing +Z
static float speed;           // forward speed, metres per second
static float vspeed;          // climb speed
static float turn_rate;       // radians per second
static float prop_angle;

// Camera state
static float cx, cy, cz;

// Title screen: until Start is pressed the copter flies itself.
static bool attract = true;
static float clock_s;

static float ground_height(float x, float z)
{
    // Gentle rolling hills, low enough that you can fly over everything.
    return 2.2f * sinf(x * 0.09f) * cosf(z * 0.07f)
         + 1.4f * sinf((x + z) * 0.05f + 1.3f)
         - 0.8f;
}

static float clampf(float v, float lo, float hi)
{
    return v < lo ? lo : (v > hi ? hi : v);
}

static float approach(float v, float target, float rate, float dt)
{
    float k = 1.0f - expf(-rate * dt);
    return v + (target - v) * k;
}

static void ground_vertex(float x, float z, float shade)
{
    float h = ground_height(x, z);
    // Brighter on the hill tops, like the web version's grass.
    float lift = clampf((h + 3.0f) / 8.0f, 0.0f, 1.0f) * 0.12f;
    glColor3f((0.30f + lift) * shade, (0.72f + lift) * shade, (0.22f + lift * 0.5f) * shade);
    glVertex3f(x, h, z);
}

static void build_ground(void)
{
    const float step = (2.0f * WORLD) / GRID;
    glBegin(GL_TRIANGLES);
    for (int i = 0; i < GRID; i++) {
        for (int j = 0; j < GRID; j++) {
            float x0 = -WORLD + i * step, x1 = x0 + step;
            float z0 = -WORLD + j * step, z1 = z0 + step;
            // A soft checkerboard, the N64 classic.
            float shade = ((i + j) & 1) ? 1.0f : 0.90f;
            ground_vertex(x0, z0, shade);
            ground_vertex(x0, z1, shade);
            ground_vertex(x1, z1, shade);
            ground_vertex(x0, z0, shade);
            ground_vertex(x1, z1, shade);
            ground_vertex(x1, z0, shade);
        }
    }
    glEnd();

    // A skirt from the edge of the field out into the fog, so the world
    // never visibly ends.
    const float far = WORLD * 4.0f;
    glBegin(GL_TRIANGLES);
    for (int side = 0; side < 4; side++) {
        for (int k = 0; k < GRID; k++) {
            float a0 = -WORLD + k * step, a1 = a0 + step;
            float ex0, ez0, ex1, ez1;   // edge points
            switch (side) {
            case 0: ex0 = a0; ez0 = -WORLD; ex1 = a1; ez1 = -WORLD; break;
            case 1: ex0 = WORLD; ez0 = a0; ex1 = WORLD; ez1 = a1; break;
            case 2: ex0 = a1; ez0 = WORLD; ex1 = a0; ez1 = WORLD; break;
            default: ex0 = -WORLD; ez0 = a1; ex1 = -WORLD; ez1 = a0; break;
            }
            float s0 = far / WORLD, s1 = far / WORLD;
            glColor3f(0.30f, 0.72f, 0.22f);
            glVertex3f(ex0, ground_height(ex0, ez0), ez0);
            glVertex3f(ex1, ground_height(ex1, ez1), ez1);
            glVertex3f(ex1 * s1, -1.0f, ez1 * s1);
            glVertex3f(ex0, ground_height(ex0, ez0), ez0);
            glVertex3f(ex1 * s1, -1.0f, ez1 * s1);
            glVertex3f(ex0 * s0, -1.0f, ez0 * s0);
        }
    }
    glEnd();
}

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

static void build_targets(void)
{
    // Bullseyes sit on a low wooden stump, like the web version's targets.
    static const float rings[4][4] = {
        {2.4f, 0.85f, 0.16f, 0.12f},  // red
        {1.75f, 0.98f, 0.96f, 0.90f}, // white
        {1.1f, 0.85f, 0.16f, 0.12f},  // red
        {0.5f, 0.99f, 0.82f, 0.10f},  // yellow centre
    };
    for (int t = 0; t < NUM_TARGETS; t++) {
        float x = targets[t].x, z = targets[t].z;
        float y = ground_height(x, z) + 0.6f;

        // Stump sides
        glColor3f(0.55f, 0.36f, 0.20f);
        glBegin(GL_TRIANGLE_STRIP);
        for (int s = 0; s <= 12; s++) {
            float a = s * (2.0f * (float)M_PI / 12);
            float dx = cosf(a) * 2.5f, dz = sinf(a) * 2.5f;
            glVertex3f(x + dx, y - 1.6f, z + dz);
            glVertex3f(x + dx, y, z + dz);
        }
        glEnd();

        for (int r = 0; r < 4; r++) {
            glColor3f(rings[r][1], rings[r][2], rings[r][3]);
            disc(x, y + 0.08f + r * 0.08f, z, rings[r][0], 16);
        }
    }
}

static void build_world(void)
{
    world_list = glGenLists(1);
    glNewList(world_list, GL_COMPILE);
    glDisable(GL_LIGHTING);
    glDisable(GL_CULL_FACE);
    build_ground();
    build_targets();
    glEndList();
}

static void setup_gl(void)
{
    float aspect = (float)display_get_width() / (float)display_get_height();
    float near = 1.0f, far = 200.0f;

    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glFrustum(-near * aspect * 0.75f, near * aspect * 0.75f, -near * 0.75f, near * 0.75f, near, far);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    static const GLfloat ambient[] = {0.62f, 0.62f, 0.62f, 1.0f};
    static const GLfloat sun[] = {0.62f, 0.60f, 0.54f, 1.0f};
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, ambient);
    glEnable(GL_LIGHT0);
    glLightfv(GL_LIGHT0, GL_DIFFUSE, sun);
    glEnable(GL_NORMALIZE);
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE);
    glEnable(GL_COLOR_MATERIAL);

    // Distance fog into the sky colour: the N64 look, and it hides the edge.
    glFogf(GL_FOG_START, 45.0f);
    glFogf(GL_FOG_END, 120.0f);
    glFogfv(GL_FOG_COLOR, SKY);
    glEnable(GL_FOG);

    glEnable(GL_DEPTH_TEST);
    glDisable(GL_TEXTURE_2D);
}

static void reset_player(void)
{
    heading = 0.6f;
    px = -6.0f; pz = -14.0f;
    py = ground_height(px, pz) + 9.0f;
    speed = vspeed = turn_rate = 0.0f;
    cx = px - sinf(heading) * 7.0f;
    cz = pz - cosf(heading) * 7.0f;
    cy = py + 2.8f;
}

static void update(float dt, joypad_inputs_t in)
{
    float sx, sy, climb;
    if (attract) {
        // Autopilot: circle the field about 30 m out, weaving a little,
        // holding about 8 m above the ground.
        float radius = 30.0f + 8.0f * sinf(clock_s * 0.25f);
        float out = atan2f(px, pz);                     // heading pointing away from the centre
        float dist = sqrtf(px * px + pz * pz);
        float want_heading = out + (float)M_PI * 0.5f   // tangent, flying anticlockwise...
                           + clampf((dist - radius) * 0.04f, -0.6f, 0.6f);  // ...pulled onto the circle
        float diff = remainderf(want_heading - heading, 2.0f * (float)M_PI);
        sx = clampf(-diff * 1.5f, -1, 1);
        sy = 0.7f;
        float want = ground_height(px, pz) + 8.0f;
        climb = clampf((want - py) * 0.4f, -1, 1);
    } else {
        // Stick with a small dead zone, scaled to -1..1.
        sx = in.stick_x / 80.0f;
        sy = in.stick_y / 80.0f;
        if (fabsf(sx) < 0.12f) sx = 0;
        if (fabsf(sy) < 0.12f) sy = 0;
        sx = clampf(sx, -1, 1);
        sy = clampf(sy, -1, 1);
        climb = (in.btn.c_up ? 1.0f : 0.0f) - (in.btn.c_down ? 1.0f : 0.0f);
    }

    speed = approach(speed, sy * 14.0f, 2.5f, dt);
    turn_rate = approach(turn_rate, -sx * 1.8f, 6.0f, dt);
    vspeed = approach(vspeed, climb * 7.0f, 4.0f, dt);

    heading += turn_rate * dt;
    px += sinf(heading) * speed * dt;
    pz += cosf(heading) * speed * dt;
    py += vspeed * dt;

    px = clampf(px, -WORLD + 4, WORLD - 4);
    pz = clampf(pz, -WORLD + 4, WORLD - 4);
    float floor = ground_height(px, pz) + 1.4f;
    py = clampf(py, floor, 40.0f);

    // Propellers spin faster when climbing or moving.
    prop_angle += dt * (22.0f + fabsf(speed) * 0.8f + vspeed * 1.5f);

    // Chase camera: behind and above, smoothed.
    float tx = px - sinf(heading) * 7.0f;
    float tz = pz - cosf(heading) * 7.0f;
    float ty = py + 2.8f;
    cx = approach(cx, tx, 4.0f, dt);
    cy = approach(cy, ty, 4.0f, dt);
    cz = approach(cz, tz, 4.0f, dt);
    float cam_floor = ground_height(cx, cz) + 1.0f;
    if (cy < cam_floor) cy = cam_floor;
}

static void look_at(float ex, float ey, float ez, float lx, float ly, float lz)
{
    // gluLookAt with an up vector of +Y.
    float fx = lx - ex, fy = ly - ey, fz = lz - ez;
    float fl = sqrtf(fx * fx + fy * fy + fz * fz);
    fx /= fl; fy /= fl; fz /= fl;
    float sx = -fz, sz = fx;            // f x up
    float sl = sqrtf(sx * sx + sz * sz);
    sx /= sl; sz /= sl;
    float ux = -sz * fy, uy = sz * fx - sx * fz, uz = sx * fy;  // s x f
    GLfloat m[16] = {
        sx, ux, -fx, 0,
        0,  uy, -fy, 0,
        sz, uz, -fz, 0,
        0,  0,  0,   1,
    };
    glMultMatrixf(m);
    glTranslatef(-ex, -ey, -ez);
}

static void draw_shadow(void)
{
    float gy = ground_height(px, pz) + 0.05f;
    float h = py - gy;
    float r = clampf(1.3f - h * 0.02f, 0.6f, 1.3f);
    glDisable(GL_LIGHTING);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    glColor4f(0.05f, 0.18f, 0.05f, 0.45f);
    disc(px, gy, pz, r, 12);
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

static void draw_copter(void)
{
    // Lean into the motion like the web version: nose down when flying
    // forward, bank into turns.
    float pitch = clampf(speed / 14.0f, -1, 1) * 14.0f;
    float roll = clampf(turn_rate / 1.8f, -1, 1) * 16.0f;

    for (int i = 0; i < 4; i++) {
        if (!props[i]) continue;
        float a = prop_angle * ((i == 0 || i == 3) ? 1.0f : -1.0f);
        model64_set_node_rot_quat(copter, props[i], 0, sinf(a * 0.5f), 0, cosf(a * 0.5f));
    }

    glPushMatrix();
    glTranslatef(px, py, pz);
    glRotatef(heading * (180.0f / (float)M_PI), 0, 1, 0);
    glRotatef(pitch, 1, 0, 0);
    glRotatef(-roll, 0, 0, 1);
    glScalef(1.2f, 1.2f, 1.2f);
    glEnable(GL_LIGHTING);
    glDisable(GL_CULL_FACE);   // parts of the model are open shells
    model64_draw(copter);
    glDisable(GL_LIGHTING);
    glPopMatrix();
}

static void render(float fps)
{
    surface_t *disp = display_get();
    surface_t *zbuf = display_get_zbuf();
    rdpq_attach(disp, zbuf);
    gl_context_begin();

    glClearColor(SKY[0], SKY[1], SKY[2], 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    look_at(cx, cy, cz, px, py + 0.5f, pz);

    static const GLfloat sun_dir[] = {0.4f, 1.0f, 0.3f, 0.0f};
    glLightfv(GL_LIGHT0, GL_POSITION, sun_dir);

    glCallList(world_list);
    draw_shadow();
    draw_copter();

    gl_context_end();

    if (attract) {
        rdpq_text_printf(NULL, FONT_HUD, 124, 60, "CLUCK DROP");
        rdpq_text_printf(NULL, FONT_HUD, 108, 74, "egg bombs away");
        if (((int)(clock_s * 2.0f)) & 1)
            rdpq_text_printf(NULL, FONT_HUD, 116, 190, "PRESS START");
    } else {
        rdpq_text_printf(NULL, FONT_HUD, 12, 20, "CLUCK DROP  N64 demo");
        rdpq_text_printf(NULL, FONT_HUD, 12, 228, "Height %dm", (int)(py - ground_height(px, pz)));
    }
    rdpq_text_printf(NULL, FONT_HUD, 250, 228, "%2d fps", (int)(fps + 0.5f));

    rdpq_detach_show();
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

    rdpq_font_t *font = rdpq_font_load_builtin(FONT_BUILTIN_DEBUG_MONO);
    rdpq_text_register_font(FONT_HUD, font);

    copter = model64_load("rom:/cluck.model64");
    for (int i = 0; i < 4; i++) {
        char name[8] = {'P', 'r', 'o', 'p', (char)('0' + i), 0};
        props[i] = model64_search_node(copter, name);
    }

    setup_gl();
    build_world();
    reset_player();

    uint32_t last = get_ticks_ms();
    float fps = 0;
    while (1) {
        uint32_t now = get_ticks_ms();
        float dt = (now - last) / 1000.0f;
        last = now;
        if (dt > 0.1f) dt = 0.1f;
        if (dt > 0) fps = approach(fps, 1.0f / dt, 3.0f, dt);

        joypad_poll();
        joypad_inputs_t in = joypad_get_inputs(JOYPAD_PORT_1);
        clock_s += dt;
        if (joypad_get_buttons_pressed(JOYPAD_PORT_1).start) {
            if (attract) attract = false;   // take over mid-flight
            else reset_player();
        }

        update(dt, in);
        render(fps);
    }
}
