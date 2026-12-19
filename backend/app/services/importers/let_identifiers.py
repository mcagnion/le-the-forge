"""Decode LET's typed LZString IDs without guessing catalog matches.

Format reference: https://www.lastepochtools.com/planner/js/planner.js
I: version(1), base type(3), subtype(3), rarity(1), unique ID(2).
A: affix ID (minimum 3 digits). U: subtype(3), unique ID(3).
"""

import re

from lzstring import LZString


def decode_identifier(encoded: str, kind: str, width: int) -> str | None:
    # Bound decompression work; canonical encoding rejects damaged IDs.
    if not isinstance(encoded, str) or not re.fullmatch(kind + r"[A-Za-z0-9+$-]{1,32}", encoded):
        return None
    try:
        decoded = LZString.decompressFromEncodedURIComponent(encoded[1:])
        digits = r"[0-9]{3,}" if kind == "A" else r"[0-9]{" + str(width) + "}"
        if (not decoded or not re.fullmatch(digits, decoded)
                or LZString.compressToEncodedURIComponent(decoded) != encoded[1:]):
            return None
        return decoded
    except (IndexError, KeyError, ValueError, TypeError):
        return None


def parse_encoded_item(raw: dict, slot: str, missing: list[str]) -> dict:
    from .lastepochtools_importer import (
        _get_affix_map, _get_item_subtype_map, _get_unique_items,
        _SLOT_TO_BASE_TYPE_IDS,
    )

    encoded = raw["id"]
    base_type = None
    name = None
    rarity = None
    decoded = decode_identifier(encoded, "I", 10)
    if decoded and decoded[0] == "1":
        base_type, subtype = int(decoded[1:4]), int(decoded[4:7])
        # Nonzero rarity/unique fields require a separate verified mapping.
        if base_type in _SLOT_TO_BASE_TYPE_IDS.get(slot, []) and decoded[7:] == "000":
            name = _get_item_subtype_map().get((base_type, subtype))
    elif decode_identifier(encoded, "U", 6):
        rarity = "unique"
        catalog_slot = {"ring_1": "ring", "ring_2": "ring", "weapon1": "weapon",
                        "weapon2": "weapon"}.get(slot, slot)
        matches = [item for item in _get_unique_items().get(catalog_slot, [])
                   if item.get("let_id") == encoded]
        if len(matches) == 1:
            name = f"{matches[0]['name']} ({matches[0]['base']})"
    if not name:
        missing.append(f"gear_base:{slot}:{encoded}")

    affixes = []
    for source in raw.get("affixes", []) or []:
        entry = source if isinstance(source, dict) else {"id": source}
        affix_id = str(entry.get("id", entry.get("affixID", "")))
        decoded_affix = decode_identifier(affix_id, "A", 3)
        numeric_id = str(int(decoded_affix)) if decoded_affix else affix_id
        info = _get_affix_map().get(numeric_id) if decoded_affix or affix_id.isdigit() else None
        affix = {"id": numeric_id, "name": info["name"] if info else None,
                 "tier": entry.get("tier", entry.get("t"))}
        if "r" in entry:
            affix["roll"] = entry["r"]
        affixes.append(affix)
        if not info:
            missing.append(f"gear_affix:{slot}:{affix_id}")

    if rarity is None and name:
        tiers = [a["tier"] for a in affixes if isinstance(a["tier"], int)]
        rarity = ("exalted" if any(t >= 6 for t in tiers) else
                  "rare" if len(affixes) >= 3 else "magic" if affixes else "normal")
    editor_slot = {"body_armour": "body", "ring_1": "ring", "ring_2": "ring",
                   "weapon1": "weapon", "weapon2": "offhand", "off_hand": "offhand"}.get(slot, slot)
    if slot == "idol_altar" and base_type is not None:
        from .lastepochtools_importer import _BASE_TYPE_TO_SLOT
        editor_slot = (_BASE_TYPE_TO_SLOT or {}).get(base_type, slot)
    return {"slot": editor_slot, "source_slot": slot, "base_type_id": base_type, "item_name": name,
            "rarity": rarity, "affixes": affixes, "_raw": raw}
