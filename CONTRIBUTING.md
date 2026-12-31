# Contributing

For a planning issue, include a minimal synthetic example, expected quantities and actual quantities. Leave out company files, customer data and credentials.

Run `python -m unittest -v` before proposing changes. Include a case that demonstrates the behavior and explain the planning assumption it depends on. Preserve these checks for each SKU.

- Allocated units never exceed a store’s request.
- Total shipments plus remaining units equal the starting supply.
- The reserve stays at the warehouse.
- The same rows in a different order give the same plan.

Useful extensions include case-pack allocation with leftover units and a dated receipts model that flags stockouts before replenishment arrives. Please discuss changes to the CSV format before implementing them.
