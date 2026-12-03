# Quote & Margin Calculator

A pricing tool for quotes: it builds a landed cost per unit from supplier cost,
freight, duty and handling, sets a list price that holds a target margin, and shows
what every discount does to that margin before the quote goes out.

Part of a small set of supply-chain and commercial operations tools. All data here is
synthetic: no company, supplier or customer names and no real figures.

## What it does

- **Landed cost**: `(supplier cost + freight) x (1 + duty) x (1 + handling)`, with freight per unit falling across quantity breaks because bigger orders spread the same shipment.
- **List price** from a margin on the selling price, not a markup on cost: `price = landed / (1 - margin)`, so a 25% target really leaves 25% of the price.
- **Discount guardrail**: the largest discount that still holds the margin floor, so a rep can see the room before offering it.
- **Margin ladder** at 0%, 5%, 10% and 15% off, plus a comparison against a market reference price.

## Run it

```bash
python3 quote_calculator.py
python3 quote_calculator.py --margin 0.30 --floor 0.20 --qty 500
```

Python 3 standard library only.

## Sample output

```
Target margin per line, margin floor 18%, quantity 100

SKU       Item                            Landed  Target    List  Margin  Max disc  vs comp.  Flags
---------------------------------------------------------------------------------------------------
SKU-2001  Nitrile exam gloves box/100       4.46     25%    5.95     25%        9%       -7%  ok
SKU-2002  Sterile gauze pads 4x4 box/50     4.79     25%    6.39     25%        9%       -8%  ok
SKU-2003  Adhesive dressings box/100        3.04     25%    4.05     25%        9%       -6%  ok
```

`quote_lines.csv` carries the full line detail, including every discount step.

## Files

| File | What it is |
| --- | --- |
| `quote_calculator.py` | the calculator |
| `landed_costs.csv` | supplier cost, freight, duty, handling and a market reference price per SKU |
| `quote_lines.csv` | generated quote lines with every discount step (generated) |

## Where it comes from

Built from the quoting work I do in medical supplies distribution: comparing a
supplier's cost against a competitor's shelf price, working out what freight does to
the landed cost, and keeping a 25% target margin intact through discount rounds.
