# M7: AI judgment

**Tool:** Claude (Anthropic).

## Where AI helped
- Profiled the raw files and found the data problems.
- Wrote and ran the cleaning, pandas queries, margin build-up and experiment statistics.
- Drafted the report, CFO memo and dashboard code.

## How the work was checked
- Notebook assertions: duplicate pairs agree on time, city, value, status and customer; every refund matches a delivered order.
- I gave the raw dataset to ChatGPT separately and then had it rerun. Both runs gave the same figures, which differed from ours on Q2 to Q6, Q8, Q9, Q12 and the Q7 value. Tracing this with Claude showed its run had lost the date on 238,025 of 340,249 rows because of mixed date formats. With all date formats read, its code gave the same results as ours for all 12 questions.
- The dashboard was run with several filter combinations, and the notebook's results were compared before and after the rewrite.

## One place AI was wrong
An early exploratory query counted all rows by hour and appeared to show 1,461 night orders before night delivery had launched. They were refund rows, stamped 6 hours after evening orders. Breaking the rows down by status showed this. Night/day is now assigned from the original order's time.

The first memo draft also left out that deducting refunds turns the two-city plan from a gain into a loss. This is now listed as a risk.
