import csv
import random
from pathlib import Path


def main():
    random.seed(42)
    out = Path("sample_data")
    out.mkdir(exist_ok=True)

    orders = []
    for i in range(1, 1251):
        orders.append((f"ORD-{i:05d}", round(random.uniform(12, 240), 2)))

    missing = set(random.sample(range(1250), 12))
    candidates = [i for i in range(1250) if i not in missing]
    mismatch = set(random.sample(candidates, 3))

    with open(out / "store_orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "order_total"])
        w.writerows(orders)

    with open(out / "fulfillment.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "order_total"])
        for idx, (order_id, total) in enumerate(orders):
            if idx in missing:
                continue
            if idx in mismatch:
                total = round(total - 5.00, 2)
            w.writerow([order_id, total])

    print("Created sample_data/store_orders.csv (1250 orders)")
    print("Created sample_data/fulfillment.csv (1238 orders)")
    print()
    print("ANSWER KEY (the engine must find exactly this):")
    print("Missing from fulfillment:", len(missing))
    print("Value of missing orders: $", round(sum(orders[i][1] for i in missing), 2))
    print("Orders with wrong amount:", len(mismatch))
    print("Missing IDs:", sorted(orders[i][0] for i in missing))
    print("Mismatch IDs:", sorted(orders[i][0] for i in mismatch))


if __name__ == "__main__":
    main()
