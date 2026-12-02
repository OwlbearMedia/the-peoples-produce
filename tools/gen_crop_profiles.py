# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Generate the firmware's per-site crop select and the docs tables from crops/crops.yaml.

    uv run tools/gen_crop_profiles.py          write the generated files
    uv run tools/gen_crop_profiles.py --check  exit 1 if they are out of date

Outputs:
    esphome/packages/reservoir/site_crop.yaml
    the tables between the GENERATED markers in docs/crop-profiles.md
"""

from __future__ import annotations

import argparse
import itertools
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CROPS = ROOT / "crops" / "crops.yaml"
PACKAGE = ROOT / "esphome" / "packages" / "reservoir" / "site_crop.yaml"
DOC = ROOT / "docs" / "crop-profiles.md"
DOC_BEGIN = "<!-- BEGIN GENERATED: crop table -->"
DOC_END = "<!-- END GENERATED: crop table -->"

STATUSES = {"active", "conflicting", "draft"}
CONFIDENCES = {"high", "medium", "low"}
SOURCE_TYPES = {"peer-reviewed", "extension", "trade-press", "grower-guide"}
NOT_SET = "Not set"
# Must match the number entity limits in esphome/packages/reservoir/core.yaml.
PH_LIMITS = (5.0, 7.5)
EC_LIMITS = (0.0, 6.0)
# Must match MIN_PH_OVERLAP and MIN_EC_OVERLAP in esphome/packages/reservoir/crop_sites.yaml.
# Every crop's own range must be at least this wide, or it would conflict with itself.
MIN_PH_OVERLAP = 0.3
MIN_EC_OVERLAP = 0.2
MIN_PH_BAND = 0.1
# The applied profile's name is stored in a fixed-size buffer in flash.
MAX_LABEL = 47


@dataclass
class Profile:
    label: str
    crop: dict
    ph_min: float
    ph_max: float
    ec_min: float
    ec_max: float

    @property
    def ph_target(self) -> float:
        return snap((self.ph_min + self.ph_max) / 2)


class DataError(Exception):
    pass


def snap(value: float, step: float = 0.05) -> float:
    return round(round(value / step) * step, 2)


def check_range(where: str, rng: object, limits: tuple[float, float], min_width: float) -> tuple[float, float]:
    if not isinstance(rng, dict) or set(rng) != {"min", "max"}:
        raise DataError(f"{where}: expected {{min, max}}, got {rng!r}")
    lo, hi = float(rng["min"]), float(rng["max"])
    if not limits[0] <= lo < hi <= limits[1]:
        raise DataError(f"{where}: {lo}-{hi} must satisfy {limits[0]} <= min < max <= {limits[1]}")
    if hi - lo < min_width - 1e-9:
        raise DataError(f"{where}: {lo}-{hi} is narrower than the {min_width} minimum")
    return lo, hi


def load_profiles(data: dict) -> list[Profile]:
    if data.get("schema_version") != 1:
        raise DataError("schema_version must be 1")
    sources = data.get("sources") or {}
    for key, src in sources.items():
        for field in ("title", "type", "url"):
            if not src.get(field):
                raise DataError(f"source {key}: missing {field}")
        if src["type"] not in SOURCE_TYPES:
            raise DataError(f"source {key}: type must be one of {sorted(SOURCE_TYPES)}")

    profiles: list[Profile] = []
    seen_ids: set[str] = set()
    for crop in data.get("crops") or []:
        cid = crop.get("id")
        where = f"crop {cid}"
        if not cid or cid in seen_ids:
            raise DataError(f"{where}: missing or duplicate id")
        seen_ids.add(cid)
        if crop.get("status") not in STATUSES:
            raise DataError(f"{where}: status must be one of {sorted(STATUSES)}")
        if crop.get("confidence") not in CONFIDENCES:
            raise DataError(f"{where}: confidence must be one of {sorted(CONFIDENCES)}")
        if not crop.get("evidence") or not crop.get("rationale"):
            raise DataError(f"{where}: needs evidence and a rationale")
        for item in crop["evidence"]:
            if item.get("source") not in sources:
                raise DataError(f"{where}: unknown source {item.get('source')!r}")
            if not item.get("says"):
                raise DataError(f"{where}: evidence from {item['source']} needs 'says'")
        if crop["status"] != "active":
            continue

        if ("ec" in crop) == ("stages" in crop):
            raise DataError(f"{where}: give either one 'ec' range or 'stages', not both")
        for stage in crop.get("stages") or [None]:
            swhere = f"{where} stage {stage['id']}" if stage else where
            ph = (stage or {}).get("ph", crop.get("ph"))
            ph_lo, ph_hi = check_range(f"{swhere} ph", ph, PH_LIMITS, MIN_PH_OVERLAP)
            ec_lo, ec_hi = check_range(f"{swhere} ec", (stage or crop).get("ec"), EC_LIMITS, MIN_EC_OVERLAP)
            label = f"{crop['name']} - {stage['name']}" if stage else crop["name"]
            if len(label) > MAX_LABEL:
                raise DataError(f"{swhere}: label {label!r} longer than {MAX_LABEL} characters")
            if label == NOT_SET or any(p.label == label for p in profiles):
                raise DataError(f"{swhere}: duplicate label {label!r}")
            profiles.append(Profile(label, crop, ph_lo, ph_hi, ec_lo, ec_hi))
    if not profiles:
        raise DataError("no active crops")
    return profiles


def render_package(profiles: list[Profile]) -> str:
    options = "\n".join(f'      - "{label}"' for label in [NOT_SET] + [p.label for p in profiles])

    def table(indent: str) -> str:
        rows = "\n".join(
            f'{indent}  {{"{p.label}", {p.ph_min:.2f}f, {p.ph_max:.2f}f, {p.ec_min:.2f}f, {p.ec_max:.2f}f}},'
            for p in profiles
        )
        return (f"{indent}struct Profile {{ const char *name; float ph_min, ph_max, ec_min, ec_max; }};\n"
                f"{indent}static const Profile PROFILES[] = {{\n{rows}\n{indent}}};")

    return f"""\
