# Fixture notes

`parts.json` is hand-made test data for the compatibility checker and optimizer. It is replaced by scraped data in week 5; tests will keep using it.

## Where the values come from

- **Specs:** manufacturers' official numbers (AMD, Intel, NVIDIA and the board, RAM, PSU and SSD makers).
- **Prices:** approximate tenge prices as of December 2026, except the parts copied from a shop page (GTX 1660 Super, RTX 5060 Ti, Ryzen 7 7800X3D, Aerocool VX PLUS 450W). Good enough for testing the optimizer; not for quoting to users.
- **Spot-checked 2026-12-02:** be quiet! 850W connectors (corrected 4 → 2), Cooler Master MWE Gold 750 V2 connectors, Aerocool price, ASRock A520M-HVS max RAM.
- **Still to verify:** PCIe 8-pin connector counts on partner GPUs; M.2 slot count on the ATX GIGABYTE B650 AORUS ELITE AX.
- **Intel TDP:** `tdp_w` is Intel's *base* power. Under load, the i5-14400 can draw 148 W and the i7-14700K 253 W.

## Test situations built in

| Situation | Parts |
|---|---|
| Socket mismatch | Ryzen 5 5600 (AM4) + any B650 board (AM5) |
| Memory type mismatch | Any DDR4 kit + B650 or B760M-A WIFI (DDR5) |
| Same socket, different memory | MSI PRO B760M-A DDR4 vs ASUS PRIME B760M-A WIFI (DDR5) |
| No display without a GPU | i5-12400F and Ryzen 5 5600 have no integrated graphics |
| Office build without a GPU is fine | i5-14400, Ryzen 5 7600, 7800X3D, i7-14700K |
| Too many RAM sticks | 4x8GB kit on ASRock A520M-HVS (2 slots) |
| GPU needs no power cable | RTX 3050 6GB (70 W, 0 connectors) |
| GPU needs 12VHPWR | RTX 5070 Ti: only the 850 W be quiet! has the connector |
| PSU too weak | Aerocool 450 W + RX 7800 XT or RTX 5070 Ti |
| PSU without 80+ rating | Aerocool VX PLUS 450W (`efficiency: null`) |
| SATA SSD in an M.2 slot | WD Blue SA510 M.2 (SATA interface, M.2 form factor) |
| 2.5" SSD needs a SATA port | Samsung 870 EVO |

## Data traps found so far (requirements for the scraper)

- Shops list the **recommended PSU wattage**; the GPU's own board power is often missing.
- **Cores and threads** are both listed and easy to mix up.
- Some names start with the category word ("Видеокарта ..."); strip it.
- One letter changes the product: "B650M AORUS ELITE AX ICE" is a different board from "B650 AORUS ELITE AX" (M = Micro-ATX). Match parts on exact model or part number, never on similar-looking names.
- Shops may split a 6+2 pin PCIe connector into two rows ("6-pin: 2", "2-pin: 2"). That is 2 connectors, not 4.
- Some chips are sold in versions that perform differently under one name: RTX 3050 6GB vs 8GB, RTX 5060 Ti 8GB vs 16GB. The scraper must read the VRAM to pick the right `chip`.

## Design questions (decided 2026-12-05, see docs/decisions.md)

- 12VHPWR GPUs need a PSU with a native 12VHPWR cable; adapters from 8-pin cables don't count.
- The PSU check uses base power plus 30% headroom, and never less than the GPU maker's recommendation.
