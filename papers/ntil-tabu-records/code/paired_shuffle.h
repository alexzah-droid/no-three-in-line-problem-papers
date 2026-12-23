#pragma once
#include <cstdint>
#include <utility>
#include <vector>

// Paired forward Fisher-Yates steps with an explicit range map.
// Avoid differences in std::shuffle between standard libraries.
template<class Engine>
void paired_shuffle(std::vector<int>& items, Engine& rng) {
    using namespace std;
    auto draw = [&](uint64_t bound) {
        for (;;) {
            __uint128_t v = static_cast<__uint128_t>(rng()) * bound;
            if (static_cast<uint64_t>(v) >= (0 - bound) % bound)
                return static_cast<uint64_t>(v >> 64);
        }
    };
    if (items.size() < 2) return;
    size_t i = 1;
    if (items.size() % 2 == 0) {
        swap(items[1], items[draw(2)]);
        ++i;
    }
    for (; i < items.size(); i += 2) {
        const auto x = draw((i+1)*(i+2));
        swap(items[i], items[x / (i+2)]);
        swap(items[i+1], items[x % (i+2)]);
    }
}
