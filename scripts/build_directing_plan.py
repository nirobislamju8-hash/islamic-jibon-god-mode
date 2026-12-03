#!/usr/bin/env python3
"""Build an editable Islamic Jibon 2D scene-direction draft from a Bengali script."""
from pathlib import Path
import argparse
import re
import sys

RULES = [
    (("আসসালামু", "আসসালাম"), "Opening salam / hook", "Wide establishing view, then a gentle push-in; calm clean 2D background.", "Wide to medium, slow push-in", "Soft room tone; no loud sting over salam."),
    (("নামাজ", "সালাত", "সিজদা", "ওজু", "অজু"), "Worship / daily practice", "Respectful, accurate 2D depiction of the described practice; uncluttered setting.", "Medium shot with a slow, steady pan", "Quiet ambience; keep narration clear."),
    (("দোয়া", "দোয়া", "মুনাজাত", "তাহাজ্জুদ"), "Dua / reflection", "Quiet, respectful 2D scene; restrained expression and still composition.", "Medium close-up, very slow push-in", "Silence or subtle ambience; no competing audio under recitation."),
    (("কুরআন", "আয়াত", "আয়াত", "হাদিস", "হাদীস"), "Sacred source reference", "Use a clean text insert only after exact Arabic, Bengali meaning, and source are verified. Do not invent quotation text.", "Locked text insert; no distracting motion", "Prioritize accurate recitation/voiceover; no competing music."),
    (("মা", "বাবা", "পরিবার", "সন্তান", "ভাই", "বোন"), "Family / relationship", "Consistent recurring 2D characters, minimal home setting, clear facial expressions.", "Two-shot then listener reaction close-up", "Subtle room tone."),
    (("কান্না", "চোখের পানি", "কষ্ট", "দুঃখ", "অভিমান"), "Emotional beat", "Close-up of the same character; small, believable expression change, no melodrama.", "Slow push-in; hold for a pause", "Silence or restrained underscore."),
    (("আল্লাহর রহমত", "রহমত", "ক্ষমা", "আশা", "ধৈর্য"), "Hope / mercy", "Open the composition gently; warm, calm light and hopeful but grounded expression.", "Medium shot widening to wide", "Gentle ambience; avoid unsupported promises."),
    (("একদিন", "সেদিন", "এরপর", "কয়েক দিন", "কয়েক দিন", "অতীত", "মনে পড়ে", "মনে পড়ে"), "Time shift / memory", "Use a soft dissolve or warm memory tint while preserving character and costume continuity.", "Dissolve; gentle lateral pan", "Soft transition only."),
]

def split_segments(text):
    parts = []
    for para in re.split(r"\n\s*\n", text.strip()):
        para = re.sub(r"\s+", " ", para).strip()
        if not para:
            continue
        sentences = re.split(r"(?<=[।!?])\s+", para)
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

def choose(segment):
    for keywords, label, visual, camera, audio in RULES:
        if any(word in segment for word in keywords):
            return label, visual, camera, audio
    return ("Narrative / character action",
            "Clean 2D cartoon scene with consistent character model, simple setting, readable action, and restrained expression.",
            "Medium shot; gentle pan or slow push-in matched to narration.",
            "Low room tone; narration remains dominant.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to Bengali script text")
    parser.add_argument("--output", required=True, help="Markdown storyboard output path")
    args = parser.parse_args()
    source = Path(args.input)
    if not source.is_file():
        print(f"ERROR: script file not found: {source}", file=sys.stderr)
        return 2
    raw = source.read_text(encoding="utf-8").strip()
    if not raw:
        print(f"ERROR: script file is empty: {source}", file=sys.stderr)
        return 2
    segments = split_segments(raw)
    if not segments:
        print("ERROR: no narration segments detected", file=sys.stderr)
        return 2
    lines = [
        "# Islamic Jibon — Scene Direction Draft",
        "",
        "> Auto-generated editable first pass. Review every scene, timing, religious reference, and character detail before production.",
        "> This tool does not generate images/video, synthesize voice, upload, schedule, or publish.",
        "",
        f"**Source script:** `{source.as_posix()}`  ",
        f"**Detected scenes:** {len(segments)}  ",
        "**Visual identity:** clean 2D cartoon animation; consistent character sheets; Bengali narration.",
        "",
        "| Scene | Voiceover segment | Direction / 2D visual prompt | Camera | Character / lip-sync | Audio / SFX |",
        "|---:|---|---|---|---|---|",
    ]
    for i, segment in enumerate(segments, 1):
        label, visual, camera, audio = choose(segment)
        safe = segment.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {i} — {label} | {safe} | {visual} | {camera} | Keep recurring designs consistent; animate mouth only for an on-screen speaker. | {audio} |")
    lines += [
        "",
        "## Production checks before approval",
        "- [ ] Verify every Qur'an quotation, surah/ayah reference, hadith wording, collection, and grading.",
        "- [ ] Remove or flag uncertain religious/historical claims; do not invent dialogue or events.",
        "- [ ] Check character continuity and respectful depiction.",
        "- [ ] Add actual scene timestamps after the voiceover is recorded.",
        "- [ ] Review Bengali spelling, captions, lip-sync, sound levels, and copyright.",
        "- [ ] Show the complete package to the channel owner; do not publish without explicit approval.",
        "",
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Created {output} with {len(segments)} scene cards.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
