#!/usr/bin/env python3
"""Build an editable Islamic Jibon 2D scene-direction draft from a Bengali script.

Same CLI as before (--input, --output), so the existing GitHub Actions workflow
keeps working unchanged. Output is an editable Markdown draft; this tool never
generates images/video/voice and never uploads or publishes anything.

Changes vs. the first version:
* Keyword matching is token-aware (short words such as "মা" no longer match
  inside "মানুষ", "সমাধান", ...).
* Sacred-source scenes outrank every other label so accuracy checks are never
  hidden behind a "Dua" or "Family" label.
* Every scene card now has all fields required by
  workflow/directing-playbook-islamic-jibon.md.
* Prophet safeguard: scenes that speak of a Prophet never get a character prompt.
* Character registry is read (if present) but NEVER used to describe or
  redesign a character; approved reference files are the only source of looks.
"""
from pathlib import Path
import argparse
import json
import re
import sys
import unicodedata

# ---------------------------------------------------------------- text helpers
_ZW = dict.fromkeys([0x200C, 0x200D], None)
SUFFIXES = ("র", "য়ের", "ের", "কে", "দের", "ও", "ই")
WORDS_PER_SECOND = 1.9  # rough pace of the slowed (-10%) Bengali narration


def norm(text):
    """NFC-normalise and drop zero-width joiners so spelling variants match."""
    return unicodedata.normalize("NFC", text).translate(_ZW)


def tokens(text):
    return re.findall(r"[\u0980-\u09FF]+", norm(text))


def keyword_hit(keyword, normalized_text, toks):
    kw = norm(keyword)
    if " " in kw or not re.fullmatch(r"[\u0980-\u09FF]+", kw):
        return kw in normalized_text
    if len(kw) <= 3:  # short words: exact token, or token + a common suffix
        return any(t == kw or (t.startswith(kw) and t[len(kw):] in {norm(s) for s in SUFFIXES}) for t in toks)
    return any(t.startswith(kw) for t in toks)


# ----------------------------------------------------------------------- rules
# (key, label, keywords, visual, camera, audio, setting, transition, shot recipe)
# Original keywords are all preserved; a few sacred-text/CTA keywords were added.
RULES = [
    ("cta", "Closing reminder / CTA",
     ("সাবস্ক্রাইব", "শেয়ার", "কমেন্ট", "লাইক"),
     "Practical reminder card and gentle subscribe request; unobtrusive Islamic Jibon branding only where the approved brief allows.",
     "Medium shot or clean text card; no busy motion", "Soft ambience; narration dominant.",
     "Clean, uncluttered closing frame (dark-green/gold branding used sparingly).", "Dissolve or dip to black", "19"),
    ("salam", "Opening salam / hook",
     ("আসসালামু", "আসসালাম"),
     "Wide establishing view, then a gentle push-in; calm clean 2D background.",
     "Wide to medium, slow push-in", "Soft room tone; no loud sting over salam.",
     "Calm establishing place; no clutter.", "Gentle dissolve in", "1"),
    ("sacred", "Sacred source reference",
     ("কুরআন", "আয়াত", "হাদিস", "হাদীস", "সূরা", "সুরা"),
     "Use a clean text insert only after exact Arabic, Bengali meaning, and source are verified. Do not invent quotation text.",
     "Locked text insert; no distracting motion", "Prioritize accurate recitation/voiceover; no competing music.",
     "Plain text card on a simple 2D background; Arabic must stay unobstructed and accurate.", "Cut or soft dissolve", "10"),
    ("worship", "Worship / daily practice",
     ("নামাজ", "সালাত", "সিজদা", "ওজু", "অজু"),
     "Respectful, accurate 2D depiction of the described practice; uncluttered setting.",
     "Medium shot with a slow, steady pan", "Quiet ambience; keep narration clear.",
     "Home prayer space or mosque, accurate posture and direction; no comic staging.", "Cut or soft dissolve", "9"),
    ("dua", "Dua / reflection",
     ("দোয়া", "মুনাজাত", "তাহাজ্জুদ"),
     "Quiet, respectful 2D scene; restrained expression and still composition.",
     "Medium close-up, very slow push-in", "Silence or subtle ambience; no competing audio under recitation.",
     "Quiet, calm setting; minimal objects.", "Slow dissolve", "16"),
    ("family", "Family / relationship",
     ("মা", "বাবা", "পরিবার", "সন্তান", "ভাই", "বোন"),
     "Consistent recurring 2D characters, minimal home setting, clear facial expressions.",
     "Two-shot then listener reaction close-up", "Subtle room tone.",
     "Minimal home setting.", "Cut", "4"),
    ("emotion", "Emotional beat",
     ("কান্না", "চোখের পানি", "কষ্ট", "দুঃখ", "অভিমান"),
     "Close-up of the same character; small, believable expression change, no melodrama.",
     "Slow push-in; hold for a pause", "Silence or restrained underscore.",
     "Simple, quiet setting; focus on face/posture.", "Slow dissolve", "7"),
    ("hope", "Hope / mercy",
     ("আল্লাহর রহমত", "রহমত", "ক্ষমা", "আশা", "ধৈর্য"),
     "Open the composition gently; warm, calm light and hopeful but grounded expression.",
     "Medium shot widening to wide", "Gentle ambience; avoid unsupported promises.",
     "Brightening, open setting; no unsupported promises or supernatural claims.", "Soft dissolve", "17"),
    ("time", "Time shift / memory",
     ("একদিন", "সেদিন", "এরপর", "কয়েক দিন", "অতীত", "মনে পড়ে"),
     "Use a soft dissolve or warm memory tint while preserving character and costume continuity.",
     "Dissolve; gentle lateral pan", "Soft transition only.",
     "Same setting/characters with warm tint or changed light.", "Dissolve (warm tint) or Bengali time card", "12/14"),
]
FALLBACK = ("narrative", "Narrative / character action",
            "Clean 2D cartoon scene with consistent character model, simple setting, readable action, and restrained expression.",
            "Medium shot; gentle pan or slow push-in matched to narration.",
            "Low room tone; narration remains dominant.",
            "Simple 2D setting that matches the narration; no unrequested objects.", "Cut or soft dissolve", "2/3/8")

