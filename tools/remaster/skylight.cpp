// Offline Embree bake of an outdoor area's skylight and bounced sunlight.
// The protocol is shared with dantooine_light.py. The sun's direct light is
// left out, because the renderer adds it with real shadows.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

struct V { float x, y, z; };
struct Tri { uint32_t a, b, c; };
struct Uv { float u, v; };
// `cover` is the chance that a ray hits, which is below 1 for leaves.
struct Skin { V albedo, glow; float cover; int32_t map; };
struct Map { uint32_t width, height; };
struct Sun { V way, rgb; };
// A round lamp that shines down from `at`. `narrow` is the power of its cone.
struct Lamp { V at, rgb; float radius, narrow; };
static_assert(sizeof(Skin) == 32 && sizeof(Lamp) == 32);

V operator+(V a, V b) { return {a.x+b.x, a.y+b.y, a.z+b.z}; }
V operator-(V a, V b) { return {a.x-b.x, a.y-b.y, a.z-b.z}; }
V operator*(V a, float k) { return {a.x*k, a.y*k, a.z*k}; }
V operator*(V a, V b) { return {a.x*b.x, a.y*b.y, a.z*b.z}; }
float dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
V cross(V a, V b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }
V unit(V a) { return a * (1.f/std::sqrt(std::max(1.e-20f, dot(a,a)))); }

struct Random {
    uint64_t state;
    float next() {
        state = state * 6364136223846793005ull + 1442695040888963407ull;
        uint32_t x = uint32_t(((state >> 18) ^ state) >> 27), r = state >> 59;
        return ((x >> r | x << ((32 - r) & 31)) >> 8) / 16777216.f;
    }
};

std::vector<V> points, normals;
std::vector<Tri> faces;
std::vector<Uv> uvs;
std::vector<Skin> skins;
std::vector<float> sky;  // Rows from the horizon to the zenith, columns by yaw.
uint32_t sky_width, sky_height;
Sun sun;
std::vector<Lamp> lamps;
RTCScene scene;

V sky_at(V way) {
    float yaw = std::atan2(way.y, way.x) / 6.2831853f;
    float x = (yaw - std::floor(yaw)) * sky_width - .5f;
    float y = std::max(0.f, std::asin(std::clamp(way.z, -1.f, 1.f)) / 1.5707963f) * (sky_height - 1);
    int i = int(std::floor(x)), j = std::min(int(y), int(sky_height) - 2);
    float fx = x - i, fy = y - j;
    V total{0, 0, 0};
    for (int dy = 0; dy < 2; ++dy) for (int dx = 0; dx < 2; ++dx) {
        const float* p = &sky[3 * ((j + dy) * sky_width + (i + dx + sky_width) % sky_width)];
        total = total + V{p[0], p[1], p[2]} * ((dx ? fx : 1 - fx) * (dy ? fy : 1 - fy));
    }
    return total;
}

struct Hit { bool any; uint32_t face; V at; };

Hit trace(V from, V way, Random& random) {
    float near = .004f;
    for (int step = 0; step < 24; ++step) {
        RTCRayHit h{};
        h.ray.org_x = from.x; h.ray.org_y = from.y; h.ray.org_z = from.z;
        h.ray.dir_x = way.x; h.ray.dir_y = way.y; h.ray.dir_z = way.z;
        h.ray.tnear = near; h.ray.tfar = 3000; h.ray.mask = ~0u;
        h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene, &h);
        if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID) return {false, 0, {}};
        uint32_t face = h.hit.primID;
        if (skins[face].cover >= 1 || random.next() < skins[face].cover)
            return {true, face, from + way * h.ray.tfar};
        near = h.ray.tfar + .004f;
    }
    return {false, 0, {}};
}

V around(V normal, Random& random) {
    float a = 6.2831853f * random.next(), z = 1 - 2 * random.next(), r = std::sqrt(std::max(0.f, 1 - z*z));
    return unit(normal + V{r*std::cos(a), r*std::sin(a), z} * .999f);
}

// The direct light of one lamp, with a soft edge to its shadow.
V shine(const Lamp& lamp, V from, V normal, Random& random, V& way) {
    V side{random.next() - .5f, random.next() - .5f, random.next() - .5f};
    V gap = lamp.at + side * (2 * lamp.radius) - from;
    float far = std::sqrt(std::max(.01f, dot(gap, gap)));
    way = gap * (1 / far);
    float facing = dot(normal, way);
    if (facing <= 0 || way.z <= 0) return {0, 0, 0};
    float strength = facing * std::pow(way.z, lamp.narrow) / (far * far);
    if (strength * std::max({lamp.rgb.x, lamp.rgb.y, lamp.rgb.z}) < 1e-5f) return {0, 0, 0};
    Hit hit = trace(from, way, random);
    if (hit.any && dot(hit.at - from, way) < far - .05f) return {0, 0, 0};
    return lamp.rgb * strength;
}

