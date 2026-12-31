"""Plan one review cycle for one distribution centre and multiple stores."""
import argparse
import csv
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path

SUPPLY = ("sku", "available", "reserve")
STORES = ("sku", "store", "daily_demand", "lead_days", "review_days",
          "safety_stock", "on_hand", "inbound", "backorders")
LINES = ("sku", "store", "target", "position", "requested", "allocated", "unfilled")
TOTALS = ("sku", "available", "reserve", "requested", "allocated", "remaining", "supply_gap")


def read_rows(path, columns):
    """Validate column names and non-negative whole units before planning."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if sorted(rows.fieldnames or []) != sorted(columns):
            raise ValueError(f"{path} needs these columns: {', '.join(columns)}")
        for row in rows:
            where = f"{path} line {rows.line_num}"
            if None in row or any(not (v or "").strip() for v in row.values()):
                raise ValueError(f"{where} has missing or extra cells")
            for key, value in row.items():
                value = value.strip()
                if key in ("sku", "store"):
                    row[key] = value
                elif value.isascii() and value.isdecimal():
                    row[key] = int(value)
                else:
                    raise ValueError(f"{where} needs a non-negative integer for {key}")
            yield row


def allocate(needs: Mapping[str, int], capacity: int) -> dict[str, int]:
    """Split units proportionally using exact remainders, then store ID for ties."""
    if type(capacity) is not int or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    for store, units in needs.items():
        if not isinstance(store, str) or not store.strip():
            raise ValueError("each store needs a non-empty string ID")
        if type(units) is not int or units < 0:
            raise ValueError(f"invalid request for {store}: expected non-negative whole units")
    total = sum(needs.values())
    if total <= capacity:
        return dict(needs)
    shares, remainders = {}, {}
    for store, units in needs.items():
        shares[store], remainders[store] = divmod(units * capacity, total)
    extra = capacity - sum(shares.values())
    order = sorted(needs, key=lambda store: (-remainders[store], store))
    for store in order[:extra]:
        shares[store] += 1
    return shares


def plan(supply_path, stores_path):
    """Return store shipment proposals and a supply balance for each SKU."""
    supply_path, stores_path = Path(supply_path), Path(stores_path)
    stock = {}
    for row in read_rows(supply_path, SUPPLY):
        sku = row["sku"]
        if sku in stock or row["reserve"] > row["available"]:
            raise ValueError(f"duplicate supply or reserve exceeds available for {sku}")
        stock[sku] = row
    requests = defaultdict(dict)
    for row in read_rows(stores_path, STORES):
        sku, store = row["sku"], row["store"]
        if sku not in stock:
            raise ValueError(f"missing supply row for {sku}")
        if store in requests[sku]:
            raise ValueError(f"duplicate store record for {sku} at {store}")
        horizon = row["lead_days"] + row["review_days"]
        target = row["daily_demand"] * horizon + row["safety_stock"]
        position = row["on_hand"] + row["inbound"] - row["backorders"]
        requests[sku][store] = (target, position, max(0, target - position))

    lines, totals = [], []
    for sku, row in sorted(stock.items()):
        available, reserve = row["available"], row["reserve"]
        needs = {k: v[2] for k, v in requests[sku].items()}
        shares = allocate(needs, available - reserve)
        for store, (target, position, need) in sorted(requests[sku].items()):
            qty = shares[store]
            lines.append((sku, store, target, position, need, qty, need - qty))
        asked, sent = sum(needs.values()), sum(shares.values())
        totals.append((sku, available, reserve, asked, sent, available - sent, asked - sent))
    return lines, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("supply", type=Path)
    parser.add_argument("stores", type=Path)
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    try:
        lines, totals = plan(args.supply, args.stores)
        args.out.mkdir(parents=True, exist_ok=True)
        outputs = [(args.out / "shipments.csv", LINES, lines),
                   (args.out / "balance.csv", TOTALS, totals)]
        if any(path.resolve() in (args.supply.resolve(), args.stores.resolve())
               for path, _, _ in outputs):
            raise ValueError("an output would overwrite an input file")
        for path, fields, data in outputs:
            with path.open("w", encoding="utf-8", newline="") as dest:
                writer = csv.writer(dest, lineterminator="\n")
                writer.writerow(fields)
                writer.writerows(data)
            print(f"{path} ({len(data)} rows)")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
