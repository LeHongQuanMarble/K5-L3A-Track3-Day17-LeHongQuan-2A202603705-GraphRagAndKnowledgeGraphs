# Benchmark results

25 questions · generator = MODEL_STRONG (`claude-sonnet-5-5`) · judge = same model, judge cost excluded

prices (USD per 1M tokens in / out, as recorded per row): strong 2 / 10 · fast 0.1 / 0.5

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 10% | 0% | 6.39 | 1.0 | 47 / 228 | 0.0024 | 0 |
| flat | 94% | 93% | 4.27 | 1.0 | 1117 / 121 | 0.0034 | 0 |
| agentic | 94% | 92% | 9.18 | 2.3 | 2191 / 173 | 0.0032 | 0 |
| wiki | 84% | 96% | 4.20 | 1.0 | 2135 / 113 | 0.0054 | 0 |
| graph | 94% | 98% | 6.92 | 1.0 | 2620 / 134 | 0.0066 | 0 |
| hybrid | 96% | 98% | 6.79 | 1.0 | 2842 / 135 | 0.0070 | 0 |
| hybrid_v2 | 94% | 98% | 7.31 | 1.0 | 2951 / 138 | 0.0073 | 0 |
| hybrid_v1 | 88% | 98% | 4.83 | 1.0 | 2713 / 127 | 0.0067 | 0 |
| graph_v1 | 88% | 96% | 4.83 | 1.0 | 2653 / 117 | 0.0065 | 0 |
| global | 84% | 100% | 7.05 | 1.0 | 18103 / 128 | 0.0375 | 0 |
| global_mr | 86% | 91% | 463.80 | 21.0 | 20355 / 784 | 0.0054 | 0 |

## Accuracy by question type

| type | closed_book | flat | agentic | wiki | graph | hybrid | hybrid_v2 | hybrid_v1 | graph_v1 | global | global_mr |
|---|---|---|---|---|---|---|---|---|---|---|---|
| aggregation (n=2) | 0% | 75% | 75% | 75% | 75% | 75% | 75% | 75% | 75% | 75% | 75% |
| conflict (n=1) | 0% | 50% | 50% | 100% | 50% | 50% | 50% | 50% | 50% | 100% | 100% |
| cross_component (n=3) | 0% | 100% | 100% | 67% | 100% | 100% | 100% | 67% | 67% | 83% | 83% |
| multi_hop (n=4) | 12% | 88% | 88% | 100% | 100% | 100% | 88% | 88% | 88% | 88% | 100% |
| single_hop (n=13) | 4% | 100% | 100% | 81% | 96% | 100% | 100% | 96% | 96% | 81% | 81% |
| unanswerable (n=2) | 75% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |

## One-off indexing cost

| index | LLM calls | tokens in / out | LLM time (s) | cost (USD) |
|---|---|---|---|---|
| graph | 110 | 122342 / 53687 | 834.6 | 0.7816 |
| wiki | 132 | 209507 / 76777 | 1048.1 | 0.5664 |
| global | 20 | 37916 / 17805 | 202.1 | 0.2539 |

## Per-question scores

| id | type | closed_book | flat | agentic | wiki | graph | hybrid | hybrid_v2 | hybrid_v1 | graph_v1 | global | global_mr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q01 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q02 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 |
| q03 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 | 0.5 | 0.5 | 1.0 | 0.5 |
| q04 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q05 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q06 | multi_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q07 | aggregation | 0.0 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| q08 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 |
| q09 | cross_component | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q10 | cross_component | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q11 | conflict | 0.0 | 0.5 | 0.5 | 1.0 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 1.0 | 1.0 |
| q12 | single_hop | 0.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 |
| q13 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q14 | cross_component | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 1.0 | 1.0 |
| q15 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q16 | single_hop | 0.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q17 | multi_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q18 | multi_hop | 0.0 | 0.5 | 0.5 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 | 0.5 | 0.5 | 1.0 |
| q19 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q20 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q21 | aggregation | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q22 | single_hop | 0.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q23 | multi_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q24 | unanswerable | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q25 | unanswerable | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

Prices come from PRICE_* in .env at run time (placeholders unless you set them); indexing cost is priced when the index is built. Latency = max(wall time, recorded LLM time): cache hits replay the original call latency.