# GENERATED by tools/gen_crop_profiles.py from crops/crops.yaml. Do not edit by hand.
#
# Crop select for one site (a plant position sharing the reservoir's water). Choosing
# a crop records its pH and EC ranges in the reservoir's crop slots, and the
# reservoir's setpoints are recomputed from every site's crop
# (reservoir/crop_sites.yaml). The chosen crop is restored by name at boot, so adding
# or reordering crops never relabels a site; restoring never changes setpoints.
#
# Vars: res, site (id part, e.g. site_1), site_name, site_index (0-5, unique within
#       the reservoir)
# Requires: ${{res}}_crop_slots, ${{res}}_apply_crops (reservoir/crop_sites.yaml)
# Provides: ${{res}}_${{site}}_profile

globals:
  - id: ${{res}}_${{site}}_profile_applied
    type: std::array<char, {MAX_LABEL + 1}>
    restore_value: true

select:
  - platform: template
    id: ${{res}}_${{site}}_profile
    name: "${{site_name}} crop profile"
    entity_category: config
    optimistic: true
    options:
{options}
    initial_option: "{NOT_SET}"
    set_action:
      - lambda: |-
          static_assert(${{site_index}} >= 0 && ${{site_index}} < 6, "site_index must be 0-5");
{table("          ")}
          auto &slot = id(${{res}}_crop_slots)[${{site_index}}];
          auto &applied = id(${{res}}_${{site}}_profile_applied);
          slot = {{}};
          applied.fill(0);
          for (const auto &p : PROFILES) {{
            if (x != p.name) continue;
            slot = {{1.0f, p.ph_min, p.ph_max, p.ec_min, p.ec_max}};
            memcpy(applied.data(), p.name, std::min(strlen(p.name), applied.size() - 1));
            ESP_LOGI("crops", "${{site_name}}: crop '%s'", p.name);
            break;
          }}
      - script.execute:
          id: ${{res}}_apply_crops
          apply: true

