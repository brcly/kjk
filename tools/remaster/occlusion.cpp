// Offline Embree bake. The binary protocol is shared with kit.py.
// Output is per-vertex lighting, two reflection cubes and a volume of lamp irradiance.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

struct V { float x, y, z; };
struct Tri { uint32_t a, b, c; };
struct Lamp { V center, normal; float cool, warm; };
struct Light { float visibility, cool, warm, contact; };
static_assert(sizeof(Lamp) == 8*sizeof(float));

// A small bright patch can fall between the gather rays on a distant
// ceiling. Allow a denser offline gather without changing contact AO.
#ifndef KJK_BOUNCE_DIRECTIONS
#define KJK_BOUNCE_DIRECTIONS 96
#endif
static_assert(KJK_BOUNCE_DIRECTIONS >= 96);

std::vector<V> sphere(int count) {
    std::vector<V> directions(count);
    for (int k = 0; k < count; ++k) {
        float z = (k + .5f) / (.5f*count) - 1, a = 2.39996323f * k;
        float r = std::sqrt(1 - z*z);
        directions[k] = {r*std::cos(a), r*std::sin(a), z};
    }
    return directions;
}

float dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }

struct Finish { V albedo; float emission; };
struct Flux { float cool, warm; };
struct Result { float visibility, cool, warm, bounce_cool, bounce_warm, contact; };
static_assert(sizeof(Finish) == 4*sizeof(float) && sizeof(Result) == 6*sizeof(float));
static_assert(sizeof(Flux) == 2*sizeof(float));

V operator+(V a, V b) { return {a.x+b.x, a.y+b.y, a.z+b.z}; }
V operator*(V a, float k) { return {a.x*k, a.y*k, a.z*k}; }
V unit(V a) { return a * (1.f/std::sqrt(std::max(1.e-12f, dot(a,a)))); }

RTCRayHit trace(RTCScene scene, V origin, V direction) {
    RTCRayHit h{};
    h.ray.org_x = origin.x; h.ray.org_y = origin.y; h.ray.org_z = origin.z;
    h.ray.dir_x = direction.x; h.ray.dir_y = direction.y; h.ray.dir_z = direction.z;
    h.ray.tnear = .0005f;
    h.ray.tfar = 32.f;
    h.ray.mask = ~0u;
    h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &h);
    return h;
}

// GPU cube face order in game space (+Z up). The top of each stored
// face is v = -1. A cone filter samples across the edges of the faces.
V cube_ray(int face, float u, float v) {
    const V rays[] = {{1,-v,-u}, {-1,-v,u}, {u,1,v}, {u,-1,-v}, {u,-v,1}, {-u,-v,-1}};
    return unit(rays[face]);
}