PROPHET_WORDS = ("নবী", "রাসূল", "আলাইহিস সালাম", "আলাইহিস্ সালাম", "(আ.)", "(আ)", "সাল্লাল্লাহু", "ﷺ")
PROPHET_NOTE = ("PROPHET SAFEGUARD: never depict the Prophet (no face, body or silhouette) and never invent his "
                "words, thoughts or events. Use setting, objects, light, nature or a text card instead.")
SALAM_START = "আসসালামু আলাইকুম"
CHECK_SOURCE = ("VERIFY before approval: exact Arabic, Bengali meaning, surah:ayah / hadith collection and grading. "
                "Never invent or paraphrase as if quoting.")


# ----------------------------------------------------------------- segmentation
def split_segments(text):
    parts = []
    for para in re.split(r"\n\s*\n", text.strip()):
        para = re.sub(r"\s+", " ", para).strip()
        if not para:
            continue
        sentences = re.split(r"(?:(?<=[।!?])|(?<=[।!?][”\"’]))\s+", para)
        bucket = []
        for sentence in sentences:
            if sentence:
                bucket.append(sentence)
            if len(bucket) >= 2:
                parts.append(" ".join(bucket))
                bucket = []
        if bucket:
            parts.append(" ".join(bucket))
    return parts


def split_title(raw):
    """Return (title or None, body). A short first paragraph with no sentence end is a title."""
    paras = re.split(r"\n\s*\n", raw.strip(), maxsplit=1)
    first = paras[0].strip()
    if len(paras) == 2 and "\n" not in first and len(first) <= 120 and not re.search(r"[।!?]", first):
        return first, paras[1]
    return None, raw


# ------------------------------------------------------------------- classifying
def matched_rules(segment):
    n = norm(segment)
    toks = tokens(segment)
    return [r for r in RULES if any(keyword_hit(k, n, toks) for k in r[2])]


def mentions_prophet(segment):
    n = norm(segment)
    toks = tokens(segment)
    return any(keyword_hit(k, n, toks) for k in PROPHET_WORDS)


