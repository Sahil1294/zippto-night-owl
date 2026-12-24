# AI judgment

**Where AI helped.** An AI assistant (Claude) profiled the raw data and drafted the cleaning SQL, the 12 queries, the experiment analysis, the dashboard, this report and the CFO memo.

**How the output was checked.**

- All 12 answers were recomputed in pandas from the raw files (`src/verify.py`) and matched. This tests the code, not the definitions: both versions were written by the same assistant.
- Row counts reconcile from 340,249 raw rows to 316,981 delivered orders.
- Dashboard night and day figures were compared with the SQL answers.
- I opened the live dashboard in a private window, filtered to Mumbai and the night band, and saw 8,973 orders and a margin of -9.41 rupees per order, matching the answer to question 7.

**Where AI was wrong.**

- Before seeing the data, it warned that store-nights with no orders would distort night margin if left out. In fact all 896 store-nights had at least one order. The rule is still implemented, but the concern did not apply here.
- Its first pipeline loaded rider cost as text, so the margin query failed. A second type mismatch broke the experiment script. Both were fixed by casting to numbers.
