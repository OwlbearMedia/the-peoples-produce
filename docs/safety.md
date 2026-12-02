# Safety

Water, electricity and acid in one place. These rules aren't optional.

## Electrical

- **The node switches only 12 V DC.** Mains loads (air pumps, chillers, heaters,
  lights) go on off-the-shelf smart plugs, never through relays in the node enclosure.
- **GFCI:** everything near the reservoirs plugs into a GFCI-protected outlet or a GFCI
  adapter, including the 12 V supply.
- **Enclosure:** mount it above the highest water level, keep it closed, bring cables
  in through glands from below, and give every cable a drip loop.
- **Fusing:** put an inline fuse on the 12 V supply's output, rated at or just below
  the supply's current (5 A for the RDWC node).

## Water

- **Overflow from top-off:** top-off has a max fill time, a daily fill limit, a latched
  fault and a leak interlock ([control-logic.md](control-logic.md)).
- **Overflow from circulation (RDWC):** a blocked return line lets the pump fill the
  sites until they overflow. The site overflow switch and the flow check stop the pump.
  Leave headroom in the control bucket: when the pump stops, the sites drain back
  into it.
- **Leak probe:** at the lowest point under the pump, bulkheads and buckets.
  Bulkheads and pump fittings are the likeliest leaks in a recirculating system.
- **Siphoning:** keep the top-off tank lower than the fill line's outlet, and end the
  line above the water surface (an air gap).
- **Tubing:** use clips on barbed fittings. A popped line drains a tank onto the floor.
  In RDWC an outside pump sits below the water line, so a failed fitting there drains
  the whole loop: check it after every disturbance.

## Chemicals

- pH-down is usually phosphoric or nitric acid. Wear gloves and eye protection when
  mixing it.
- Dilute it (about 1:10) in a labeled bottle. Diluting gives finer dosing and makes a
  pump failure less dangerous.
- When diluting, always add acid to water, never water to acid.
- Keep the dosing bottle in a tray that can hold a spill.

## Firmware

Rules for anyone changing the firmware, human or AI:

- Never change a pump's `restore_mode` from `ALWAYS_OFF`.
- Never remove or lengthen a pump watchdog without a written reason in the commit.
- Never weaken a continuous pump's interlocks or flow check; they replace the
  watchdog for pumps meant to run all the time.
- Never re-enable automatic reboots (`reboot_timeout`) on the API or Wi-Fi.
- New automatic actions default off and come with rate limits.
- Bench-test with the pump outlets in a cup before letting new logic touch a reservoir.
