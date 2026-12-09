#!/usr/bin/env python3
"""Build, run and verify the benchmark, then write raw data and a report."""
import argparse
import csv
import json
import os
import platform
import random
import re
import shlex
import shutil
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
DEFAULT_RECIPE = "add:517,mul:24023,xor:457679,shr:5,add:1907,mul:9293,xor:4649,shr:3"
MOVERS = [(37, 0x00ff00ff), (211, 0x0f0f0f0f), (1664525, 1013904223), (22695477, 1),
          (134775813, 1), (69069, 5), (747796405, 2891336453), (16807, 3)]
WORKLOADS = ("mono-a", "mono-b", "mono-c", "poly8", "recipe")
MASK = 0xffffffff


def call(command, **kwargs):
    return subprocess.run(command, cwd=ROOT, check=True, text=True, **kwargs)


def output(command):
    return call(command, capture_output=True).stdout.strip()


def parse_recipe(text):
    recipe = []
    for item in text.split(","):
        match = re.fullmatch(r"(add|mul|xor|shr):([0-9]+)", item)
        if not match:
            raise ValueError(f"invalid recipe instruction: {item}")
        op, operand = match[1], int(match[2])
        if operand > MASK or (op == "shr" and operand > 31):
            raise ValueError(f"operand out of range: {item}")
        recipe.append((op, operand))
    return recipe


def write_native_recipe(text, recipe):
    operators = {"add": "+=", "mul": "*=", "xor": "^=", "shr": ">>="}
    lines = "\n".join(f"        state {operators[op]} {value}u;" for op, value in recipe)
    header = f"""#pragma once
#include <cstdint>
#include <string_view>

inline constexpr std::string_view native_recipe_text = "{text}";

inline std::uint32_t run_native_recipe(std::uint32_t state, int steps) {{
    for (int i = 0; i < steps; ++i) {{
{lines}
        state ^= (state << 11) + 2654435769u + static_cast<std::uint32_t>(i);
    }}
    return state;
}}
"""
    (BUILD / "recipe_generated.hpp").write_text(header)


def expected_digest(workload, steps, batches, recipe):
    digest = 2166136261
    for batch in range(batches):
        state = (0x9e3779b9 * (batch + 1)) & MASK
        if workload == "recipe":
            for i in range(steps):
                for op, value in recipe:
                    if op == "add":
                        state = (state + value) & MASK
                    elif op == "mul":
                        state = (state * value) & MASK
                    elif op == "xor":
                        state ^= value
                    else:
                        state >>= value
                state ^= ((state << 11) + 2654435769 + i) & MASK
        else:
            kind = (batch * 5) & 7 if workload == "poly8" else ("mono-a", "mono-b", "mono-c").index(workload)
            a, b = MOVERS[kind]
            if kind < 2:
                for _ in range(steps):
                    state = ((state + a) & MASK) ^ b
            else:
                for _ in range(steps):
                    state = (state * a + b) & MASK
        digest = ((digest ^ state) * 16777619) & MASK
    return digest


def find_tool(name):
    found = shutil.which(name)
    if found:
        return found
    if platform.system() == "Darwin" and shutil.which("xcrun"):
        tool = subprocess.run(["xcrun", "--find", name], capture_output=True, text=True)
        if tool.returncode == 0:
            return tool.stdout.strip()
    return None


def find_gcc(explicit):
    if explicit:
        return explicit
    for name in [*(f"g++-{v}" for v in range(20, 10, -1)), "g++"]:
        compiler = shutil.which(name)
        if compiler and "clang" not in output([compiler, "--version"]).lower():
            return compiler
    return None


