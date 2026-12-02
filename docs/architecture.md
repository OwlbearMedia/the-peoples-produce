# Architecture

## Overview

```
 [Grow area 1]                              [Other room, planned]
 ESP32 node "rdwc-1"                         ESP32 node "nft-1"
  └─ RDWC loop (control bucket)               └─ NFT reservoir
       ├─ Site 1 (tomato)
       └─ Site 2 (flex, phase 2)
          │  Wi-Fi (ESPHome native API)                │
          └──────────────────┬─────────────────────────┘
                    Hub: Home Assistant
          one dashboard, history, alerts, setpoints
```

- **Node:** one ESP32 per physical location, running ESPHome. A node serves one or
  more reservoirs that sit next to each other. It reads the sensors and runs every
  control loop (pH dosing, top-off, circulation, safety limits) itself.
- **Reservoir:** one body of nutrient solution, with one set of probes and pumps. A
  DWC bucket is a reservoir. So is a whole RDWC loop: its control bucket holds the
  probes and pumps, and its sites share the same water.
- **Site:** a plant position on a reservoir, with its own crop select. A DWC bucket
  is its own single site; an RDWC loop has several. The reservoir's setpoints come
  from where its sites' crops overlap.
- **Hub:** Home Assistant. It shows every node in one UI, keeps history, sends phone
  alerts and is where setpoints and crop profiles are changed. It controls nothing
  directly.

## Design rules

1. **Control runs on the node, not the hub.** Dosing, top-off and every safety limit
   must keep working when Wi-Fi or Home Assistant is down. The hub only changes
   setpoints and displays data. Nodes never reboot because they lost the hub
   (`reboot_timeout: 0s`).
2. **Setpoints are per-reservoir and come from crop profiles.** Switching a site from
   tomatoes to broccoli means choosing a crop, not editing firmware. Sites sharing
   one reservoir run on the overlap of their crops' targets, with a warning when there
   isn't one. See [crop-profiles.md](crop-profiles.md).
3. **At most one non-isolated probe per body of water.** Every other probe in the
   same water is galvanically isolated. See [sensors-and-isolation.md](sensors-and-isolation.md).
4. **Every actuator fails safe.** Outputs boot off and automatic actions have rate
   limits. Pumps that run briefly (dosing, top-off) have a watchdog that stops them
   regardless of the control logic. Pumps that run continuously (circulation) are
   stopped by interlocks and a flow check instead. See [control-logic.md](control-logic.md).
5. **Nodes switch only 12 V DC.** Mains loads (air pumps, chillers, lights) go on
   smart plugs. See [safety.md](safety.md).
6. **Systems are composed from small packages.** A new reservoir, system type or
   sensor is a new package, not a fork. See [esphome.md](esphome.md) and
   [extending.md](extending.md).

## Firmware layers

The ESPHome configuration is built in four layers, from most general to most specific:

| Layer | Path | Example | Contains |
|---|---|---|---|
| Node packages | `esphome/packages/node/` | `rs485.yaml` | Things a node has once: Wi-Fi, buses, the shared top-off tank, the leak probe |
| Reservoir modules | `esphome/packages/reservoir/` | `ph_ezo.yaml` | One sensor or actuator for one reservoir, keyed by `${res}` |
| System bundles | `esphome/packages/systems/` | `rdwc_loop.yaml` | The set of modules that makes up one reservoir of a given system type |
| Node configs | `esphome/*.yaml` | `rdwc-1.yaml` | One physical controller: board, pins, which bundles it runs and its sites |

`esphome/examples/` holds configs for system types nobody in this project has built
(currently a single-bucket DWC). They're validated like real nodes, so the bundles
they use keep working.

## Entities and naming

- Node names are `<system>-<n>`: `rdwc-1`, `nft-1`.
- A node with one reservoir uses the ID prefix `res` and display name "Reservoir". A
  node with several uses `res_<letter>` and "Reservoir A", "Reservoir B".
- Sites use `site_<n>` and "Site 1", "Site 2".
- In Home Assistant, entity IDs come from the node's friendly name and the entity
  name, for example `sensor.rdwc_1_reservoir_ph`.
- Each reservoir publishes a summary: `<res_name> status` (text, "OK" or a list of
  problems) and `<res_name> needs attention` (binary). Alerts can watch just those.

## Units

All firmware values are metric: EC in mS/cm, temperature in °C. Home Assistant can
display temperatures in °F.
