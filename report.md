# Zippto Night Owl: are late-night orders making or losing money?

**Answer: losing.** A night order loses Rs 21.52; a day order earns Rs 97.17 (28 September to 22 November 2026).

Night = 00:00 to 04:00 IST. Code: `zippto_night_owl.ipynb`. Dashboard: `app.py`.

## M1. Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate orders | 3,702 | Kept one row per `order_id` |
| Test orders | 917 raw, 900 after duplicates | Removed |
| City spellings | 102,359 raw | Merged into 4 cities |
| UTC and IST mixed | 102,224 raw | Added 5h30m to UTC rows |
| Negative refund rows | 10,128 raw, 10,005 after duplicates | Linked to the original order |
| Cancelled orders | 8,793 raw, 8,661 after cleaning | Removed |

**Before:** 340,249 rows. **After:** 316,981 delivered orders.

Refunds are dated 6 hours after their order, so night/day follows the order's time. No city mismatches across tables and no orders before signup were found. 70 orders with GMV above Rs 2,500 were kept.

## M2. Unit economics (since launch, Rs per order)

Net revenue = 22% of (GMV - discount) + delivery fee.

| | Night | Day |
|---|---|---|
| GMV | 475.08 | 575.30 |
| Discount | 10.84 | 11.73 |
| Net revenue | 113.71 | 138.99 |
| Rider | 58.00 | 34.81 |
| Packaging | 7.00 | 7.00 |
| Night store | 70.23 | 0.00 |
| **Margin** | **-21.52** | **97.17** |

Margin by hour band and city:

| Hours | Bengaluru | Mumbai | Gurugram | Hyderabad |
|---|---|---|---|---|
| 00-04 | -1.77 | -9.41 | -50.65 | -52.14 |
| 04-12 | 97.70 | 97.62 | 98.12 | 96.94 |
| 12-18 | 98.93 | 97.93 | 98.86 | 97.84 |
| 18-22 | 97.02 | 98.07 | 98.25 | 98.24 |
| 22-24 | 88.85 | 90.41 | 90.26 | 91.37 |

**Night orders are not margin-positive in any city.** A night store needs about 47 orders a night to break even and averages about 33. If full refunds are also deducted, margin is -34.44 at night and 86.76 by day.

## M3. The 12 questions

Each query is pandas code from the notebook.

### Q1. Delivered orders after cleaning
**Answer:** 316,981
```python
a1 = pd.DataFrame({'delivered_orders': [len(clean)]}); a1
```

### Q2. Net GMV by city since launch
**Answer:** Bengaluru 32,123,772; Mumbai 29,164,027; Gurugram 17,017,373; Hyderabad 16,815,853
```python
s = clean[clean.since_launch]
a2 = s.groupby('city')[['gmv', 'refund_amt']].sum()
a2['net_gmv'] = a2.gmv - a2.refund_amt
a2 = a2.sort_values('net_gmv', ascending=False).round(2).reset_index(); a2
```

### Q3. Night share of orders (%)
**Answer:** 16.89%
```python
a3 = pd.DataFrame({'night_share_pct': [round(100 * clean[clean.since_launch].is_night.mean(), 2)]}); a3
```

### Q4. AOV, night and day
**Answer:** night Rs 475.08, day Rs 575.3
```python
a4 = clean[clean.since_launch].groupby('is_night').gmv.mean().round(2).sort_index(ascending=False).reset_index(name='aov'); a4
```

### Q5. On-time %
**Answer:** night 80.31%, day 66.58%
```python
s = clean[clean.since_launch]
on_time = s.delivered_minutes <= s.promised_minutes
a5 = (100 * on_time.groupby(s.is_night).mean()).round(2).sort_index(ascending=False).reset_index(name='on_time_pct'); a5
```

### Q6. Contribution margin per order
**Answer:** night Rs -21.52, day Rs 97.17
```python
def margin_table(by):
    t = econ[econ.since_launch].groupby(by).agg(orders=('order_id', 'size'), gmv=('gmv', 'sum'), discount=('discount', 'sum'),
        net_rev=('net_rev', 'sum'), rider=('rider', 'sum'), packaging=('packaging', 'sum'), refunds=('refund_amt', 'sum')).reset_index()
    t = t.merge(store_cost[['city', 'night_store_cost']], on='city')
    t['store_cost'] = np.where(t.is_night, t.night_store_cost, 0)
    t['margin'] = t.net_rev - t.rider - t.packaging - t.store_cost
    return t

t = margin_table(['is_night', 'city']).groupby('is_night')[['margin', 'orders']].sum()
a6 = (t.margin / t.orders).round(2).sort_index(ascending=False).reset_index(name='margin_per_order'); a6
```

