# Zippto Night Owl: answer table
Each query is pandas code run in the notebook. `clean`, `econ` and `store_cost` are tables built there.

## Q1. Delivered orders after cleaning
**Answer:** 316,981
```python
a1 = pd.DataFrame({'delivered_orders': [len(clean)]}); a1
```

## Q2. Net GMV by city since launch
**Answer:** Bengaluru 32,123,772; Mumbai 29,164,027; Gurugram 17,017,373; Hyderabad 16,815,853
```python
s = clean[clean.since_launch]
a2 = s.groupby('city')[['gmv', 'refund_amt']].sum()
a2['net_gmv'] = a2.gmv - a2.refund_amt
a2 = a2.sort_values('net_gmv', ascending=False).round(2).reset_index(); a2
```

## Q3. Night share of orders (%)
**Answer:** 16.89%
```python
a3 = pd.DataFrame({'night_share_pct': [round(100 * clean[clean.since_launch].is_night.mean(), 2)]}); a3
```

## Q4. AOV, night and day
**Answer:** night Rs 475.08, day Rs 575.3
```python
a4 = clean[clean.since_launch].groupby('is_night').gmv.mean().round(2).sort_index(ascending=False).reset_index(name='aov'); a4
```

## Q5. On-time %
**Answer:** night 80.31%, day 66.58%
```python
s = clean[clean.since_launch]
on_time = s.delivered_minutes <= s.promised_minutes
a5 = (100 * on_time.groupby(s.is_night).mean()).round(2).sort_index(ascending=False).reset_index(name='on_time_pct'); a5
```

## Q6. Contribution margin per order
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

## Q7. City with the worst night margin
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

## Q8. Night repeat rate (%)
**Answer:** 85.72%
```python
n = clean[clean.since_launch & clean.is_night].groupby('customer_id').size()
a8 = pd.DataFrame({'night_customers': [len(n)], 'repeaters': [(n >= 2).sum()], 'repeat_rate_pct': [round(100 * (n >= 2).mean(), 2)]}); a8
```

## Q9. Refund rate (%)
**Answer:** night 2.719%, day 1.81%
```python
t = clean[clean.since_launch].groupby('is_night')[['refund_amt', 'gmv']].sum()
a9 = (100 * t.refund_amt / t.gmv).round(3).sort_index(ascending=False).reset_index(name='refund_rate_pct'); a9
```

## Q10. Duplicate rows removed
**Answer:** 3,702
```python
a10 = pd.DataFrame({'duplicate_rows_removed': [len(orders) - len(dedup)]}); a10
```

## Q11. Raw UTC rows
**Answer:** 102,224
```python
a11 = pd.DataFrame({'raw_utc_rows': [orders.created_at.str.endswith('Z').sum()]}); a11
```

## Q12. Night orders per assigned user
**Answer:** free 0.7467, control 0.6501, lift 14.85%
```python
night = clean[clean.since_launch & clean.is_night].merge(assignment, on='customer_id')
a12 = pd.DataFrame({'n': assignment.experiment_group.value_counts(), 'k': night.experiment_group.value_counts()})
a12['per_user'] = a12.k / a12.n
a12['lift_pct'] = (100 * (a12.per_user / a12.per_user['control'] - 1)).round(2)
a12 = a12.rename_axis('experiment_group').sort_index().reset_index(); a12
```