def choose(segment, index=0, total=1):
    """Return (key, label, visual, camera, audio, setting, transition, recipe, also_labels)."""
    hits = matched_rules(segment)
    if not hits:
        k, label, visual, camera, audio, setting, trans, recipe = FALLBACK
        return k, label, visual, camera, audio, setting, trans, recipe, []
    first = hits[0]
    key, label, _, visual, camera, audio, setting, trans, recipe = first
    if key == "salam" and total > 1 and index >= total / 2:
        label = "Closing salam / reminder"
        recipe = "19"
    also = [h[1] for h in hits[1:]]
    return key, label, visual, camera, audio, setting, trans, recipe, also


# ----------------------------------------------------------------- characters
def load_registry(path):
    if not path or not Path(path).is_file():
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"WARNING: could not read character registry {path}: {exc}", file=sys.stderr)
        return None


def character_status(registry, root):
    rows = []
    for c in (registry or {}).get("characters", []):
        files = c.get("reference_files", [])
        present = [f for f in files if (Path(root) / f).is_file()]
        rows.append({"id": c.get("id", "TBD"), "name": c.get("name", "?"), "status": c.get("status", "unknown"),
                     "aliases": c.get("aliases", []), "files": files, "present": present})
    return rows


def characters_in(segment, chars):
    n = norm(segment).lower()
    return [c for c in chars if any(norm(a).lower() in n for a in c["aliases"] + [c["name"]])]


# -------------------------------------------------------------------- formatting
def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def wrap_caption(text, width=42):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def analyze(raw, registry=None, root="."):
    title, body = split_title(raw)
    segments = split_segments(body)
    chars = character_status(registry, root)
    scenes, t = [], 0.0
    for i, seg in enumerate(segments):
        key, label, visual, camera, audio, setting, trans, recipe, also = choose(seg, i, len(segments))
        prophet = mentions_prophet(seg)
        in_scene = characters_in(seg, chars)
        dur = max(2.0, len(seg.split()) / WORDS_PER_SECOND)
        if prophet:
            visual = PROPHET_NOTE + " Base visual: " + visual if key != "narrative" else PROPHET_NOTE
            cont = "No Prophet character on screen. " + ("Other approved characters only from the registry." if chars else "")
            lip = "No lip-sync for a Prophet; narration only."
        else:
            if in_scene:
                cont = "; ".join(f"{c['name']} ({c['id']}): use the approved reference exactly, no redesign"
                                 + ("" if c["present"] else " — approved file NOT yet in repo") for c in in_scene)
            else:
                cont = "Use only approved characters from characters/registry.json; keep face, age, clothing, colours and proportions identical to the reference sheet."
            lip = "Keep recurring designs consistent; animate mouth only for an on-screen speaker."
        source = CHECK_SOURCE if key == "sacred" else ("Religious/historical claim? Add a source note or flag for review." if prophet else "None detected; still check any religious or historical claim.")
        refs = re.findall(r"[০-৯0-9]+\s*নম্বর\s*আয়াত", norm(seg))
        if refs and key == "sacred":
            source += " Detected reference text: " + "; ".join(refs) + "."
        scenes.append(dict(n=i + 1, key=key, label=label, text=seg, visual=visual, camera=camera, audio=audio,
                           setting=setting, cont=cont, lip=lip, trans=trans, recipe=recipe, also=also,
                           prophet=prophet, source=source, start=t, end=t + dur,
                           caption=wrap_caption(seg)))
        t += dur
    warnings = []
    if segments and SALAM_START not in norm(segments[0]):
        warnings.append("Script does not begin with the required salam “আসসালামু আলাইকুম ওয়া রহমাতুল্লাহি ওয়া বারাকাতুহু।”.")
    if title:
        warnings.append("A title line was detected. It is excluded from scenes, but the voiceover workflow reads the whole file, so the title would be narrated aloud.")
    unfilled = [c for c in chars if not c["present"]]
    if unfilled:
        warnings.append("Approved reference files missing in repo for: " + ", ".join(f"{c['name']} ({c['id']})" for c in unfilled) + ".")
    return dict(title=title, scenes=scenes, chars=chars, warnings=warnings, total=t)


