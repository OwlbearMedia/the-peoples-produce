# Roadmap

## Phase 1: RDWC control bucket and site 1 (current)

Built out of sight first; furniture comes once it runs reliably.

- [x] Firmware for `rdwc-1`: pH, EC, water temperature, level, auto top-off, pH-down
      dosing, circulation with flow check and site overflow stop, per-site crops,
      alarms
- [x] Firmware compile-tested with site 2 enabled
- [x] Sourced crop database with generated crop profiles
- [ ] Buy the parts ([hardware/rdwc-node.md](hardware/rdwc-node.md#parts-phase-1))
- [ ] Plumb, leak-test with plain water, build and bench test
- [ ] Calibrate and commission ([control-logic.md](control-logic.md#commissioning))
- [ ] Home Assistant dashboard and alerts ([home-assistant.md](home-assistant.md))
- [ ] Run a full tomato cycle and tune the defaults

## Phase 2: RDWC site 2

- [ ] Plumb site 2 and rebalance the feeds ([extending.md](extending.md#adding-a-site-to-an-rdwc-loop))
- [ ] Enable `site_2` in `rdwc-1.yaml` and choose its crop
- [ ] Retune the pH-down dose time for the larger volume

## Furniture

- [ ] Design furniture around the proven loop (outside this repo; see
      [decision 11](decisions.md#11-one-repo-growing-into-general-open-source-firmware))

## Phase 3: NFT node

- [ ] Choose the location and layout
- [ ] `nft_reservoir.yaml` bundle, reusing the circulation and flow modules, with an
      NFT-specific no-flow policy ([extending.md](extending.md#planned-nft-nft_reservoiryaml))
- [ ] `docs/hardware/nft-node.md` and `esphome/nft-1.yaml`

## Later ideas

- Dissolved oxygen sensing, or an inline airline pressure sensor as a cheaper aeration
  check ([research notes](research/dissolved-oxygen.md))
- Research and add more crops to [`crops/crops.yaml`](../crops/crops.yaml), starting
  with resolving the pepper conflict ([crop-profiles.md](crop-profiles.md#research-rules))
- Nutrient A/B dosing driven by EC (two more peristaltic pumps per reservoir)
- Volume tracking: log top-off pump run time to estimate water use per reservoir
- Upgrade EC to Atlas EZO-EC with an isolated carrier if ±0.2 mS/cm proves too coarse
- CI: run `tools/validate.sh` on every push
