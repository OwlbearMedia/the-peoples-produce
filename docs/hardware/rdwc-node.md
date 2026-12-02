# RDWC node (`rdwc-1`)

Recirculating deep water culture: a 5 gal **control bucket** between two 5 gal
**site** buckets, all sharing one nutrient solution. One ESP32 runs the loop.

- **Phase 1:** control bucket and site 1.
- **Phase 2:** site 2. It's plumbing plus one crop select in the firmware; no new
  sensors or pumps.

Firmware: [`esphome/rdwc-1.yaml`](../../esphome/rdwc-1.yaml). It's being built out of
sight first; furniture comes once the system is stable.

## How the loop works

```
   Site 1              Control bucket              Site 2 (phase 2)
 ┌────────┐   feed    ┌──────────────┐   feed    ┌────────┐
 │ plants │◄──────────┤ probes, level├──────────►│ plants │
 │  air   │           │ top-off, pH- │           │  air   │
 │overflow│           │ down outlets │           │        │
 │ switch │           │              │           │        │
 └───┬────┘           └──────┬───────┘           └───┬────┘
     └──── gravity return ───┴─── gravity return ────┘
                    (bottom manifold)
              pump ◄── bulkhead at bottom of control bucket
                │
                └─► flow sensor ─► tee ─► ball valve per site ─► feeds above
```

- An **inline 12 V DC pump** next to the control bucket draws from a bulkhead near the
  bottom of the control bucket, through the flow sensor, to a tee with a ball valve per
  site. The valves balance the feeds.
- Each site drains back by gravity through a bulkhead near its bottom into the control
  bucket. Use a larger diameter for returns than for feeds (3/4"–1").
- All buckets stand at the same height on a level surface. With the pump off, the
  water levels equalize. With it running, the sites sit slightly higher than the
  control bucket.
- Every site keeps an air stone. One air pump with a manifold feeds them all.

