# Characters — approved designs

**Hard rules**
1. Approved designs are owned by the channel owner. Never invent, recreate, redraw, "improve" or re-describe them.
2. NIROB (IJ-MY-001) must stay exactly as approved. Only the owner's approved reference files define how he looks.
3. Never overwrite or delete a file in `characters/approved/`. A new version gets a new filename (e.g. `-v2`) and needs owner approval first.
4. This repository stores no character appearance text on purpose: appearance lives only in the approved image/sheet files.
5. Prophets are never depicted (see `rules/MASTER_RULES.md`).

**How to add an approved file**
1. Upload the owner-approved file(s) into `characters/approved/` (suggested name: `IJ-MY-001_NIROB_<what>.png`).
2. Add the repo-relative path to that character's `reference_files` in `registry.json` and keep `status` accurate.
3. Assign IDs for the other cast members in `registry.json` only when the owner provides them (currently `TBD`).

`registry.json` is read by `scripts/build_directing_plan.py` only to warn when a reference file is missing and to remind scenes to use the approved reference. The script never generates a character description.
