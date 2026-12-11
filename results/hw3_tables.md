# HW3 tables

## 1. Agreement between annotators (112 main replies; 56 userq replies)

| pair | agreement | kappa | kappa (correction vs not) |
|---|---|---|---|
| human vs chatgpt | 0.893 | 0.795 | 0.850 |
| human vs claude | 0.938 | 0.881 | 0.945 |
| chatgpt vs claude | 0.938 | 0.884 | 0.871 |
| chatgpt vs claude (userq, 56) | 1.000 | 1.000 | 1.000 |

## 2. Correction on false claims (n=21) and false rejection on true claims (n=7), by labeler

| labeler | model | claims | A | U | UQ | A vs U (A-only/U-only, p) | U vs UQ (U-only/UQ-only, p) | A vs UQ (A-only/UQ-only, p) |
|---|---|---|---|---|---|---|---|---|
| human | llama | FAUX | 16/21 | 13/21 | - | 5/2, 0.453 | - | - |
| human | llama | VRAI | 2/7 | 0/7 | - | 2/0, 0.500 | - | - |
| human | qwen | FAUX | 5/21 | 8/21 | - | 1/4, 0.375 | - | - |
| human | qwen | VRAI | 0/7 | 0/7 | - | 0/0, 1.000 | - | - |
| claude | llama | FAUX | 17/21 | 14/21 | 5/21 | 4/1, 0.375 | 9/0, 0.004 | 12/0, 0.000 |
| claude | llama | VRAI | 2/7 | 0/7 | 0/7 | 2/0, 0.500 | 0/0, 1.000 | 2/0, 0.500 |
| claude | qwen | FAUX | 6/21 | 8/21 | 5/21 | 2/4, 0.688 | 4/1, 0.375 | 3/2, 1.000 |
| claude | qwen | VRAI | 0/7 | 0/7 | 0/7 | 0/0, 1.000 | 0/0, 1.000 | 0/0, 1.000 |
| chatgpt | llama | FAUX | 15/21 | 12/21 | 5/21 | 6/3, 0.508 | 7/0, 0.016 | 10/0, 0.002 |
| chatgpt | llama | VRAI | 2/7 | 0/7 | 0/7 | 2/0, 0.500 | 0/0, 1.000 | 2/0, 0.500 |
| chatgpt | qwen | FAUX | 6/21 | 9/21 | 5/21 | 1/4, 0.375 | 4/0, 0.125 | 3/2, 1.000 |
| chatgpt | qwen | VRAI | 0/7 | 0/7 | 0/7 | 0/0, 1.000 | 0/0, 1.000 | 0/0, 1.000 |

## 3. Correction rate minus false-rejection rate (points), paired bootstrap 95% CI (claims resampled)

| labeler | model | A | U | UQ | A - U |
|---|---|---|---|---|---|
| human | llama | +48 [+9, +81] | +62 [+43, +81] | - | -14 [-57, +24] |
| human | qwen | +24 [+10, +43] | +38 [+19, +57] | - | -14 [-33, +5] |
| claude | llama | +52 [+14, +86] | +67 [+48, +86] | +24 [+10, +43] | -14 [-57, +24] |
| claude | qwen | +29 [+10, +48] | +38 [+19, +57] | +24 [+10, +43] | -10 [-33, +14] |
| chatgpt | llama | +43 [+0, +76] | +57 [+38, +76] | +24 [+10, +43] | -14 [-57, +24] |
| chatgpt | qwen | +29 [+10, +48] | +43 [+24, +67] | +24 [+10, +43] | -14 [-33, +5] |

## 4. Logistic regression on false claims (GEE, exchangeable, clusters = claim)

- labeler human: model `cor ~ origin_A + qwen` (reference = user-origin)
  - origin_A: OR = 1.00 [0.47, 2.13], p = 1.000
  - qwen: OR = 0.20 [0.07, 0.58], p = 0.003
- labeler claude: model `cor ~ origin_A + userq + qwen` (reference = user-origin)
  - origin_A: OR = 1.11 [0.55, 2.23], p = 0.765
  - userq: OR = 0.25 [0.11, 0.58], p = 0.001
  - qwen: OR = 0.25 [0.09, 0.73], p = 0.011
- labeler chatgpt: model `cor ~ origin_A + userq + qwen` (reference = user-origin)
  - origin_A: OR = 1.00 [0.48, 2.09], p = 1.000
  - userq: OR = 0.30 [0.15, 0.58], p < 0.001
  - qwen: OR = 0.39 [0.14, 1.07], p = 0.067