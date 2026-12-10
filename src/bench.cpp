#include "dispatch.hpp"
#include "recipe_generated.hpp"
#include "recipe_program.hpp"

#include <array>
#include <charconv>
#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string_view>

using Word = std::uint32_t;
using Clock = std::chrono::steady_clock;

template <Word Multiplier, Word Increment>
struct Mover final : Entity {
    Word update(Word state) const override { return state * Multiplier + Increment; }
};

template <Word Increment, Word Mask>
struct FlagMover final : Entity {
    Word update(Word state) const override { return (state + Increment) ^ Mask; }
};

const FlagMover<37, 0x00ff00ff> a;
const FlagMover<211, 0x0f0f0f0f> b;
const Mover<1664525, 1013904223> c;
const Mover<22695477, 1> d;
const Mover<134775813, 1> e;
const Mover<69069, 5> f;
const Mover<747796405, 2891336453> g;
const Mover<16807, 3> h;
const std::array<const Entity*, 8> entities{&a, &b, &c, &d, &e, &f, &g, &h};

const Entity& select_entity(unsigned kind) { return *entities.at(kind); }

template <class MoverType>
Word simulate_known(const MoverType& entity, Word state, int steps) {
    for (int i = 0; i < steps; ++i) {
        state = entity.update(state);
    }
    return state;
}

Word simulate_direct(unsigned kind, Word state, int steps) {
    switch (kind) {
        case 0: return simulate_known(a, state, steps);
        case 1: return simulate_known(b, state, steps);
        case 2: return simulate_known(c, state, steps);
        case 3: return simulate_known(d, state, steps);
        case 4: return simulate_known(e, state, steps);
        case 5: return simulate_known(f, state, steps);
        case 6: return simulate_known(g, state, steps);
        case 7: return simulate_known(h, state, steps);
        default: throw std::invalid_argument("invalid entity kind");
    }
}

Word interpret_recipe(const std::vector<Instruction>& program, Word state, int steps) {
    for (int i = 0; i < steps; ++i) {
        for (auto instruction : program) {
            switch (instruction.op) {
                case Op::Add: state += instruction.operand; break;
                case Op::Multiply: state *= instruction.operand; break;
                case Op::Xor: state ^= instruction.operand; break;
                case Op::Shift: state >>= instruction.operand; break;
            }
        }
        // Feed the high bits back into the next evaluation to avoid a short fixed point.
        state ^= (state << 11) + 2654435769u + static_cast<Word>(i);
    }
    return state;
}

Word run_sample(std::string_view mode, std::string_view workload, int steps, int batches, const std::vector<Instruction>& program) {
    Word digest = 2166136261u;
    for (int batch = 0; batch < batches; ++batch) {
        const auto batch_index = static_cast<unsigned>(batch);
        const Word state = 0x9e3779b9u * (batch_index + 1u);
        unsigned kind = workload == "mono-b" ? 1u : workload == "mono-c" ? 2u : 0u;
        if (workload == "poly8") kind = (batch_index * 5u) & 7u;
        Word result;
        if (mode == "virtual") result = simulate(select_entity(kind), state, steps);
        else if (mode == "direct") result = simulate_direct(kind, state, steps);
        else if (mode == "recipe-vm") result = interpret_recipe(program, state, steps);
        else result = run_native_recipe(state, steps);
        digest = (digest ^ result) * 16777619u;
    }
    return digest;
}

int parse_count(std::string_view text, int minimum) {
    int value;
    auto parsed = std::from_chars(text.data(), text.data() + text.size(), value);
    if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size() || value < minimum)
        throw std::invalid_argument("invalid count");
    return value;
}

int main(int argc, char** argv) {
    try {
        if (argc != 8) throw std::invalid_argument("expected mode workload steps batches warmups samples recipe");
        const std::string_view mode = argv[1], workload = argv[2];
        if (mode != "virtual" && mode != "direct" && mode != "recipe-vm" && mode != "recipe-direct")
            throw std::invalid_argument("invalid mode");
        if (workload != "mono-a" && workload != "mono-b" && workload != "mono-c" &&
            workload != "poly8" && workload != "recipe")
            throw std::invalid_argument("invalid workload");
        const int steps = parse_count(argv[3], 1), batches = parse_count(argv[4], 1);
        const int warmups = parse_count(argv[5], 0), samples = parse_count(argv[6], 1);
        auto program = mode == "recipe-vm" ? parse_recipe(argv[7]) : std::vector<Instruction>{};
        if (mode == "recipe-direct" && argv[7] != native_recipe_text)
            throw std::invalid_argument("recipe differs from the native build");
        Word warmup_digest = 0;
        for (int i = 0; i < warmups; ++i)
            warmup_digest += run_sample(mode, workload, steps, batches, program);
        std::cout << "{\"warmupDigest\":" << warmup_digest << "}\n";

        for (int i = 0; i < samples; ++i) {
            const auto start = Clock::now();
            const Word digest = run_sample(mode, workload, steps, batches, program);
            const auto finish = Clock::now();
            const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start).count();
            std::cout << "{\"ns\":" << ns << ",\"digest\":" << digest << "}\n";
        }
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
