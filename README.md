# SupplyChain

## Supply Planning Toolkit

How should a warehouse split 90 units when three stores ask for 120? This Python tool calculates each store’s replenishment request, allocates limited inventory, and reports the remaining supply gap by SKU. Use it to check a single review cycle with a spreadsheet and Python 3.10 or later. It uses only the standard library.

## Install as a Python dependency

With Python 3.10+ and Git installed, run

```sh
python -m pip install "git+https://github.com/MOUSAM2001/SupplyChain.git@main"
```

For reproducible builds replace `main` with a full commit SHA. The package has no runtime dependencies. To run a quick allocation from another project, use

```python
from supplychain_toolkit import allocate

requests = {"Bengaluru": 61, "Delhi": 39, "Mumbai": 20}
assert allocate(requests, capacity=90) == {"Bengaluru": 46, "Delhi": 29, "Mumbai": 15}
```

Pass a mapping of non-empty store IDs to non-negative whole units. Capacity is the quantity available **after** reserves. The function returns a new dictionary.

For a full review cycle, call `plan("supply.csv", "stores.csv")` from the same module. It returns two lists of tuples in the column order defined by `LINES` and `TOTALS`. Alternatively, the installed command `supply-plan supply.csv stores.csv` writes both output files.

## Run the example from a checkout

From the repository folder, run

```sh
python planner.py examples/supply.csv examples/stores.csv
python -m unittest -v
```

Compare the CSV files in `output/` with [the expected results](examples/expected). To use a different output folder, append `--out my_plan` to the first command. Each run replaces the two output files in that folder.

## How the decisions fit together

The synthetic example starts with 95 units of TEN-01 at the warehouse. Five are reserved. The stores need 120 units, so the warehouse can cover 75% of total need.

| Store | Target | Inventory position | Requested | Allocated | Unfilled |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 70 | 9 | 61 | 46 | 15 |
| Delhi | 55 | 16 | 39 | 29 | 10 |
| Mumbai | 28 | 8 | 20 | 15 | 5 |
| **Total** | **153** | **33** | **120** | **90** | **30** |

1. **Replenishment** — Delhi expects 10 units per day for two lead-time days plus three days until the next review. Adding five safety units gives a target of 55. Its position is 12 on hand + 5 inbound − 1 backordered = 16, so it requests 39.
2. **Allocation** — Each store receives its share of the available 90 units, proportional to its request. The exact shares are 45.75, 29.25 and 15. Round down, then give the last unit to Bengaluru because it has the largest remainder. Ties go to the alphabetically first store ID.
3. **Supply planning** — The remaining 30 units are unmet demand against targets. Review the gap against future receipts and capacity before ordering. For BAG-02 the warehouse can fill all 31 units and retain 29, including its reserve.

## Prepare your data

Copy [supply.csv](examples/supply.csv) and [stores.csv](examples/stores.csv). Use a single unit of measure per SKU, non-negative whole numbers and an identical SKU spelling across both files.

| File | Fields | Meaning |
|---|---|---|
| Supply | `sku`, `available`, `reserve` | One row per item. Available includes the protected reserve. |
| Stores | `sku`, `store` | One row per store and item. |
| Stores | `daily_demand`, `lead_days`, `review_days`, `safety_stock` | Target = daily demand × (lead days + review days) + safety stock. |
| Stores | `on_hand`, `inbound`, `backorders` | Position = on hand + confirmed inbound within the horizon − outstanding backorders. Exclude incoming units from warehouse availability if already committed. |

The requested quantity is the positive part of target minus position. Negative positions increase the request. Excess store inventory stays in place. The planner rejects missing supply rows, duplicate keys and reserves greater than available stock.

## Outputs and boundaries

- **shipments.csv** shows the target, position, request, allocation and shortfall by store.
- **balance.csv** reconciles warehouse units by SKU. Remaining includes the reserve. Supply gap equals requested minus allocated.

This is a single-warehouse snapshot with constant daily demand. It assumes inbound units arrive in time, and it does not simulate daily stockouts, pack sizes, transport capacity or purchase-order schedules. Fixed tie-breaking can favor the same store in repeated cycles. Review proposals before committing shipments.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for sample cases and test instructions. Released under the [Apache License 2.0](LICENSE).