def build_native(compiler, family, recipe, commands, profiles):
    base = [compiler, "-std=c++20", "-O3", "-gline-tables-only" if family == "clang" else "-g1",
            "-I", str(BUILD), *map(str, sorted(SRC.glob("*.cpp")))]
    paths = {}

    def build(suffix, flags):
        binary = BUILD / f"{family}-{suffix}.bin"
        command = [*base, *flags, "-o", str(binary)]
        commands.append(shlex.join(command))
        call(command)
        paths[suffix] = binary

    build("o3", [])
    build("lto", ["-flto"])
    native_flag = "-mcpu=native" if platform.machine() in ("arm64", "aarch64") else "-march=native"
    native_probe = subprocess.run([compiler, native_flag, "-x", "c++", "-fsyntax-only", os.devnull],
                                  capture_output=True)
    if native_probe.returncode == 0:
        build("cpu", [native_flag])
    if family == "clang":
        profdata = find_tool("llvm-profdata")
        if not profdata:
            print("llvm-profdata unavailable; skipping Clang PGO", flush=True)
            return paths
        for profile in profiles:
            profile_dir = BUILD / "profiles" / f"clang-{profile}"
            profile_dir.mkdir(parents=True, exist_ok=True)
            for stale in profile_dir.glob("*.profraw"):
                stale.unlink()
            build(f"train-{profile}", ["-flto", f"-fprofile-generate={profile_dir}"])
            train = [str(paths.pop(f"train-{profile}")), "virtual", profile, "32768", "16", "3", "4", recipe]
            commands.append(shlex.join(train))
            call(train, stdout=subprocess.DEVNULL)
            data = BUILD / f"clang-{profile}.profdata"
            merge = [profdata, "merge", "-o", str(data), *map(str, sorted(profile_dir.glob("*.profraw")))]
            commands.append(shlex.join(merge))
            call(merge)
            build(f"pgo-{profile}", ["-flto", f"-fprofile-use={data}"])
    else:
        for profile in profiles:
            profile_dir = BUILD / "profiles" / f"gcc-{profile}"
            profile_dir.mkdir(parents=True, exist_ok=True)
            for stale in profile_dir.glob("*.gcda"):
                stale.unlink()
            # GCC profile file names include the output binary name.
            suffix = f"pgo-{profile}"
            flags = ["-flto", "-fprofile-correction"]
            build(suffix, [*flags, f"-fprofile-generate={profile_dir}"])
            train = [str(paths[suffix]), "virtual", profile, "32768", "16", "3", "4", recipe]
            commands.append(shlex.join(train))
            call(train, stdout=subprocess.DEVNULL)
            build(suffix, [*flags, f"-fprofile-use={profile_dir}", "-Werror=missing-profile"])
    return paths


def result_rows(config, trials, recipe, expected, raw, launches):
    for case in trials:
        command = [*case["command"], case["mode"], case["workload"]]
        steps, batches = case["steps"], case["batches"]
        setup = [str(steps), str(batches), str(config.warmups), str(config.per_process), recipe]
        lines = list(map(json.loads, output([*command, *setup]).splitlines()))
        digest = expected[case["workload"]]
        expected_warmup = (digest * config.warmups) & MASK
        if lines[0]["warmupDigest"] != expected_warmup or len(lines) != config.per_process + 1:
            raise RuntimeError(f"unexpected warmup or output from {command}: {lines}")

        for sample in lines[1:]:
            if sample["digest"] != digest or sample["ns"] <= 0:
                raise RuntimeError(f"invalid sample from {command}: {sample}, expected {digest}")
            raw.append({**case["labels"], **sample, "pass": case["pass"],
                        "ns_per_step": sample["ns"] / (steps * batches)})

        # Cold process through one checked iteration. Includes launch, I/O and engine setup.
        for _ in range(config.per_process):
            start = time.perf_counter_ns()
            cold = output([*command, "1", "1", "0", "1", recipe])
            elapsed = time.perf_counter_ns() - start
            if json.loads(cold.splitlines()[1])["digest"] != expected[f'{case["workload"]}-cold']:
                raise RuntimeError(f"incorrect cold result from {command}: {cold}")
            launches.append({**case["labels"], "pass": case["pass"], "ns": elapsed})