// Light that arrives from `way`, in the renderer's own units.
V arrives(V from, V way, int bounces, Random& random) {
    Hit hit = trace(from, way, random);
    if (!hit.any) return way.z > -.02f ? sky_at(way) : V{.05f, .035f, .012f};
    const Tri& t = faces[hit.face];
    V normal = unit(cross(points[t.b] - points[t.a], points[t.c] - points[t.a]));
    if (dot(normal, way) > 0) normal = normal * -1;
    V at = hit.at + normal * .01f, light{0, 0, 0};
    float facing = dot(normal, sun.way);
    if (facing > 0 && !trace(at, sun.way, random).any) light = sun.rgb * facing;
    if (!lamps.empty()) {
        V to;
        const Lamp& lamp = lamps[std::min(lamps.size() - 1, size_t(random.next() * lamps.size()))];
        light = light + shine(lamp, at, normal, random, to) * float(lamps.size());
    }
    if (bounces) light = light + arrives(at, around(normal, random), bounces - 1, random);
    return skins[hit.face].albedo * light + skins[hit.face].glow;
}

template <class T> bool take(std::vector<T>& out, size_t count) {
    out.resize(count);
    return std::fread(out.data(), sizeof(T), count, stdin) == count;
}

int main() {
    uint32_t head[8];
    if (std::fread(head, 4, 8, stdin) != 8 || head[0] != 0x32594b53) return 1;
    uint32_t nv = head[1], nt = head[2], nm = head[3], rays = head[6], bounces = head[7] & 255;
    // With this bit the main direction of the light follows each map, and
    // the light is averaged over a smaller distance, so shadows stay sharp.
    bool directed = head[7] & 256;
    sky_width = head[4]; sky_height = head[5];
    std::vector<Map> maps;
    if (std::fread(&sun, sizeof(Sun), 1, stdin) != 1 || !take(sky, 3ull * sky_width * sky_height)
        || !take(maps, nm) || !take(points, nv) || !take(normals, nv) || !take(uvs, nv)
        || !take(faces, nt) || !take(skins, nt)) return 1;
    // With this bit a list of lamps follows.
    uint32_t count = 0;
    if (head[7] & 512 && (std::fread(&count, 4, 1, stdin) != 1 || !take(lamps, count))) return 1;
    for (auto t : faces) if (std::max({t.a, t.b, t.c}) >= nv) return 1;
    auto device = rtcNewDevice(nullptr);
    scene = rtcNewScene(device);
    auto mesh = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
    // Embree reads 16 bytes for a vertex, so the array needs room at its end.
    points.push_back({});
    rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, points.data(), 0, sizeof(V), nv);
    rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, faces.data(), 0, sizeof(Tri), nt);
    rtcCommitGeometry(mesh);
    rtcAttachGeometry(scene, mesh);
    rtcCommitScene(scene);
    if (rtcGetDeviceError(device) != RTC_ERROR_NONE) return 1;

    for (uint32_t m = 0; m < nm; ++m) {
        int w = maps[m].width, h = maps[m].height;
        std::vector<V> at(size_t(w) * h), normal(size_t(w) * h);
        std::vector<float> miss(size_t(w) * h, 1e9f);
        std::vector<uint32_t> owner(size_t(w) * h);
        // Each texel belongs to the triangle whose surface is nearest to its
        // centre, up to a texel and a half outside it.
        for (uint32_t f = 0; f < nt; ++f) {
            if (skins[f].map != int(m)) continue;
            uint32_t id[3] = {faces[f].a, faces[f].b, faces[f].c};
            float x[3], y[3];
            for (int k = 0; k < 3; ++k) { x[k] = uvs[id[k]].u * w - .5f; y[k] = uvs[id[k]].v * h - .5f; }
            float area = (x[1]-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(y[1]-y[0]);
            if (std::abs(area) < 1e-9f) continue;
            int x0 = std::max(0, int(std::floor(std::min({x[0],x[1],x[2]}) - 1.5f)));
            int x1 = std::min(w-1, int(std::ceil(std::max({x[0],x[1],x[2]}) + 1.5f)));
            int y0 = std::max(0, int(std::floor(std::min({y[0],y[1],y[2]}) - 1.5f)));
            int y1 = std::min(h-1, int(std::ceil(std::max({y[0],y[1],y[2]}) + 1.5f)));
            for (int j = y0; j <= y1; ++j) for (int i = x0; i <= x1; ++i) {
                float b = ((i-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(j-y[0])) / area;
                float c = ((x[1]-x[0])*(j-y[0]) - (i-x[0])*(y[1]-y[0])) / area;
                float s[3] = {std::max(0.f, 1-b-c), std::max(0.f, b), std::max(0.f, c)};
                float sum = s[0]+s[1]+s[2], px = 0, py = 0;
                for (int k = 0; k < 3; ++k) { s[k] /= sum; px += s[k]*x[k]; py += s[k]*y[k]; }
                float off = std::hypot(px-i, py-j);
                size_t texel = size_t(j)*w + i;
                if (off > 1.6f || off >= miss[texel]) continue;
                miss[texel] = off;
                owner[texel] = f;
                V p{0,0,0}, n{0,0,0};
                for (int k = 0; k < 3; ++k) { p = p + points[id[k]]*s[k]; n = n + normals[id[k]]*s[k]; }
                at[texel] = p; normal[texel] = unit(n);
            }
        }
        std::vector<float> out(size_t(w) * h * 4, 0.f), ways(directed ? size_t(w) * h * 4 : 0, 0.f);
        #pragma omp parallel for schedule(dynamic, 512)
        for (int64_t i = 0; i < int64_t(w) * h; ++i) {
            if (miss[i] > 1e8f) continue;
            Random random{uint64_t(i) * 0x9e3779b97f4a7c15ull + m + 1};
            random.next();
            V total{0, 0, 0}, from = at[i] + normal[i] * .02f, lean{0, 0, 0};
            float weight = 0;
            for (uint32_t r = 0; r < rays; ++r) {
                V way = around(normal[i], random), light = arrives(from, way, int(bounces), random);
                light = {std::min(light.x, 6.f), std::min(light.y, 6.f), std::min(light.z, 6.f)};
                total = total + light;
                float bright = light.x + light.y + light.z;
                lean = lean + way * bright; weight += bright;
            }
            total = total * (1.f / rays);
            for (const Lamp& lamp : lamps) for (int s = 0; s < 16; ++s) {
                V way, light = shine(lamp, from, normal[i], random, way) * (1 / 16.f);
                total = total + light;
                float bright = (light.x + light.y + light.z) * rays;
                lean = lean + way * bright; weight += bright;
            }
            if (directed) {
                ways[4*i] = lean.x; ways[4*i+1] = lean.y; ways[4*i+2] = lean.z; ways[4*i+3] = weight;
            }
            // A lamp's own face shows its glow.
            const Skin& own = skins[owner[i]];
            total = total + V{own.glow.x / std::max(own.albedo.x, .01f), own.glow.y / std::max(own.albedo.y, .01f),
                              own.glow.z / std::max(own.albedo.z, .01f)};
            out[4*i] = total.x; out[4*i+1] = total.y; out[4*i+2] = total.z; out[4*i+3] = 1;
        }
        // Rooms indoors get little light from few directions, which is noisy.
        // Average it over texels that lie close together on one flat surface.
        float reach = directed ? .02f : .36f, spread = directed ? .006f : .08f;
        for (int step = 1; bounces > 1 && step <= 2; ++step) {
            auto raw = out;
            #pragma omp parallel for
            for (int j = 0; j < h; ++j) for (int i = 0; i < w; ++i) {
                size_t own = size_t(j)*w + i;
                if (miss[own] > 1e8f) continue;
                float sum = 0, light[3] = {0, 0, 0};
                for (int y = std::max(0, j-4); y <= std::min(h-1, j+4); ++y)
                    for (int x = std::max(0, i-4); x <= std::min(w-1, i+4); ++x) {
                        size_t other = size_t(y)*w + x;
                        if (miss[other] > 1e8f || dot(normal[own], normal[other]) < .97f) continue;
                        V gap = at[other] + at[own] * -1;
                        if (std::abs(dot(gap, normal[own])) > .05f || dot(gap, gap) > reach) continue;
                        float weight = std::exp(-dot(gap, gap) / spread);
                        for (int k = 0; k < 3; ++k) light[k] += raw[4*other + k] * weight;
                        sum += weight;
                    }
                if (sum > 0) for (int k = 0; k < 3; ++k) out[4*own + k] = light[k] / sum;
            }
        }
        std::fwrite(out.data(), 4, out.size(), stdout);
        std::fwrite(ways.data(), 4, ways.size(), stdout);
    }
    return 0;
}
