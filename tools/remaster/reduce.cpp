// Offline static-surface reduction for optimize.py. Indices refer to the
// existing vertices so a retained point keeps both UV sets and its normal.
#include <meshoptimizer.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

int main() {
    unsigned count, size;
    float error;
    if (std::fread(&count, 4, 1, stdin) != 1 || std::fread(&size, 4, 1, stdin) != 1
        || std::fread(&error, 4, 1, stdin) != 1 || !count || !size || size % 3
        || count > 10000000 || size > 60000000 || !std::isfinite(error) || error <= 0)
        return 1;
    // Position xyz, normal xyz, surface uv, baked light uv.
    std::vector<float> vertices(size_t(count) * 10);
    std::vector<unsigned> indices(size), reduced(size);
    if (std::fread(vertices.data(), sizeof(float), vertices.size(), stdin) != vertices.size()
        || std::fread(indices.data(), sizeof(unsigned), size, stdin) != size
        || *std::max_element(indices.begin(), indices.end()) >= count
        || !std::all_of(vertices.begin(), vertices.end(), [](float x){ return std::isfinite(x); }))
        return 2;

    constexpr size_t stride = 10 * sizeof(float);
    // Prefer a split in the surface to losing a hard edge or a light gradient.
    constexpr float weights[] = {.01f,.01f,.01f, .15f,.15f, .05f,.05f};
    const size_t n = meshopt_simplifyWithAttributes(
        reduced.data(), indices.data(), size, vertices.data(), count, stride,
        vertices.data()+3, stride, weights, 7, nullptr, 3 * (size / 9), error,
        meshopt_SimplifyErrorAbsolute | meshopt_SimplifyLockBorder, nullptr);
    if (!n || n > size || n % 3) return 3;
    meshopt_optimizeVertexCache(indices.data(), reduced.data(), n, count);
    return std::fwrite(indices.data(), sizeof(unsigned), n, stdout) == n ? 0 : 4;
}