### Q7. City with the worst night margin
**Answer:** Hyderabad (Rs -52.14)
```python
def margin_table(by):
    t = econ[econ.since_launch].groupby(by).agg(orders=('order_id', 'size'), gmv=('gmv', 'sum'), discount=('discount', 'sum'),
        net_rev=('net_rev', 'sum'), rider=('rider', 'sum'), packaging=('packaging', 'sum'), refunds=('refund_amt', 'sum')).reset_index()
    t = t.merge(store_cost[['city', 'night_store_cost']], on='city')
    t['store_cost'] = np.where(t.is_night, t.night_store_cost, 0)
    t['margin'] = t.net_rev - t.rider - t.packaging - t.store_cost
    return t

t = margin_table(['is_night', 'city'])
t = t[t.is_night]
a7 = t.assign(margin_per_night_order=(t.margin / t.orders).round(2)).sort_values('margin_per_night_order')
a7 = a7[['city', 'margin_per_night_order']].reset_index(drop=True); a7
```

### Q8. Night repeat rate (%)
**Answer:** 85.72%
```python
n = clean[clean.since_launch & clean.is_night].groupby('customer_id').size()
a8 = pd.DataFrame({'night_customers': [len(n)], 'repeaters': [(n >= 2).sum()], 'repeat_rate_pct': [round(100 * (n >= 2).mean(), 2)]}); a8
```

### Q9. Refund rate (%)
**Answer:** night 2.719%, day 1.81%
```python
t = clean[clean.since_launch].groupby('is_night')[['refund_amt', 'gmv']].sum()
a9 = (100 * t.refund_amt / t.gmv).round(3).sort_index(ascending=False).reset_index(name='refund_rate_pct'); a9
```

### Q10. Duplicate rows removed
**Answer:** 3,702
```python
a10 = pd.DataFrame({'duplicate_rows_removed': [len(orders) - len(dedup)]}); a10
```

### Q11. Raw UTC rows
**Answer:** 102,224
```python
a11 = pd.DataFrame({'raw_utc_rows': [orders.created_at.str.endswith('Z').sum()]}); a11
```

### Q12. Night orders per assigned user
**Answer:** free 0.7467, control 0.6501, lift 14.85%
```python
night = clean[clean.since_launch & clean.is_night].merge(assignment, on='customer_id')
a12 = pd.DataFrame({'n': assignment.experiment_group.value_counts(), 'k': night.experiment_group.value_counts()})
a12['per_user'] = a12.k / a12.n
a12['lift_pct'] = (100 * (a12.per_user / a12.per_user['control'] - 1)).round(2)
a12 = a12.rename_axis('experiment_group').sort_index().reset_index(); a12
```

## M4. Experiment: free night delivery vs control

**Randomisation:** 21,098 free, 20,902 control. Group size (p = 0.34), city mix (p = 0.49) and pre-launch orders (p = 0.83) are balanced. Tenure differs very slightly (p = 0.009, standardised difference -0.026).

| Measure | Control | Free | Difference (95% CI) |
|---|---|---|---|
| Users ordering at night | 21.18% | 21.53% | +0.35 points (-0.43 to 1.14) |
| Night orders per user | 0.650 | 0.747 | +0.097 (0.067 to 0.126) |
| All orders per user | 4.071 | 4.201 | +0.129 (0.064 to 0.195) |
| Night order value (Rs) | 474.54 | 475.54 | +0.99 (-4.21 to 6.19) |
| Margin per night order (Rs)* | 61.99 | 37.26 | -24.73 (-25.87 to -23.59) |
| Total margin per user (Rs)* | 371.84 | 364.37 | -7.47 (-13.77 to -1.16) |

*Before night store cost.

**Novelty:** weekly lift in night orders for weeks 1 to 8 was 36.6%, 27.2%, 12.0%, 14.4%, 10.2%, 12.5%, 7.5% and 0.0%.

![Weekly experiment effect](novelty.png)

**Conclusion:** free delivery raised night orders early on, the lift faded, and margin per user fell.

**Limits:** 8 weeks only; everyone got night delivery, so its own effect on demand cannot be measured; users share riders and stores; several metrics were tested.

