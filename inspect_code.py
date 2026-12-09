#!/usr/bin/env python3
"""Save V8 inlining/deopt traces and native disassembly outside timed runs."""
import argparse
import os
import shutil
from pathlib import Path

from run import BUILD, DEFAULT_RECIPE, SRC, call, find_tool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BUILD / "assembly")
    parser.add_argument("--recipe", default=DEFAULT_RECIPE)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    objdump = find_tool("llvm-objdump") or shutil.which("objdump")
    binaries = sorted(BUILD.glob("*.bin"))
    if not binaries or not objdump:
        parser.error("build the benchmarks first and install llvm-objdump or objdump")
    for binary in binaries:
        if "-train-" not in binary.name:
            with (args.out / f"{binary.stem}.asm").open("w") as file:
                call([objdump, "-d", "--demangle", str(binary)], stdout=file)

    flags = [
        "--no-concurrent-recompilation", "--trace-opt", "--trace-deopt",
        "--trace-turbo-inlining", "--print-opt-code",
    ]
    for workload in ("mono-a", "mono-b", "mono-c", "poly8", "recipe"):
        mode, name, steps = ("recipe-jit", "*", "16384") if workload == "recipe" else (
            "dispatch", "simulate", "65536")
        env = dict(os.environ, BENCH_FLIP="1" if workload == "mono-a" else "0")
        with (args.out / f"v8-{workload}.log").open("w") as file:
            call(["node", *flags, f"--print-opt-code-filter={name}", str(SRC / "bench.mjs"),
                  mode, workload, steps, "16", "8", "1", args.recipe], env=env, stdout=file)


if __name__ == "__main__":
    main()
