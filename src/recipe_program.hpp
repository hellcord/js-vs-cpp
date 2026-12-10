#pragma once

#include <cstdint>
#include <string_view>
#include <vector>

enum class Op { Add, Multiply, Xor, Shift };
struct Instruction { Op op; std::uint32_t operand; };
std::vector<Instruction> parse_recipe(std::string_view text);
