#!/usr/bin/env python3
"""Quote builder that protects a target margin.

Takes supplier cost, freight, duty and handling, builds a landed cost per unit,
sets a list price that holds the target margin, then checks what a discount does
to that margin before the quote goes out.

Usage:
    python3 quote_calculator.py
    python3 quote_calculator.py --margin 0.30 --floor 0.20
"""
from __future__ import annotations

import argparse
import csv

# Quantity breaks: bigger orders spread freight, so the freight per unit drops.
VOLUME_BREAKS = [(1, 0.00), (100, 0.02), (500, 0.04), (1000, 0.06)]
DISCOUNT_LADDER = [0.00, 0.05, 0.10, 0.15]


def load_costs(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append(
                {
                    "sku": row["sku"],
                    "description": row["description"],
                    "supplier_cost": float(row["supplier_cost"]),
                    "freight_per_unit": float(row["freight_per_unit"]),
                    "duty_pct": float(row["duty_pct"]),
                    "handling_pct": float(row["handling_pct"]),
                    "competitor_price": float(row["competitor_price"]),
                    "target_margin": float(row.get("target_margin_pct") or 0.25),
                }
            )
    return rows


def freight_factor(qty):
    factor = 0.0
    for threshold, discount in VOLUME_BREAKS:
        if qty >= threshold:
            factor = discount
    return factor


def landed_cost(row, qty):
    """Supplier cost plus freight, duty and handling, per unit."""
    freight = row["freight_per_unit"] * (1 - freight_factor(qty))
    subtotal = row["supplier_cost"] + freight
    return subtotal * (1 + row["duty_pct"]) * (1 + row["handling_pct"])


def price_for_margin(cost, margin):
    """Price that leaves `margin` of the selling price after cost."""
    return cost / (1 - margin)


def margin_at(cost, price):
    return 1 - cost / price if price else 0.0


def max_discount(cost, list_price, floor):
    """Largest discount that still keeps the floor margin."""
    if list_price <= 0:
        return 0.0
    return max(0.0, 1 - cost / ((1 - floor) * list_price))


def build_quote(rows, margin, floor, qty):
    """`margin` overrides every line when given, otherwise each line uses its own target."""
    lines = []
    for row in rows:
        target = margin if margin is not None else row["target_margin"]
        cost = landed_cost(row, qty)
        price = price_for_margin(cost, target)
        room = max_discount(cost, price, floor)
        line = {
            "sku": row["sku"],
            "description": row["description"],
            "qty": qty,
            "landed_cost": cost,
            "list_price": price,
            "target_margin": target,
            "margin_at_list": margin_at(cost, price),
            "max_discount": room,
            "competitor_price": row["competitor_price"],
            "competitive_gap_pct": (price - row["competitor_price"]) / row["competitor_price"],
        }
        for d in DISCOUNT_LADDER:
            line[f"margin_at_{int(d * 100)}pct_off"] = margin_at(cost, price * (1 - d))
        lines.append(line)
    return lines


def report(lines, margin, floor):
    header = (
        f"{'SKU':<10}{'Item':<30}{'Landed':>8}{'Target':>8}{'List':>8}{'Margin':>8}"
        f"{'Max disc':>10}{'vs comp.':>10}  Flags"
    )
    target_note = f"{margin:.0%} on every line" if margin is not None else "per line"
    print(f"Target margin {target_note}, margin floor {floor:.0%}, quantity {lines[0]['qty']}\n")
    print(header)
    print("-" * len(header))
    for line in lines:
        flags = []
        if line["margin_at_list"] < floor:
            flags.append("below floor")
        if line["competitive_gap_pct"] > 0.10:
            flags.append("above market")
        if line["competitive_gap_pct"] < -0.15:
            flags.append("leaves money on table")
        print(
            f"{line['sku']:<10}{line['description'][:29]:<30}{line['landed_cost']:>8.2f}"
            f"{line['target_margin']:>8.0%}{line['list_price']:>8.2f}{line['margin_at_list']:>8.0%}"
            f"{line['max_discount']:>10.0%}"
            f"{line['competitive_gap_pct']:>+10.0%}  {', '.join(flags) or 'ok'}"
        )

    print("\nMargin after discount:")
    print(f"{'SKU':<10}" + "".join(f"{int(d * 100):>7}% off" for d in DISCOUNT_LADDER))
    for line in lines:
        cells = "".join(f"{line[f'margin_at_{int(d * 100)}pct_off']:>10.0%}" for d in DISCOUNT_LADDER)
        print(f"{line['sku']:<10}{cells}")

    print("\nQuote total at list: "
          f"{sum(l['list_price'] * l['qty'] for l in lines):,.2f} for "
          f"{sum(l['qty'] for l in lines):,} units")


def write_csv(lines, path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(lines[0].keys()))
        writer.writeheader()
        for line in lines:
            writer.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in line.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--costs", default="landed_costs.csv")
    parser.add_argument("--margin", type=float, default=None, help="override the per-line target margin")
    parser.add_argument("--floor", type=float, default=0.18, help="margin below which a quote needs approval")
    parser.add_argument("--qty", type=int, default=100, help="quantity per line for the quote")
    parser.add_argument("--output", default="quote_lines.csv")
    args = parser.parse_args()

    lines = build_quote(load_costs(args.costs), args.margin, args.floor, args.qty)
    report(lines, args.margin, args.floor)
    write_csv(lines, args.output)
    print(f"\nWritten to {args.output}")


if __name__ == "__main__":
    main()
