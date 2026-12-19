# Last Epoch Tools import fidelity

The current public planner stores typed LZString identifiers, not protobuf
varints. The decoder uses the URI-safe LZString codec and rejects malformed,
noncanonical, wrong-slot, or unsupported identifiers instead of selecting a
plausible catalog entry.

## Evidence and supported data

Checked on 2026-10-04 against the public
[planner source](https://www.lastepochtools.com/planner/js/planner.js):

- `I`: ten decimal characters: version, three-digit base type, three-digit
  subtype, rarity, two-digit unique ID. Version 1 ordinary bases resolve by
  exact `(baseTypeID, subTypeID)` in `data/items/items.json`.
- `A`: affix ID padded to at least three digits (IDs above 999 keep all digits).
  Resolve against `affix_id` in the existing catalog;
  retain the explicit tier and source roll byte without calculating a magnitude.
- `U`: subtype and unique ID. Only explicit `let_id` catalog matches resolve.
  [Avarice](https://www.lastepochtools.com/db/items/UAzCMoZlI) is verified;
  other unmapped unique IDs remain unresolved. Never infer a unique from its base.
- [Silver Ring](https://www.lastepochtools.com/db/items/IIwBgTKIMwrQ)
  independently verifies the base-item regression fixture.
- Mastery ID 0 means no mastery. Imports and build creation preserve `""`.
- Rive uses `sndr1` in current public planner exports.

Imported equipment retains `_raw` and `source_slot`, including implicit and
unique roll arrays, trade flags, and idol coordinates. The editor uses native
slot names and exposes imported item/affix details, including idols not covered
by its existing grid. Source coordinates are preserved, not simulated.

## Limits and follow-up

This fixes identity import; it does not certify the local catalogs or simulator
for game 1.5. Local affix ranges have inconsistent units. Do not derive rolled
stat values from them until extraction units and source version are verified.
Unique/set coverage requires explicit source-ID mappings; retain unresolved
records until those mappings are verified. Additional affix channels (sealed,
primordial, corrupted) are preserved in `_raw`, not applied to calculations.
The legacy numeric-item import path is unchanged and still has older heuristic
resolution; replacing it requires independently documented numeric fixtures.

Regression coverage: `backend/tests/test_let_import_fidelity.py` exercises exact
public IDs, unknowns, slot mismatch, rarity, preview/save/reload and no mastery.
Frontend coverage verifies imported slot visibility and the fidelity notice.
No character profile or account data is included in tracked fixtures.