Why a 12 V pump outside the water: [decision 15](../decisions.md#15-12-v-dc-inline-circulation-pump-switched-by-the-node).

## Parts (phase 1)

Prices are approximate (2026). The Atlas and DFRobot prices were checked against the
manufacturers' sites; the rest are typical street prices.

| Qty | Part | Notes | ≈ USD |
|---|---|---|---|
| 1 | ESP32-DevKitC (ESP32-WROOM-32) | Any `esp32dev`-compatible board | 10 |
| 1 | Atlas Scientific pH kit | EZO-pH, lab-grade probe, Electrically Isolated EZO Carrier, calibration solutions | 175 |
| 1 | DFRobot SEN0707 RS485 EC sensor, K=10 | 10-20000 µS/cm, built-in temperature | 159 |
| 1 | 3.3 V RS485 transceiver module, automatic direction | MAX3485/SP3485-based. Avoid 5 V-only MAX485 boards. | 5 |
| 1 | SHT40 or SHT45 breakout (I2C) | Air temperature and humidity | 8 |
| 4 | XKC-Y25-NPN non-contact level switch | 2 on the control bucket, 1 on the top-off tank, 1 as site 1's overflow switch | 33 |
| 1 | 12 V brushless DC inline pump | Food-safe, rated for continuous duty, about 400-800 L/h nominal. Not self-priming is fine: it sits below the water line. | 35 |
| 1 | Hall-effect flow sensor, YF-S201 type (1-30 L/min) | On the feed line after the pump | 8 |
| 2 | Resistors, 10 kΩ and 20 kΩ | Divider for the flow sensor's 5 V output | 1 |
| 1 | 12 V peristaltic dosing pump | pH-down | 15 |
| 1 | 12 V self-priming diaphragm pump, about 1-2 L/min | Top-off | 15 |
| 3 | Logic-level MOSFET switch module, 3.3 V input | AOD4184 or IRLR7843 boards. Avoid IRF520 boards, which don't turn fully on at 3.3 V. | 9 |
| 3 | Flyback diode (1N5819 or 1N4007) | Across each pump, if the MOSFET board lacks one | 1 |
| 1 | 12 V 5 A power supply | Three pumps, EC sensor, level switches | 18 |
| 1 | 12 V → 5 V buck converter | ESP32 and flow sensor | 3 |
| 1 | Floor leak probe | Under the pump and bulkheads, the likeliest leak points | 3 |
| 1 | Air pump with a manifold, air stones | On a power-monitoring smart plug | 20 |
| 1 | Power-monitoring smart plug | Home Assistant alerts if the air pump stops | 20 |
| 2 | Food-grade 5 gal buckets with lids | Control bucket and site 1 (net pot lid) | 20 |
| | Bulkheads or uniseals, tubing, tee, 2 ball valves, hose clamps | | 50 |
| 1 | Top-off tank | Lidded 5 gal bucket or tote | 10 |
| | Enclosure, cable glands, terminal blocks, perfboard | | 30 |
| | pH-down, EC standard solution (1413 µS/cm), handheld pH and EC pens for cross-checks | | 50 |

Phase 1 total: about $700. Site 2 adds about $35 (a bucket, a net pot lid, plumbing).
The earlier two-bucket DWC plan came to about $950 with both buckets, because each
bucket needed its own pH and EC sensors and pumps.

## Pin map

| Function | GPIO | Notes |
|---|---|---|
| I2C SDA | 21 | EZO carrier, SHT4x |
| I2C SCL | 22 | |
| RS485 TX | 17 | To the module's TX/DI input. If no readings, swap TX and RX. |
| RS485 RX | 16 | |
| Top-off tank low switch | 18 | Internal pull-up |
| Floor leak probe | 19 | Internal pull-up, probe shorts to GND |
| Control bucket low level switch | 32 | Internal pull-up |
| Control bucket high level switch | 33 | Internal pull-up |
| Site overflow switch (site 1) | 27 | Internal pull-up |
| Top-off pump | 25 | MOSFET gate |
| pH-down pump | 26 | MOSFET gate |
| Circulation pump | 13 | MOSFET gate |
| Flow sensor | 34 | Input only, no pull-up; through the 10k/20k divider |
| Spare | 4, 23 | Output-capable |
| Spare | 14 | Input; avoid as an output (it pulses at boot) |
| Spare inputs | 35, 36, 39 | Input only, no internal pull-ups |

Avoid the ESP32 strapping pins 0, 2, 5, 12 and 15 for anything that must stay quiet at boot.

## I2C and Modbus addresses

| Device | Bus | Address |
|---|---|---|
| EZO-pH | I2C | 99 (0x63, factory default) |
| SHT4x | I2C | 0x44 |
| EC sensor | RS485 | 1 (factory default) |

One loop has one sensor set, so nothing needs readdressing. How to change addresses
if a node ever gets a second loop: [calibration.md](../calibration.md).

## Wiring

```mermaid
flowchart LR
  PSU[12 V supply] --> BUCK[Buck 12→5 V] --> ESP[ESP32 DevKit]
  ESP -- "3V3, GND, SDA 21, SCL 22" --> CARRIER[Atlas isolated carrier + EZO-pH] --> PH((pH probe))
  ESP -- "I2C" --> SHT[SHT4x]
  ESP -- "TX 17, RX 16, 3V3" --> RS485[RS485 module] -- "A / B" --> EC((SEN0707 EC))
  PSU -- "12 V" --> EC
  PSU -- "12 V" --> LVL[XKC-Y25 switches ×4]
  LVL -- "open collector out" --> ESP
  BUCK -- "5 V" --> FLOW[YF-S201 flow sensor]
  FLOW -- "signal via 10k/20k divider → GPIO 34" --> ESP
  ESP -- "GPIO 25 / 26 / 13" --> FET[MOSFET modules ×3]
  PSU -- "12 V" --> PUMPS[Top-off, pH-down, circulation pumps]
  FET -- "low side" --> PUMPS
```

- **Ground:** the 12 V supply, buck converter, ESP32, RS485 module, EC sensor, level
  switches, flow sensor and MOSFET modules share one ground. The pH probe stays
  isolated behind its carrier board.
- **EZO carrier:** powered at 3.3 V from the ESP32 so its I2C lines match the ESP32's
  logic level.
- **Level switches:** typical XKC-Y25-NPN wiring is brown +12 V, blue GND, yellow
  output, and on some versions a black mode wire that inverts the output. Check the
  label. The output is open-collector, pulled up by the ESP32 to 3.3 V. **Never add a
  pull-up to 12 V.** The firmware expects the output to go low when water is present;
  confirm on the bench (below).
- **Flow sensor:** red 5 V, black GND, yellow signal. Its output idles at the supply
  voltage, so connect it through a divider: signal → 10 kΩ → GPIO 34, and GPIO 34 →
  20 kΩ → GND. That brings 5 V down to 3.3 V. **The ESP32's inputs aren't 5 V
  tolerant.** Mount it with the arrow pointing in the direction of flow.
- **Pumps:** pump + to 12 V, pump − to the MOSFET drain. Put a flyback diode across
  each pump (band toward +12 V) if the module doesn't have one. MOSFET modules
  should have a gate pull-down so pumps stay off while the ESP32 boots.
- **Enclosure:** mount it above the water line and give every cable entering it a
  drip loop. Details in [safety.md](../safety.md).

## Physical layout

- **Control bucket level switches:** the low switch sits where top-off should start
  and must be above the pump intake, so the pump never runs dry. The high switch sits
  where filling should stop. **Leave headroom above it:** when the pump stops, the sites
  drain down to an even level and the control bucket rises. Measure that rise during
  commissioning and keep the high switch at least that far below the rim.
- **Site overflow switch:** on site 1, above its normal running level and below the
  net pot. Water reaching it means the return is blocked or the feed valves are
  unbalanced. The firmware stops the pump.
- **Top-off line:** ends above the control bucket's water surface, never submerged.
  Put the top-off tank lower than the line's outlet so it can't siphon.
- **pH-down line:** ends above the water in the control bucket, near the return
  inflow so it mixes fast. Dilute pH-down about 1:10 with RO or distilled water for
  finer dosing.
- **Probes:** in the control bucket, away from the pump intake and any air stone's
  bubble column. Bubbles on the EC electrodes read low.
- **Leak probe:** at the lowest point under the pump and bulkheads.

## Bench test (before plants)

1. Copy `esphome/secrets.yaml.example` to `esphome/secrets.yaml` and fill it in, then
   flash over USB: `esphome run esphome/rdwc-1.yaml`.
2. In the log, confirm the I2C scan finds 0x63 (EZO-pH) and 0x44 (SHT4x), and that EC
   and water temperature read with the probe in a cup of water.
3. Hold a cup of water against each level switch, including the site overflow switch,
   and confirm the matching entity turns on. If one is backwards, flip that switch's
   mode wire.
4. Press "prime pH-down pump (3 s)" with the outlet in a measuring cup. Write down the
   volume; that's your ml per second (see [calibration.md](../calibration.md)).
5. Switch the top-off pump on and off by hand to confirm it runs.
6. Fill the loop with plain water and check every joint for leaks. Turn on **auto
   circulation**, then check the flow reading, balance the two feed valves, and
   [calibrate the flow sensor](../calibration.md#flow-sensor).
7. With the pump running, hold water against the site overflow switch: the pump must
   stop. Then turn the pump off and measure how far the control bucket's level rises.
8. Leave **auto top-off** and **auto pH dosing** off until [commissioning](../control-logic.md#commissioning).