def summarize(raw, launches):
    summaries = []
    for workload, variant in dict.fromkeys((r["workload"], r["variant"]) for r in raw):
        rows = [r for r in raw if (r["workload"], r["variant"]) == (workload, variant)]
        times = [r["ns_per_step"] for r in rows]
        groups = [statistics.median(r["ns_per_step"] for r in rows if r["pass"] == batch)
                  for batch in dict.fromkeys(r["pass"] for r in rows)]
        cold = [r["ns"] / 1e6 for r in launches if (r["workload"], r["variant"]) == (workload, variant)]
        low, _, high = statistics.quantiles(times, n=4, method="inclusive")
        summaries.append({"workload": workload, "variant": variant, "n": len(times),
                          "median_ns": statistics.median(times), "q1_ns": low, "q3_ns": high,
                          "pass_min_ns": min(groups), "pass_max_ns": max(groups),
                          "cold_n": len(cold), "cold_median_ms": statistics.median(cold)})
    index = {name: position for position, name in enumerate(WORKLOADS)}
    return sorted(summaries, key=lambda row: (index[row["workload"]], row["median_ns"]))


def write_results(dest, data):
    dest.mkdir(parents=True, exist_ok=True)
    report = {"metadata": data["metadata"], "summary": data["summary"]}
    (dest / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    for filename, rows in [("samples.csv", data["samples"]), ("startup.csv", data["startup"]),
                           ("summary.csv", data["summary"])]:
        with (dest / filename).open("w", newline="") as file:
            csv_writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            csv_writer.writeheader()
            csv_writer.writerows(rows)

    lines = ["| Workload | Variant | n | Median ns/step | Q1–Q3 | Process startup, ms |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for row in data["summary"]:
        lines.append(f'| {row["workload"]} | {row["variant"]} | {row["n"]} | {row["median_ns"]:.3f} | '
                     f'{row["q1_ns"]:.3f}–{row["q3_ns"]:.3f} | {row["cold_median_ms"]:.2f} |')
    (dest / "summary.md").write_text("\n".join(lines) + "\n")


def cpu_model():
    system = platform.system()
    if system == "Darwin":
        probe = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
        if probe.returncode == 0:
            return probe.stdout.strip()
        return next((line.strip() for line in output(["system_profiler", "SPHardwareDataType"]).splitlines()
                     if line.lstrip().startswith("Chip:")), platform.machine()).removeprefix("Chip: ")
    linux_cpu = Path("/proc/cpuinfo")
    if linux_cpu.exists():
        for line in linux_cpu.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor() or platform.machine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    parser.add_argument("--passes", type=int, default=5)
    parser.add_argument("--per-process", type=int, default=6)
    parser.add_argument("--warmups", type=int, default=8)
    parser.add_argument("--recipe", default=DEFAULT_RECIPE)
    parser.add_argument("--clang", default=os.environ.get("CLANGXX", "clang++"))
    parser.add_argument("--gcc", default=os.environ.get("GXX"))
    parser.add_argument("--no-gcc", action="store_true")
    parser.add_argument("--seed", type=int, default=220714)
    config = parser.parse_args()
    if config.passes < 1 or config.per_process < 2 or config.warmups < 0:
        parser.error("require positive passes, at least two samples per process and nonnegative warmups")

    node, bun = shutil.which("node"), shutil.which("bun")
    if not node:
        parser.error("Node.js is required")
    BUILD.mkdir(exist_ok=True)
    recipe = parse_recipe(config.recipe)
    write_native_recipe(config.recipe, recipe)
    gcc = None if config.no_gcc else find_gcc(config.gcc)
    compilers = [("clang", config.clang)]
    if gcc:
        compilers.append(("gcc", gcc))
    elif not config.no_gcc:
        print("GNU GCC unavailable; 'g++' may be an alias for Apple Clang. Use --gcc /path/to/g++.", flush=True)

    commands = []
    versions = {"node": output([node, "--version"]), "v8": output([node, "-p", "process.versions.v8"])}
    if bun:
        versions["bun"] = output([bun, "--version"])
        versions["bun_revision"] = output([bun, "--revision"])
    cases, expected = [], {}

    def case(workload, variant, command, mode):
        steps, batches = (16384, 16) if workload == "recipe" else (65536, 16)
        cases.append({"workload": workload, "command": command, "mode": mode, "steps": steps,
                      "batches": batches, "labels": {"workload": workload, "variant": variant}})

    for workload in WORKLOADS:
        steps = 16384 if workload == "recipe" else 65536
        expected[workload] = expected_digest(workload, steps, 16, recipe)
        expected[f"{workload}-cold"] = expected_digest(workload, 1, 1, recipe)
        js_mode = "recipe-jit" if workload == "recipe" else "dispatch"
        case(workload, "Node / V8", [node, str(SRC / "bench.mjs")], js_mode)
        case(workload, "Node / V8 --jitless", [node, "--jitless", str(SRC / "bench.mjs")], js_mode)
        if workload != "recipe":
            case(workload, "Node / V8 without inlining",
                 [node, "--no-turbo-inlining", "--no-maglev-inlining", str(SRC / "bench.mjs")], js_mode)
        if bun:
            case(workload, "Bun / JavaScriptCore", [bun, str(SRC / "bench.mjs")], js_mode)
        if workload == "recipe":
            case(workload, "Node / V8 recipe interpreter", [node, str(SRC / "bench.mjs")], "recipe-vm")

    profiles = ("mono-a", "mono-b", "mono-c", "poly8")
    for family, compiler in compilers:
        print(f"Building {family}: -O3, LTO, PGO", flush=True)
        versions[family] = output([compiler, "--version"])
        bins = build_native(compiler, family, config.recipe, commands, profiles)
        for workload in WORKLOADS:
            if workload == "recipe":
                case(workload, f"{family} -O3 recipe interpreter", [str(bins["o3"])], "recipe-vm")
                case(workload, f"{family} -O3 + LTO recipe interpreter", [str(bins["lto"])], "recipe-vm")
                case(workload, f"{family} -O3 native recipe", [str(bins["o3"])], "recipe-direct")
                if "cpu" in bins:
                    case(workload, f"{family} -O3 + host CPU native recipe", [str(bins["cpu"])], "recipe-direct")
                continue
            for suffix, binary in bins.items():
                flag = {"o3": "-O3", "lto": "-O3 + LTO", "cpu": "-O3 + host CPU"}.get(suffix)
                if flag is None:
                    flag = f"-O3 + LTO + PGO ({suffix.removeprefix('pgo-')})"
                case(workload, f"{family} {flag}", [str(binary)], "virtual")
            case(workload, f"{family} -O3 direct", [str(bins["o3"])], "direct")
            case(workload, f"{family} -O3 + LTO direct", [str(bins["lto"])], "direct")

    raw, launches = [], []
    rng = random.Random(config.seed)
    for batch in range(1, config.passes + 1):
        print(f"Measuring pass {batch}/{config.passes} ({len(cases)} configurations)", flush=True)
        rng.shuffle(cases)
        for case_data in cases:
            case_data["pass"] = batch
        result_rows(config, cases, config.recipe, expected, raw, launches)

    meta = {"date_utc": datetime.now(timezone.utc).isoformat(), "system": platform.platform(),
            "cpu": cpu_model(), "versions": versions, "recipe": config.recipe, "seed": config.seed,
            "passes": config.passes, "samples_per_process": config.per_process, "warmups": config.warmups,
            "dispatch_steps_per_sample": 65536 * 16, "recipe_steps_per_sample": 16384 * 16,
            "recipe_operations": len(recipe), "pgo_training": list(profiles),
            "checksums": expected, "compiler_commands": [cmd.replace(f"{ROOT}{os.sep}", "") for cmd in commands]}
    write_results(config.out, {"metadata": meta, "summary": summarize(raw, launches),
                               "samples": raw, "startup": launches})
    print(f"Verified all digests. Results: {config.out}", flush=True)


if __name__ == "__main__":
    main()
