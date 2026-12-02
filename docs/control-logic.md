# Control logic

Everything here runs on the node and keeps working without Home Assistant or Wi-Fi.
A reservoir here means one body of solution: a DWC bucket, or a whole RDWC loop acting
through its control bucket ([architecture.md](architecture.md#overview)).

## Circulation (RDWC)

Source: [`circulation_pump.yaml`](../esphome/packages/reservoir/circulation_pump.yaml)

The circulation pump should run all the time. Every 2 s the node checks it:

- **With auto circulation on**, it is kept running, starting 15 s after boot.
- **With auto circulation off**, it can be switched by hand, for priming, testing and
  flow calibration. The stops and the flow check below still apply.
- **It stops**, and stays off, while the floor is wet, the site overflow switch is wet
  or a circulation fault is latched. A site overflow usually means the return line is
  blocked, and stopping the pump lets the sites drain back to an even level.
- **Flow check:** after a 30 s start-up grace, if flow stays below the **minimum flow**
  for 30 s, the node restarts the pump once (off 5 s, then on). If flow is still low,
  it stops the pump and **latches a fault** until someone presses "reset circulation
  fault". This protects a dry-running pump and stops it pushing into a blockage. Ten
  minutes of healthy flow earns back the one automatic restart.

While the pump is stopped, the air stones in each site keep the roots supplied with
oxygen. Stagnant water warms and drifts, though, so a circulation problem alert
deserves attention within hours, not days.

**Circulating** turns on after 2 minutes of steady flow. Top-off and pH dosing wait for
it: without circulation, doses don't reach the sites, and the control bucket's level
doesn't reflect the loop (when the pump stops, water drains back from the sites and the
control bucket rises). A DWC bucket counts as always circulating, thanks to its air
stone.

## Auto top-off

Source: [`topoff_pump.yaml`](../esphome/packages/reservoir/topoff_pump.yaml)

Every 30 s the node starts a fill if **all** of these are true:

- auto top-off is on
- the water is below the low switch (held for 30 s, so a choppy surface doesn't
  trigger it)
- the level switches agree with each other (no level fault)
- the top-off tank is not low
- the floor leak probe is dry
- the solution is circulating (always true for DWC)
- no top-off fault is latched
- the daily fill limit hasn't been reached

A fill runs the pump until the high switch sees water, the tank runs low or a leak
appears, or the **max fill time** passes. Ending on the time limit means the pump, the
line or a switch has failed, so it **latches a fault**: auto top-off stays off,
across reboots, until someone presses "reset top-off fault".

## pH-down dosing

Source: [`ph_down_dosing.yaml`](../esphome/packages/reservoir/ph_down_dosing.yaml)

Every 60 s the node doses once if **all** of these are true:

- auto pH dosing is on
- the pH reading is valid (no pH sensor fault)
- pH > target + deadband
- the mix time has passed since the last dose **and** since the last top-off
- the top-off pump is off and the floor is dry
- the solution is circulating (always true for DWC)
- the hourly and daily dose limits haven't been reached

A dose runs the peristaltic pump for the configured dose time. After that the
mix time must pass before the next dose, so pH creeps toward target in small steps.

There is no pH-up pump. Overshooting below target just stops dosing, and the pH-out-of-
range alarm fires if it goes too far.

## Crop targets

Source: [`crop_sites.yaml`](../esphome/packages/reservoir/crop_sites.yaml)

Each site has a crop select. When one changes, the reservoir's pH target, pH alarm
band and EC limits are recomputed from where every site's crop overlaps. If the
overlap is too narrow (under 0.3 pH or 0.2 mS/cm), the setpoints are left as they were
and **crop conflict** is raised. Details and the table of crops that can share a
solution: [crop-profiles.md](crop-profiles.md).

## Safety layers

| Layer | Where | What it does |
|---|---|---|
| Boot state | every pump switch | `restore_mode: ALWAYS_OFF`. Pumps are off after any reset. The circulation pump is then restarted by its control loop, 15 s after boot, only if allowed. |
| Pump watchdog | dosing and top-off pumps | A script stops the pump after a fixed maximum on-time, whatever started it. pH-down: 15 s. Top-off: max fill time + 10 s. |
| Flow check | circulation pump | Low flow: one restart, then stop and latch a fault |
| Mix lockout | dosing | No dose until one mix time after boot, after the last dose and after the last top-off |
| Rate limits | dosing, top-off | Per-hour and per-day counters |
| Latched faults | top-off, circulation | A timed-out fill or a failed flow check stays latched until a person resets it. Stored in flash. |
| Interlocks | dosing, top-off, circulation | Leak probe, top-off tank level, level-switch agreement, site overflow, circulating |
| No self-reboot | node base | `reboot_timeout: 0s` for API and Wi-Fi, because a reboot clears the rate-limit counters |

## What survives a reboot

| Survives (flash) | Resets (RAM) |
|---|---|
| Each site's crop and all setpoints | Hourly and daily dose counts |
| Auto top-off, auto dosing and auto circulation on/off | Daily fill count |
| Top-off and circulation fault latches | Mix-time timers (restart from boot, which delays dosing) |
| EC offset, minimum flow | The circulation pump's one automatic restart |

## Alarms

Each reservoir has these problem sensors, rolled up into `<res_name> status` and
`<res_name> needs attention`:

| Alarm | Trips when | Delay |
|---|---|---|
| site overflow | Water at a site's overflow switch (RDWC) | 2 s |
| circulation problem | Flow below the minimum while running, or the circulation fault latched (RDWC) | none |
| pH sensor fault | No valid pH reading for 5 min | none |
| pH out of range | pH more than the alarm band from target | 10 min |
| pH dosing limit reached | Daily dose limit hit. Usually means the pH-down bottle is empty or the probe is failing. | none |
| EC sensor fault | No valid EC reading for 5 min | none |
| EC out of range | EC outside the low/high limits | 10 min |
| water too warm | Water above the temperature limit (default 24 °C / 75 °F) | 10 min |
| level sensor fault | High switch wet while low switch dry | 1 min |
| water low | Below the low switch for 30 min (top-off isn't keeping up) | 30 min |
| top-off problem | Fault latched, or daily fill limit reached | none |
| crop conflict | The sites' crops don't share enough pH or EC range (RDWC) | none |

Node-level: `Top-off tank low`, `Floor leak`, and `Status` (online/offline, seen by
Home Assistant).

## Commissioning

Turn the automation on one piece at a time:

1. **RDWC: circulation first.** Fill the loop with plain water and turn on **auto
   circulation**. Balance the feed valves, calibrate the flow sensor
   ([calibration.md](calibration.md#flow-sensor)), then set **minimum flow** to about
   half the normal reading. Test that water at the site overflow switch stops the pump.
2. Calibrate pH and check EC against a handheld meter ([calibration.md](calibration.md)).
   Choose each site's crop; until then the select shows "Not set" and the reservoir
   uses first-boot defaults.
3. Measure the pH-down pump's flow and pick a dose time that adds about 1 ml of diluted
   pH-down.
4. Turn on **auto top-off**. Watch a few fills, then compare how long each one takes
   with the max fill time. The max should be about twice a normal fill.
5. Turn on **auto pH dosing** with the defaults (1 s dose, 10 min mix, 2 per hour,
   12 per day). Watch the logs for a day and adjust the dose time so each dose moves
   pH by about 0.05-0.1. An RDWC loop holds roughly three times a single bucket's
   volume, so expect a longer dose time.