def render(source, info):
    sc = info["scenes"]
    L = ["# Islamic Jibon — Scene Direction Draft", "",
         "> Auto-generated editable first pass. Review every scene, timing, religious reference, and character detail before production.",
         "> This tool does not generate images/video, synthesize voice, upload, schedule, or publish.", "",
         f"**Source script:** `{source}`  ",
         f"**Detected scenes:** {len(sc)}  ",
         f"**Estimated length:** ~{mmss(info['total'])} (rough estimate from word count; replace with real timestamps after recording)  ",
         "**Visual identity:** clean 2D cartoon animation; consistent character sheets; Bengali narration.", ""]
    if info["title"]:
        L += [f"**Title line:** {info['title']}", ""]
    L += ["## Preflight warnings"] + ([f"- ⚠ {w}" for w in info["warnings"]] or ["- None"]) + [""]
    L += ["## Character registry (approved designs are never recreated by this tool)"]
    if info["chars"]:
        for c in info["chars"]:
            ok = "reference file present" if c["present"] else "approved reference file NOT in repo yet"
            L.append(f"- {c['name']} ({c['id']}): status `{c['status']}` — {ok}")
    else:
        L.append("- No `characters/registry.json` found.")
    L += ["", "## Scene index", "", "| Scene | Time (est.) | Type | Shot recipe | Flags |", "|---:|---|---|---|---|"]
    for s in sc:
        flags = ", ".join(x for x in ["PROPHET" if s["prophet"] else "", "VERIFY SOURCE" if s["key"] == "sacred" else ""] if x) or "—"
        L.append(f"| {s['n']} | {mmss(s['start'])}–{mmss(s['end'])} | {s['label']} | {s['recipe']} | {flags} |")
    L += ["", "## Scene cards"]
    for s in sc:
        also = f" (also: {', '.join(s['also'])})" if s["also"] else ""
        L += ["", f"### Scene {s['n']} — {s['label']}{also}",
              f"- **Voiceover segment / timing:** {s['text']}  \n  _~{mmss(s['start'])}–{mmss(s['end'])} (estimate)_",
              f"- **Setting:** {s['setting']}",
              f"- **Character & continuity:** {s['cont']}",
              f"- **2D visual prompt:** {s['visual']}",
              f"- **Camera:** {s['camera']}",
              f"- **Action / lip-sync:** {s['lip']}",
              "- **Bengali caption (draft):** " + " / ".join(s["caption"]),
              f"- **Audio / SFX:** {s['audio']}",
              f"- **Transition:** {s['trans']}",
              f"- **Religious-source / accuracy note:** {s['source']}"]
    L += ["", "## Production checks before approval",
          "- [ ] Verify every Qur'an quotation, surah/ayah reference, hadith wording, collection, and grading.",
          "- [ ] Remove or flag uncertain religious/historical claims; do not invent dialogue or events.",
          "- [ ] Never depict Prophets; check every scene marked PROPHET.",
          "- [ ] Check character continuity against the approved reference files; no redesigns.",
          "- [ ] Add actual scene timestamps after the voiceover is recorded.",
          "- [ ] Review Bengali spelling, captions, lip-sync, sound levels, and copyright.",
          "- [ ] Show the complete package to the channel owner; do not publish without explicit approval for this exact video.", ""]
    return "\n".join(L)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to Bengali script text")
    parser.add_argument("--output", required=True, help="Markdown storyboard output path")
    parser.add_argument("--characters", default=None, help="Path to characters/registry.json (default: auto-detect)")
    args = parser.parse_args(argv)
    source = Path(args.input)
    if not source.is_file():
        print(f"ERROR: script file not found: {source}", file=sys.stderr)
        return 2
    raw = source.read_text(encoding="utf-8").strip()
    if not raw:
        print(f"ERROR: script file is empty: {source}", file=sys.stderr)
        return 2
    root = Path(__file__).resolve().parent.parent
    reg_path = Path(args.characters) if args.characters else root / "characters" / "registry.json"
    info = analyze(raw, load_registry(reg_path), root)
    if not info["scenes"]:
        print("ERROR: no narration segments detected", file=sys.stderr)
        return 2
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(source.as_posix(), info), encoding="utf-8")
    print(f"Created {output} with {len(info['scenes'])} scene cards.")
    for w in info["warnings"]:
        print(f"WARNING: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
