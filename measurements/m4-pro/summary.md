| Workload | Variant | n | Median ns/step | Q1–Q3 | Process startup, ms |
| --- | --- | ---: | ---: | ---: | ---: |
| mono-a | Bun / JavaScriptCore | 30 | 0.451 | 0.447–0.466 | 6.92 |
| mono-a | clang -O3 direct | 30 | 0.455 | 0.443–0.478 | 2.26 |
| mono-a | clang -O3 + LTO direct | 30 | 0.459 | 0.450–0.486 | 2.18 |
| mono-a | Node / V8 | 30 | 0.481 | 0.461–0.501 | 84.27 |
| mono-a | clang -O3 + LTO + PGO (mono-a) | 30 | 0.498 | 0.481–0.536 | 2.31 |
| mono-a | clang -O3 + LTO | 30 | 0.704 | 0.690–0.740 | 2.29 |
| mono-a | clang -O3 + host CPU | 30 | 0.712 | 0.693–0.746 | 2.52 |
| mono-a | clang -O3 | 30 | 0.718 | 0.679–0.737 | 2.16 |
| mono-a | clang -O3 + LTO + PGO (poly8) | 30 | 0.739 | 0.714–0.784 | 2.30 |
| mono-a | clang -O3 + LTO + PGO (mono-c) | 30 | 1.728 | 1.694–1.768 | 2.39 |
| mono-a | clang -O3 + LTO + PGO (mono-b) | 30 | 1.828 | 1.758–1.896 | 2.39 |
| mono-a | Node / V8 without inlining | 30 | 3.914 | 3.853–3.989 | 89.69 |
| mono-a | Node / V8 --jitless | 30 | 16.790 | 16.663–16.947 | 88.80 |
| mono-b | clang -O3 direct | 30 | 0.447 | 0.443–0.466 | 2.58 |
| mono-b | clang -O3 + LTO direct | 30 | 0.454 | 0.444–0.478 | 2.13 |
| mono-b | Bun / JavaScriptCore | 30 | 0.480 | 0.460–0.503 | 6.80 |
| mono-b | Node / V8 | 30 | 0.490 | 0.467–0.511 | 84.86 |
| mono-b | clang -O3 + LTO + PGO (mono-b) | 30 | 0.491 | 0.483–0.500 | 2.15 |
| mono-b | clang -O3 + LTO + PGO (poly8) | 30 | 0.719 | 0.704–0.746 | 2.56 |
| mono-b | clang -O3 | 30 | 0.722 | 0.692–0.764 | 2.50 |
| mono-b | clang -O3 + host CPU | 30 | 0.728 | 0.696–0.792 | 2.59 |
| mono-b | clang -O3 + LTO | 30 | 0.734 | 0.694–0.764 | 2.43 |
| mono-b | clang -O3 + LTO + PGO (mono-c) | 30 | 1.748 | 1.711–1.815 | 2.52 |
| mono-b | clang -O3 + LTO + PGO (mono-a) | 30 | 1.806 | 1.776–1.838 | 2.25 |
| mono-b | Node / V8 without inlining | 30 | 3.890 | 3.841–3.976 | 88.94 |
| mono-b | Node / V8 --jitless | 30 | 17.028 | 16.947–17.187 | 88.08 |
| mono-c | Bun / JavaScriptCore | 30 | 0.916 | 0.899–0.965 | 6.86 |
| mono-c | Node / V8 | 30 | 0.923 | 0.900–0.976 | 85.33 |
| mono-c | clang -O3 + LTO + PGO (mono-c) | 30 | 0.946 | 0.927–0.986 | 2.35 |
| mono-c | clang -O3 + LTO direct | 30 | 0.947 | 0.929–1.015 | 2.28 |
| mono-c | clang -O3 direct | 30 | 0.951 | 0.919–1.019 | 2.19 |
| mono-c | clang -O3 + host CPU | 30 | 0.991 | 0.930–1.027 | 2.28 |
| mono-c | clang -O3 | 30 | 1.000 | 0.944–1.086 | 2.58 |
| mono-c | clang -O3 + LTO + PGO (poly8) | 30 | 1.083 | 1.050–1.115 | 2.25 |
| mono-c | clang -O3 + LTO | 30 | 1.083 | 1.047–1.181 | 2.46 |
| mono-c | clang -O3 + LTO + PGO (mono-a) | 30 | 1.791 | 1.757–1.860 | 2.54 |
| mono-c | clang -O3 + LTO + PGO (mono-b) | 30 | 1.898 | 1.868–1.922 | 2.31 |
| mono-c | Node / V8 without inlining | 30 | 3.898 | 3.851–3.946 | 89.50 |
| mono-c | Node / V8 --jitless | 30 | 27.481 | 27.083–28.328 | 88.47 |
| poly8 | clang -O3 direct | 30 | 0.789 | 0.776–0.823 | 2.43 |
| poly8 | clang -O3 + LTO direct | 30 | 0.841 | 0.813–0.886 | 2.47 |
| poly8 | clang -O3 | 30 | 0.910 | 0.877–1.011 | 2.45 |
| poly8 | clang -O3 + host CPU | 30 | 0.923 | 0.890–1.060 | 2.24 |
| poly8 | clang -O3 + LTO + PGO (poly8) | 30 | 0.967 | 0.948–1.016 | 2.43 |
| poly8 | clang -O3 + LTO | 30 | 0.983 | 0.958–1.003 | 2.20 |
| poly8 | clang -O3 + LTO + PGO (mono-b) | 30 | 1.633 | 1.593–1.673 | 2.49 |
| poly8 | clang -O3 + LTO + PGO (mono-c) | 30 | 1.673 | 1.643–1.684 | 2.14 |
| poly8 | clang -O3 + LTO + PGO (mono-a) | 30 | 1.674 | 1.591–1.699 | 2.51 |
| poly8 | Bun / JavaScriptCore | 30 | 2.121 | 2.068–2.180 | 7.08 |
| poly8 | Node / V8 | 30 | 5.560 | 5.495–5.774 | 84.61 |
| poly8 | Node / V8 without inlining | 30 | 5.657 | 5.521–5.784 | 89.31 |
| poly8 | Node / V8 --jitless | 30 | 27.666 | 27.325–27.984 | 88.63 |
| recipe | clang -O3 native recipe | 30 | 3.426 | 3.333–3.525 | 2.21 |
| recipe | clang -O3 + host CPU native recipe | 30 | 3.524 | 3.361–3.623 | 2.43 |
| recipe | Node / V8 | 30 | 3.723 | 3.636–3.825 | 84.98 |
| recipe | Bun / JavaScriptCore | 30 | 4.214 | 4.133–4.379 | 6.74 |
| recipe | clang -O3 + LTO recipe interpreter | 30 | 12.351 | 12.066–12.909 | 2.26 |
| recipe | clang -O3 recipe interpreter | 30 | 12.692 | 12.259–13.049 | 2.18 |
| recipe | Node / V8 --jitless | 30 | 37.676 | 37.304–37.922 | 87.87 |
| recipe | Node / V8 recipe interpreter | 30 | 59.927 | 56.769–65.370 | 84.67 |
