"""Run: python3 -m unittest discover -s tests -v   (stdlib only, no network)."""
import importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("bdp", ROOT / "scripts" / "build_directing_plan.py")
bdp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bdp)

def label(seg):
    return bdp.choose(seg)[1]

class KeywordMatching(unittest.TestCase):
    def test_short_word_no_substring_false_positive(self):
        for s in ("মানুষ ভালো থাকুক।", "এটি একটি সমাধান।", "সে মারা গেল।"):
            self.assertNotEqual(label(s), "Family / relationship", s)
    def test_short_word_still_matches(self):
        for s in ("মা ডাকলেন।", "মায়ের হাসি।", "মাকে বললাম।", "বাবার কথা।", "ভাইয়ের সঙ্গে।"):
            self.assertEqual(label(s), "Family / relationship", s)
    def test_sacred_outranks_dua(self):
        self.assertEqual(label("সূরা আল-আম্বিয়ার ৮৩ নম্বর আয়াতে তাঁর দোয়া আছে।"), "Sacred source reference")
    def test_cta(self):
        self.assertEqual(label("চ্যানেলটি সাবস্ক্রাইব করুন।"), "Closing reminder / CTA")
    def test_fallback(self):
        self.assertEqual(label("সে হেঁটে গেল।"), "Narrative / character action")
    def test_all_original_keywords_preserved(self):
        spec_old = importlib.util.spec_from_file_location("old", "/tmp/base/old_script.py")
        if not Path("/tmp/base/old_script.py").exists():
            self.skipTest("baseline not available")
        old = importlib.util.module_from_spec(spec_old); spec_old.loader.exec_module(old)
        new = {bdp.norm(k) for r in bdp.RULES for k in r[2]}
        for kws, *_ in old.RULES:
            for k in kws:
                self.assertIn(bdp.norm(k), new, k)

class Safeguards(unittest.TestCase):
    def test_prophet_flag_and_no_character(self):
        info = bdp.analyze("হযরত আইয়ুব আলাইহিস সালাম ধৈর্য ধরেছিলেন।")
        s = info["scenes"][0]
        self.assertTrue(s["prophet"]); self.assertIn("never depict", s["visual"].lower())
        self.assertIn("No Prophet character", s["cont"])
    def test_title_detected_and_salam_warning(self):
        info = bdp.analyze("একটি শিরোনাম\n\nকেউ একজন হাঁটছিল। সে থামল।")
        self.assertEqual(info["title"], "একটি শিরোনাম")
        self.assertTrue(any("salam" in w for w in info["warnings"]))
    def test_missing_reference_warns_and_never_describes(self):
        reg = json.loads((ROOT / "characters" / "registry.json").read_text(encoding="utf-8"))
        info = bdp.analyze("আসসালামু আলাইকুম। NIROB হাঁটছিল।", reg, ROOT)
        self.assertTrue(any("NIROB" in w for w in info["warnings"]))
        text = bdp.render("x", info)
        for banned in ("panjabi", "topi", "পাঞ্জাবি", "টুপি", "green", "hair"):
            self.assertNotIn(banned, text.lower())
    def test_registry_has_nirob_and_no_files_invented(self):
        reg = json.loads((ROOT / "characters" / "registry.json").read_text(encoding="utf-8"))
        n = [c for c in reg["characters"] if c["id"] == "IJ-MY-001"][0]
        self.assertEqual(n["name"], "NIROB"); self.assertEqual(n["reference_files"], [])

class CLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "build_directing_plan.py"), *args],
                              capture_output=True, text=True)
    def test_real_script_has_all_playbook_fields(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "sub" / "plan.md"
            r = self.run_cli("--input", str(ROOT / "voiceover" / "script.txt"), "--output", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            t = out.read_text(encoding="utf-8")
            for f in ("Voiceover segment / timing", "Setting", "Character & continuity", "2D visual prompt", "Camera",
                      "Action / lip-sync", "Bengali caption (draft)", "Audio / SFX", "Transition", "Religious-source / accuracy note"):
                self.assertEqual(t.count(f"**{f}:**"), t.count("### Scene "), f)
    def test_errors_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_cli("--input", f"{d}/nope.txt", "--output", f"{d}/o.md").returncode, 2)
            e = Path(d) / "e.txt"; e.write_text("  \n", encoding="utf-8")
            self.assertEqual(self.run_cli("--input", str(e), "--output", f"{d}/o.md").returncode, 2)

if __name__ == "__main__":
    unittest.main()
