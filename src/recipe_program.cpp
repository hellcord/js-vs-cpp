#include "recipe_program.hpp"

#include <charconv>
#include <stdexcept>

std::vector<Instruction> parse_recipe(std::string_view text) {
    std::vector<Instruction> result;
    while (!text.empty()) {
        auto separator = text.find(',');
        auto item = text.substr(0, separator);
        auto colon = item.find(':');
        if (colon == item.npos) throw std::invalid_argument("missing operand");
        auto name = item.substr(0, colon);
        auto operand_text = item.substr(colon + 1);
        std::uint32_t operand;
        auto parsed = std::from_chars(operand_text.data(), operand_text.data() + operand_text.size(), operand);
        if (parsed.ec != std::errc{} || parsed.ptr != operand_text.data() + operand_text.size())
            throw std::invalid_argument("invalid operand");
        Op op;
        if (name == "add") op = Op::Add;
        else if (name == "mul") op = Op::Multiply;
        else if (name == "xor") op = Op::Xor;
        else if (name == "shr" && operand <= 31) op = Op::Shift;
        else throw std::invalid_argument("invalid recipe operation");
        result.push_back({op, operand});
        if (separator == text.npos) break;
        text.remove_prefix(separator + 1);
    }
    if (result.empty()) throw std::invalid_argument("empty recipe");
    return result;
}
