| Way of asking | Items | Right | Median time | 95th percentile | easy | original | hard | Tokens written |
|---|---|---|---|---|---|---|---|---|
| gemma4-e4b, written | 231 | 0.766 | 0.35 s | 2.08 s | 0.28 s | 0.27 s | 0.75 s | 15 |
| gemma4-e4b, letter, all orders | 231 | 0.758 | 0.49 s | 3.74 s | 0.46 s | 0.36 s | 0.94 s | 0 |
| gemma4-e4b, letter | 231 | 0.736 | 0.13 s | 1.60 s | 0.11 s | 0.11 s | 0.37 s | 0 |
| gemma4-e4b, written, thinking | 231 | 0.913 | 2.64 s | 12.97 s | 1.31 s | 1.89 s | 6.40 s | 416 |
| nimble, trained | 231 | 0.797 | 0.41 s | 5.03 s | 0.33 s | 0.36 s | 1.18 s | 0 |

Paired: how many times faster (median over items), and difference in accuracy

- gemma4-e4b, written against gemma4-e4b, letter, all orders: 1.3 times; +0.009 [-0.026, +0.043]
- gemma4-e4b, written against gemma4-e4b, letter: 0.4 times; +0.030 [-0.013, +0.074]
- gemma4-e4b, written against gemma4-e4b, written, thinking: 6.4 times; -0.147 [-0.199, -0.100]
- gemma4-e4b, written against nimble, trained: 1.3 times; -0.030 [-0.078, +0.022]
- gemma4-e4b, letter, all orders against gemma4-e4b, letter: 0.4 times; +0.022 [-0.009, +0.052]
- gemma4-e4b, letter, all orders against gemma4-e4b, written, thinking: 5.0 times; -0.156 [-0.212, -0.104]
- gemma4-e4b, letter, all orders against nimble, trained: 1.3 times; -0.039 [-0.087, +0.013]
- gemma4-e4b, letter against gemma4-e4b, written, thinking: 14.4 times; -0.177 [-0.234, -0.121]
- gemma4-e4b, letter against nimble, trained: 3.1 times; -0.061 [-0.113, -0.009]
- gemma4-e4b, written, thinking against nimble, trained: 0.2 times; +0.117 [+0.065, +0.173]

| Many questions about one text | 1 | 5 | 20 |
|---|---|---|---|
| gemma4-e4b, letter | 0.16 s | 0.41 s | 1.50 s |
| gemma4-e4b, written | 0.25 s | 0.37 s | 1.07 s |
| nimble, trained | 0.33 s | 0.94 s | 2.65 s |

Failed calls: 0. Replies cut at the token limit: 0.