esphome:
  on_boot:
    # After globals are restored: show the site's crop and fill its slot, if the crop
    # still exists. Setpoints are not touched, only the conflict check is redone.
    - priority: -100
      then:
        - lambda: |-
{table("            ")}
            std::string applied(id(${{res}}_${{site}}_profile_applied).data());
            for (const auto &p : PROFILES) {{
              if (applied != p.name) continue;
              id(${{res}}_crop_slots)[${{site_index}}] = {{1.0f, p.ph_min, p.ph_max, p.ec_min, p.ec_max}};
              id(${{res}}_${{site}}_profile).publish_state(applied);
              break;
            }}
        - script.execute:
            id: ${{res}}_apply_crops
            apply: false
"""


def overlap(a: Profile, b: Profile) -> str:
    ph_lo, ph_hi = max(a.ph_min, b.ph_min), min(a.ph_max, b.ph_max)
    ec_lo, ec_hi = max(a.ec_min, b.ec_min), min(a.ec_max, b.ec_max)
    if ph_hi - ph_lo >= MIN_PH_OVERLAP - 1e-9 and ec_hi - ec_lo >= MIN_EC_OVERLAP - 1e-9:
        return f"✅ pH {ph_lo:.2f}-{ph_hi:.2f}, EC {ec_lo:.1f}-{ec_hi:.1f}"
    reasons = []
    if ph_hi - ph_lo < MIN_PH_OVERLAP - 1e-9:
        reasons.append("pH")
    if ec_hi - ec_lo < MIN_EC_OVERLAP - 1e-9:
        reasons.append("EC")
    verb = "don't" if len(reasons) > 1 else "doesn't"
    return f"❌ {' and '.join(reasons)} {verb} overlap enough"


def render_doc_tables(profiles: list[Profile], data: dict) -> str:
    lines = [
        "| Profile | pH target | pH range | EC range (mS/cm) | Confidence |",
        "|---|---|---|---|---|",
    ]
    for p in profiles:
        lines.append(f"| {p.label} | {p.ph_target:.2f} | {p.ph_min:.2f}-{p.ph_max:.2f} "
                     f"| {p.ec_min:.1f}-{p.ec_max:.1f} | {p.crop['confidence']} |")
    inactive = [c for c in data["crops"] if c["status"] != "active"]
    if inactive:
        lines += ["", "Recorded but not in the firmware:", ""]
        lines += [f"- **{c['name']}** ({c['status']}): {' '.join(c['rationale'].split())}" for c in inactive]
    lines += [
        "",
        "### Which crops can share one solution",
        "",
        f"Pairs of different crops on one reservoir or RDWC loop, using the overlap rule "
        f"above (at least {MIN_PH_OVERLAP} pH and {MIN_EC_OVERLAP} mS/cm shared). Stages of "
        f"the same crop are left out.",
        "",
        "| Crop | Crop | Shared range |",
        "|---|---|---|",
    ]
    for a, b in itertools.combinations(profiles, 2):
        if a.crop["id"] != b.crop["id"]:
            lines.append(f"| {a.label} | {b.label} | {overlap(a, b)} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if generated files are out of date")
    args = parser.parse_args()

    data = yaml.safe_load(CROPS.read_text())
    try:
        profiles = load_profiles(data)
    except DataError as err:
        sys.exit(f"{CROPS.relative_to(ROOT)}: {err}")

    package = render_package(profiles)
    doc = DOC.read_text()
    begin, end = doc.index(DOC_BEGIN) + len(DOC_BEGIN), doc.index(DOC_END)
    doc = f"{doc[:begin]}\n{render_doc_tables(profiles, data)}\n{doc[end:]}"

    stale = [path for path, text in ((PACKAGE, package), (DOC, doc))
             if not path.exists() or path.read_text() != text]
    if args.check:
        if stale:
            sys.exit("Out of date, run: uv run tools/gen_crop_profiles.py\n  "
                     + "\n  ".join(str(p.relative_to(ROOT)) for p in stale))
        return
    PACKAGE.write_text(package)
    DOC.write_text(doc)
    for path in stale:
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