int main() {
    uint32_t magic, nv, nt, nl, size;
    V center, low, high;
    if (!std::fread(&magic, 4, 1, stdin) || magic != 0x52424b33 ||
        !std::fread(&nv, 4, 1, stdin) || !std::fread(&nt, 4, 1, stdin) ||
        !std::fread(&nl, 4, 1, stdin) || !std::fread(&size, 4, 1, stdin) ||
        !std::fread(&center, sizeof(V), 1, stdin) || !size || size > 512 ||
        !std::fread(&low, sizeof(V), 1, stdin) || !std::fread(&high, sizeof(V), 1, stdin) ||
        !(low.x < high.x && low.y < high.y && low.z < high.z)) return 1;
    std::vector<V> p(nv), n(nv);
    std::vector<Tri> f(nt);
    if (std::fread(p.data(), sizeof(V), nv, stdin) != nv ||
        std::fread(n.data(), sizeof(V), nv, stdin) != nv ||
        std::fread(f.data(), sizeof(Tri), nt, stdin) != nt) return 1;
    std::vector<Lamp> lamps(nl);
    if (std::fread(lamps.data(), sizeof(Lamp), nl, stdin) != nl) return 1;
    std::vector<Finish> finish(nv);
    if (std::fread(finish.data(), sizeof(Finish), nv, stdin) != nv) return 1;
    for (auto t : f) if (std::max({t.a,t.b,t.c}) >= nv) return 1;
    auto device = rtcNewDevice(nullptr);
    if (!device) return 1;
    auto scene = rtcNewScene(device);
    auto mesh = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                               p.data(), 0, sizeof(V), nv);
    rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3,
                               f.data(), 0, sizeof(Tri), nt);
    rtcCommitGeometry(mesh);
    rtcAttachGeometry(scene, mesh);
    rtcReleaseGeometry(mesh);
    rtcCommitScene(scene);
    if (rtcGetDeviceError(device) != RTC_ERROR_NONE) return 1;

    const auto directions = sphere(96);
    std::vector<Light> light(nv);
    #pragma omp parallel for schedule(dynamic, 256)
    for (uint32_t i = 0; i < nv; ++i) {
        float total = 0, open = 0, contact = 0;
        for (auto d : directions) {
            float weight = d.x*n[i].x + d.y*n[i].y + d.z*n[i].z;
            if (weight <= 0) continue;
            RTCRayHit h{};
            h.ray.org_x = p[i].x + .001f*n[i].x;
            h.ray.org_y = p[i].y + .001f*n[i].y;
            h.ray.org_z = p[i].z + .001f*n[i].z;
            h.ray.dir_x = d.x; h.ray.dir_y = d.y; h.ray.dir_z = d.z;
            h.ray.tnear = .0005f;
            h.ray.tfar = .65f;
            h.ray.mask = ~0u;
            h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
            rtcIntersect1(scene, &h);
            total += weight;
            open += weight * (1 - std::pow(1 - h.ray.tfar/.65f, 3));
            // Reuse each hit at a second radius for the joins and footings.
            float near = std::max(0.f, 1.f - h.ray.tfar/.22f);
            contact += weight * near * near;
        }
        auto& out = light[i];
        out.visibility = open / std::max(.001f, total);
        out.contact = contact / std::max(.001f, total);
        // Diffuse area-light form factor. Stop at the near side of each
        // patch so the emitter itself does not block the shadow ray.
        for (const auto& l : lamps) {
            V d{l.center.x-p[i].x, l.center.y-p[i].y, l.center.z-p[i].z};
            float r2 = dot(d, d);
            if (r2 > 36.f || r2 < .0004f) continue;
            float receive = dot(d, n[i]), emit = -dot(d, l.normal);
            if (receive <= 0 || emit <= 0) continue;
            float scale = receive*emit*(1-r2/36.f) / (r2*(r2+.019f));
            if (scale*(l.cool+l.warm) < .00012f) continue;
            RTCRay ray{};
            ray.org_x = p[i].x + .001f*n[i].x;
            ray.org_y = p[i].y + .001f*n[i].y;
            ray.org_z = p[i].z + .001f*n[i].z;
            ray.dir_x = d.x;
            ray.dir_y = d.y;
            ray.dir_z = d.z;
            ray.tfar = 1 - .014f/std::sqrt(r2);
            ray.mask = ~0u;
            rtcOccluded1(scene, &ray);
            if (ray.tfar < 0) continue;
            out.cool += scale*l.cool;
            out.warm += scale*l.warm;
        }
    }
    // Gather irradiance from the preceding pass only. All vertices of a
    // triangle share a finish. Emissive surfaces are in the direct pass.
    std::vector<Flux> previous(nv), next(nv);
    std::vector<Result> result(nv);
    for (uint32_t i = 0; i < nv; ++i) {
        previous[i] = {light[i].cool, light[i].warm};
        result[i] = {light[i].visibility, light[i].cool, light[i].warm, 0, 0, light[i].contact};
    }
    const auto gather = sphere(KJK_BOUNCE_DIRECTIONS);
    for (int bounce = 0; bounce < 2; ++bounce) {
        #pragma omp parallel for schedule(dynamic, 256)
        for (uint32_t i = 0; i < nv; ++i) {
            if (finish[i].emission > 0) {
                next[i] = {};
                continue;
            }
            float weight_sum = 0, cool = 0, warm = 0;
            for (auto d : gather) {
                const float w = dot(d, n[i]);
                if (w <= 0) continue;
                weight_sum += w;
                const auto h = trace(scene, p[i]+n[i]*.001f, d).hit;
                if (h.geomID == RTC_INVALID_GEOMETRY_ID) continue;
                const Tri t = f[h.primID];
                if (finish[t.a].emission > 0) continue;
                const V rgb = finish[t.a].albedo;
                const auto a = previous[t.a], b = previous[t.b], c = previous[t.c];
                const float blue = (1-h.u-h.v)*a.cool + h.u*b.cool + h.v*c.cool;
                const float amber = (1-h.u-h.v)*a.warm + h.u*b.warm + h.v*c.warm;
                // Project reflected energy back onto the two lamp colors.
                const float red_shift = std::max(0.f, rgb.x-rgb.z)*.32f;
                cool += w*blue*(.52f*rgb.y+.48f*rgb.z);
                warm += w*(amber*(.57f*rgb.x+.43f*rgb.y) + blue*red_shift);
            }
            const float inv = 1.f/std::max(.001f, weight_sum);
            next[i] = {cool*inv, warm*inv};
            result[i].bounce_cool += next[i].cool;
            result[i].bounce_warm += next[i].warm;
        }
        previous.swap(next);
    }

    // Bake two prefiltered reflection maps at the cabin probe. This is
    // static geometry only, so actors cannot be frozen into reflections.
    std::vector<V> probe(2*6*size*size);
    constexpr int samples = 96;
    V disk[samples];
    for (int i = 0; i < samples; ++i) {
        float a = 2.39996323f*i, r = std::sqrt(-2.f*std::log((i+.5f)/samples));
        disk[i] = {r*std::cos(a), r*std::sin(a), 0};
    }
    #pragma omp parallel for schedule(dynamic, 64)
    for (int i = 0; i < int(probe.size()); ++i) {
        // Retain the thin light strips on glass and polished trim. The
        // renderer selects a broader mip on each rougher metal finish.
        const float blur = i < int(probe.size()/2) ? .008f : .102f;
        const V ray = cube_ray((i/size/size)%6, (i%size+.5f)*2/size-1,
                               ((i/size)%size+.5f)*2/size-1);
        V u = unit(std::abs(ray.z) < .95f ? V{-ray.y,ray.x,0} : V{0,-ray.z,ray.y});
        V v{ray.y*u.z-ray.z*u.y, ray.z*u.x-ray.x*u.z, ray.x*u.y-ray.y*u.x};
        V sum{};
        for (auto d : disk) {
            const auto h = trace(scene, center, ray+u*(d.x*blur)+v*(d.y*blur)).hit;
            if (h.geomID == RTC_INVALID_GEOMETRY_ID) continue;
            const Tri t = f[h.primID];
            auto m = finish[t.a];
            if (m.emission > 0) {
                sum = sum + m.albedo*m.emission;
            } else {
                auto shade = [&](uint32_t j) {
                    const auto s = result[j];
                    return V{.54f,.76f,1}*(.084f*s.visibility+s.cool+s.bounce_cool)
                           + V{1,.56f,.24f}*(s.warm+s.bounce_warm);
                };
                V e = shade(t.a)*(1-h.u-h.v) + shade(t.b)*h.u + shade(t.c)*h.v;
                sum = sum + V{e.x*m.albedo.x, e.y*m.albedo.y, e.z*m.albedo.z};
            }
        }
        probe[i] = sum*(1.f/samples);
    }
    // Irradiance in the air, in Z-major order. A voxel receives light from
    // every direction. Only the emitting patch contributes a cosine term.
    constexpr int nx = 64, ny = 96, nz = 24;
    std::vector<Flux> air(nx*ny*nz);
    #pragma omp parallel for schedule(dynamic, 64)
    for (int i = 0; i < nx*ny*nz; ++i) {
        const V point{
            low.x + (high.x-low.x)*((i%nx+.5f)/nx),
            low.y + (high.y-low.y)*((i/nx%ny+.5f)/ny),
            low.z + (high.z-low.z)*((i/(nx*ny)+.5f)/nz)
        };
        Flux sum{};
        for (const auto& l : lamps) {
            const V d = l.center + point*(-1.f);
            const float r2 = dot(d,d);
            if (r2 > 16.f || r2 < .0004f) continue;
            const float emit = -dot(l.normal, d);
            if (emit <= 0) continue;
            const float distance = std::sqrt(r2);
            const float weight = (1-r2/16.f)*emit/(distance*(r2+.04f));
            if (weight*(l.cool+l.warm) < .00008f) continue;
            RTCRay ray{};
            ray.org_x = point.x; ray.org_y = point.y; ray.org_z = point.z;
            ray.dir_x = d.x; ray.dir_y = d.y; ray.dir_z = d.z;
            ray.tfar = 1.f - .014f/distance;
            ray.mask = ~0u;
            rtcOccluded1(scene, &ray);
            if (ray.tfar < 0) continue;
            sum.cool += weight*l.cool;
            sum.warm += weight*l.warm;
        }
        air[i] = sum;
    }
    rtcReleaseScene(scene);
    rtcReleaseDevice(device);
    return std::fwrite(result.data(), sizeof(Result), nv, stdout) == nv &&
           std::fwrite(probe.data(), sizeof(V), probe.size(), stdout) == probe.size() &&
           std::fwrite(air.data(), sizeof(Flux), air.size(), stdout) == air.size() ? 0 : 1;
}
