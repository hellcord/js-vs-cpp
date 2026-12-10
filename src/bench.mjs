class A { update(state) { return (state + 37) ^ 0x00ff00ff; } }
class B { update(state) { return (state + 211) ^ 0x0f0f0f0f; } }
class C { update(state) { return (Math.imul(state, 1664525) + 1013904223) | 0; } }
class D { update(state) { return (Math.imul(state, 22695477) + 1) | 0; } }
class E { update(state) { return (Math.imul(state, 134775813) + 1) | 0; } }
class F { update(state) { return (Math.imul(state, 69069) + 5) | 0; } }
class G { update(state) { return (Math.imul(state, 747796405) + 2891336453) | 0; } }
class H { update(state) { return (Math.imul(state, 16807) + 3) | 0; } }

const entities = [new A(), new B(), new C(), new D(), new E(), new F(), new G(), new H()];

function simulate(entity, state, steps) {
  for (let i = 0; i < steps; i++) {
    state = entity.update(state);
  }
  return state;
}

function parseRecipe(text) {
  return text.split(",").map((item) => {
    const [, op, operand] = /^(add|mul|xor|shr):(\d+)$/.exec(item) ?? [];
    const value = Number(operand);
    if (!op || value > 0xffffffff || (op === "shr" && value > 31))
      throw new Error("invalid recipe instruction");
    return [op, value];
  });
}

function interpretRecipe(program, state, steps) {
  for (let i = 0; i < steps; i++) {
    for (const [op, operand] of program) {
      switch (op) {
        case "add": state = (state + operand) | 0; break;
        case "mul": state = Math.imul(state, operand); break;
        case "xor": state ^= operand; break;
        case "shr": state >>>= operand; break;
      }
    }
    state ^= (state << 11) + 2654435769 + i;
  }
  return state;
}

function compileRecipe(program) {
  const ops = {
    add: (value) => `state = (state + ${value}) | 0;`,
    mul: (value) => `state = Math.imul(state, ${value});`,
    xor: (value) => `state ^= ${value};`,
    shr: (value) => `state >>>= ${value};`,
  };
  const expression = program.map(([op, value]) => ops[op](value)).join("\n");
  return new Function("state", "steps", `
    for (let i = 0; i < steps; i++) {
      ${expression}
      state ^= (state << 11) + 2654435769 + i;
    }
    return state;
  `);
}

const [mode, workload, stepText, batchText, warmupText, sampleText, recipeText] = process.argv.slice(2);
const [steps, batches, warmups, samples] = [stepText, batchText, warmupText, sampleText].map(Number);
if (![steps, batches, warmups, samples].every((n) => Number.isInteger(n) && n <= 0x7fffffff)
    || steps < 1 || batches < 1 || warmups < 0 || samples < 1
    || !["dispatch", "recipe-jit", "recipe-vm"].includes(mode)
    || !["mono-a", "mono-b", "mono-c", "poly8", "recipe"].includes(workload))
  throw new Error("expected mode workload steps batches warmups samples recipe");

const program = mode.startsWith("recipe-") ? parseRecipe(recipeText) : null;
const compiled = mode === "recipe-jit" ? compileRecipe(program) : null;

function runSample(currentWorkload = workload) {
  let digest = 2166136261;
  for (let batch = 0; batch < batches; batch++) {
    const state = Math.imul(0x9e3779b9, batch + 1);
    let kind = currentWorkload === "mono-b" ? 1 : currentWorkload === "mono-c" ? 2 : 0;
    if (currentWorkload === "poly8") kind = (batch * 5) & 7;
    let result;
    if (mode === "dispatch") result = simulate(entities[kind], state, steps);
    else if (compiled) result = compiled(state, steps);
    else result = interpretRecipe(program, state, steps);
    digest = Math.imul(digest ^ result, 16777619);
  }
  return digest >>> 0;
}

let warmupDigest = 0;
for (let i = 0; i < warmups; i++) warmupDigest = (warmupDigest + runSample()) >>> 0;
console.log(JSON.stringify({warmupDigest}));

for (let i = 0; i < samples; i++) {
  const start = performance.now();
  const digest = runSample();
  const ns = Math.round((performance.now() - start) * 1e6);
  console.log(JSON.stringify({ns, digest}));
}

if (process.env.BENCH_FLIP === "1" && mode === "dispatch" && workload === "mono-a")
  console.log(JSON.stringify({afterTypeChange: runSample("mono-b")}));
