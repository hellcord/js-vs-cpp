#pragma once

#include <cstdint>

struct Entity {
    virtual std::uint32_t update(std::uint32_t state) const = 0;
    virtual ~Entity() = default;
};

const Entity& select_entity(unsigned kind);
std::uint32_t simulate(const Entity& entity, std::uint32_t state, int steps);
std::uint32_t simulate_direct(unsigned kind, std::uint32_t state, int steps);