## M5. Dashboard

**Live dashboard:** <https://zippto-night-owl-nhwio6q8tenqun2keah6o9.streamlit.app>

`app.py` (Streamlit) shows orders, GMV, average order value, margin per order, repeat rate and on-time %, filtered by city, hour band, week and experiment group, with drill-down from city to store to order.

## M6. CFO memo

**To:** CFO  **Date:** 23 December 2026  **Data:** 28 September to 22 November 2026

### Decision
1. **End free night delivery** and charge all users the Rs 25 fee.
2. **Stop night delivery in Gurugram and Hyderabad.**
3. **Keep Bengaluru and Mumbai for 8 more weeks**, subject to the refund check below.

### Evidence
**1. Nights lose money.** A night order loses Rs 21.52; a day order earns Rs 97.17. The 8-week night loss is Rs 6.32 lakh.

**2. Free delivery does not pay back.** Night orders per user rose 14.9%, but the weekly lift fell from 37% to 0%. Total margin per user before store cost fell Rs 7.47 (95% CI Rs 1.16 to 13.77). Daytime orders showed no clear change.

**3. Two cities lack demand.** With everyone paying the fee:

| City | Orders per store-night | Break-even | 8-week margin (Rs lakh) |
|---|---|---|---|
| Bengaluru | 42.6 | 37.2 | +0.75 |
| Mumbai | 36.7 | 37.1 | -0.06 |
| Gurugram | 21.1 | 37.7 | -2.27 |
| Hyderabad | 21.5 | 36.4 | -2.11 |

Keeping only Bengaluru and Mumbai gives about **+Rs 0.69 lakh per 8 weeks**, against -Rs 3.68 lakh if all four charge the fee.

### Risks
- **Refunds:** deducted in full, Bengaluru and Mumbai lose Rs 1.73 lakh instead of earning Rs 0.69 lakh. Confirm how to cost them first.
- **Habit and loyalty:** 86% of night customers ordered at night again. Eight weeks cannot show a lasting habit, and the effect of closing on daytime loyalty is untested.
- **Forecast:** it assumes fee-paying demand holds and no night orders move to daytime.

### Review after 8 weeks
- Bengaluru and Mumbai each need at least 38 orders per store-night; otherwise close or merge night stores.
- Track daytime orders of former night customers in Gurugram and Hyderabad.

## M7. AI judgment

**Tool:** Claude (Anthropic).

### Where AI helped
- Profiled the raw files and found the data problems.
- Wrote and ran the cleaning, pandas queries, margin build-up and experiment statistics.
- Drafted the report, CFO memo and dashboard code.

### How the work was checked
- Notebook assertions: duplicate pairs agree on time, city, value, status and customer; every refund matches a delivered order.
- I gave the raw dataset to ChatGPT separately and then had it rerun. Both runs gave the same figures, which differed from ours on Q2 to Q6, Q8, Q9, Q12 and the Q7 value. Tracing this with Claude showed its run had lost the date on 238,025 of 340,249 rows because of mixed date formats. With all date formats read, its code gave the same results as ours for all 12 questions.
- The dashboard was run with several filter combinations, and the notebook's results were compared before and after the rewrite.

### One place AI was wrong
An early exploratory query counted all rows by hour and appeared to show 1,461 night orders before night delivery had launched. They were refund rows, stamped 6 hours after evening orders. Breaking the rows down by status showed this. Night/day is now assigned from the original order's time.

The first memo draft also left out that deducting refunds turns the two-city plan from a gain into a loss. This is now listed as a risk.

## Bonus

### Do night users order more by day?
Not meaningfully.

| Users with a day order since launch | Users | Day orders before launch | Day orders since launch |
|---|---|---|---|
| Night users | 7,740 | 3.81 | 3.99 |
| Day-only users | 28,612 | 3.73 | 3.97 |

This is a comparison of self-selected groups, not proof of cause.

### 4-week night demand forecast
| Week ahead | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Night orders (all cities) | 3,439 | 3,388 | 3,337 | 3,286 |

Method: linear trend plus weekday effect. Error on the last 2 weeks held out was 4.5% (mean absolute percentage). The last actual week had 3,538 orders. It assumes current fees; ending free delivery would probably lower demand.

### Ask the data
The dashboard has a chat box that answers typed questions by matching keywords (measure, city, night or day, week, experiment group). It is not an AI model and rejects words it does not know.
