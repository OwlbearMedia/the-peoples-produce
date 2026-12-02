# Extending the system

## Adding a site to an RDWC loop

Example: site 2 on `rdwc-1`. Sites share the loop's sensors and pumps, so this is
mostly plumbing.

1. Plumb the new site: a feed from the tee with its own ball valve, and a gravity
   return to the control bucket ([hardware/rdwc-node.md](hardware/rdwc-node.md#how-the-loop-works)).
   Check every joint for leaks with plain water and rebalance the feed valves.
2. Uncomment the `site_2` block in `esphome/rdwc-1.yaml` and delete its
   `BEGIN PLANNED`/`END PLANNED` marker lines. Each site needs a unique `site_index`
   (0-5) within its reservoir.
3. Validate and flash, then choose the site's crop. Check the
   [crops that can share a solution](crop-profiles.md#which-crops-can-share-one-solution)
   first; an incompatible pair raises **crop conflict** and leaves the setpoints alone.
4. More water in the loop means each pH-down dose moves pH less. Revisit the dose time
   ([control-logic.md](control-logic.md#commissioning)).

`tools/validate.sh` already checks `rdwc-1` with site 2 enabled, so the config should
validate unchanged once uncommented.

## Adding a reservoir to an existing node

A second, separate body of water on the same node (another DWC bucket or RDWC loop
nearby) needs its own sensor set and pumps.

1. Pick free pins from the node's pin map, and give the reservoir its own ID prefix
   (`res_b`, "Reservoir B"). With several reservoirs on one node, rename the first to
   `res_a` / "Reservoir A" so the names stay clear.
2. Set the new EZO-pH's I2C address and the new EC sensor's Modbus address
   **before** connecting them ([calibration.md](calibration.md)). Every address on a
   bus must be unique.
3. Include the system bundle again with the new vars, plus its sites, and document the
   pins and addresses in the node's hardware doc.
4. Validate, flash, bench test, calibrate, then commission it
   ([control-logic.md](control-logic.md#commissioning)).
5. Add its `needs attention` entity to the Home Assistant alert
   ([home-assistant.md](home-assistant.md)).

## Adding a node

Example: the NFT system in another room.

1. Create `esphome/<system>-<n>.yaml` (for example `nft-1.yaml`), modeled on
   `rdwc-1.yaml` or `examples/dwc-single.yaml`: board, `substitutions` for the name,
   node packages, one bundle per reservoir, and its sites.
2. Document its parts, pin map and addresses in `docs/hardware/<node>.md`, and link
   it from [docs/README.md](README.md).
3. Each node has its own buses, so addresses only need to be unique within one node.

## Adding a system type

A system type is a bundle in `esphome/packages/systems/` that composes reservoir
modules. Start from `common_reservoir.yaml`, reuse modules where they fit and add new
ones where they don't. Every bundle must provide `${res}_mixing_ok` and a status
roll-up ([esphome.md](esphome.md#conventions)). If no build in this project uses the
new type, add a config under `esphome/examples/` so it stays validated.

### Planned: NFT (`nft_reservoir.yaml`)

NFT can reuse most of the RDWC loop: `common_reservoir.yaml`, `circulation_pump.yaml`
and `flow_hall.yaml` already exist. Decide these when building it:

- **What a no-flow fault does.** The circulation pump currently restarts once, then
  stops and latches a fault, which suits RDWC: the sites still have air stones. In NFT,
  roots in the channels can dry out within minutes to hours, so stopping the pump on
  a faulty flow reading may be the worse failure. NFT may need to keep the pump running
  and only alert, unless the reservoir is low (a real dry-run).
- **An overflow equivalent.** `circulation_pump.yaml` requires a `${res}_site_overflow`
  sensor. For NFT that could be a switch at the end of a gutter (water backing up means
  a blocked return) or in the return sump.
- **Optional return check:** a float or capacitive switch in the return gutter. Supply
  flowing but return dry means a clog or a leak. Gravity returns don't flow well
  through Hall sensors, so a switch is easier.
- **No air pump check:** NFT has no air stone.

The air-gap rule for top-off lines applies here too.

## Adding a sensor or actuator module

1. Create `esphome/packages/reservoir/<thing>.yaml` with the header contract
   (Vars / Requires / Provides). See [esphome.md](esphome.md#package-contract).
2. Use `${res}_` IDs and `${res_name}` names.
3. Actuators: `restore_mode: ALWAYS_OFF` and an enable switch that defaults off.
   Pumps that run briefly get a watchdog script and rate limits. Continuous pumps get
   interlocks that stop them and a check that they're doing their job (like the flow
   check). See [control-logic.md](control-logic.md#safety-layers).
4. Problem sensors: `device_class: problem`. Add them to the bundle's status roll-up.
5. Probes that touch water: check the isolation rule
   ([sensors-and-isolation.md](sensors-and-isolation.md)).
6. Include it from the relevant bundle, run `tools/validate.sh --compile`, and update
   the docs.
