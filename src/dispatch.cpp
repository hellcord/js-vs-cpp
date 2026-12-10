#include "dispatch.hpp"

std::uint32_t simulate(const Entity& entity, std::uint32_t state, int steps) {
    for (int i = 0; i < steps; ++i) {
        state = entity.update(state);
    }
    return state;
}
