# M7: AI judgment

**Tool:** Claude (Anthropic).

## Where AI helped
- Profiled the raw files and found the data problems.
- Wrote and ran the cleaning, pandas queries, margin build-up and experiment statistics.
- Drafted the report, CFO memo and dashboard code.

## How the work was checked
- Notebook assertions: duplicate pairs agree on time, city, value, status and customer; every refund matches a delivered order.
- The notebook was first written in SQL and then rewritten in pandas; both versions gave the same 12 answers. The same AI wrote both, so this is not an independent check.
- The dashboard was run with several filter combinations, and the notebook's results were compared before and after the rewrite.
- A separate AI agent was asked to verify the results but hit a usage limit and returned nothing.

## One place AI was wrong
An early exploratory query counted all rows by hour and appeared to show 1,461 night orders before night delivery had launched. They were refund rows, stamped 6 hours after evening orders. Breaking the rows down by status showed this. Night/day is now assigned from the original order's time.

The first memo draft also left out that deducting refunds turns the two-city plan from a gain into a loss. This is now listed as a risk.
