import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from server.algorithm import (
    arabic_words,
    canonical_code_tokens,
    code_tokens,
    compare,
    compare_all,
    containment,
    fold_arabic,
    fold_digits,
    hash_string,
    jaccard,
    matched_runs,
    raw_code_tokens,
    shingles,
    strip_code_comments,
    verdict,
    winnow,
    fingerprint,
)
from server.loader import load_documents


class FoldingTest(unittest.TestCase):
    def test_diacritics_removed(self):
        self.assertEqual(fold_arabic("كِتَابٌ"), "كتاب")

    def test_tatweel_removed(self):
        self.assertEqual(fold_arabic("كـــتاب"), "كتاب")

    def test_alef_forms_unified(self):
        self.assertEqual(fold_arabic("أحمد إبراهيم آدم"), "احمد ابراهيم ادم")

    def test_teh_marbuta_unified(self):
        self.assertEqual(fold_arabic("شبكة"), fold_arabic("شبكه"))

    def test_alef_maqsura_unified(self):
        self.assertEqual(fold_arabic("هدى"), fold_arabic("هدي"))

    def test_zero_width_removed(self):
        self.assertEqual(fold_arabic("بي\u200dت"), "بيت")

    def test_arabic_digits_folded(self):
        self.assertEqual(fold_digits("٣٢١"), "321")

    def test_eastern_digits_folded(self):
        self.assertEqual(fold_digits("۴۵۶"), "456")

    def test_lowercases_latin(self):
        self.assertEqual(fold_arabic("Hello"), "hello")


class WordTest(unittest.TestCase):
    def test_punctuation_dropped(self):
        self.assertEqual(arabic_words("الشبكات، أساس. الاتصال!"), ["الشبكات", "اساس", "الاتصال"])

    def test_empty_text_gives_no_words(self):
        self.assertEqual(arabic_words("   ...   "), [])

    def test_diacritics_do_not_split_words(self):
        self.assertEqual(arabic_words("كِتَابٌ جديد"), ["كتاب", "جديد"])


class CodeTest(unittest.TestCase):
    def test_line_comments_stripped(self):
        self.assertEqual(strip_code_comments("x = 1  # note\n").strip(), "x = 1")

    def test_block_comments_stripped(self):
        self.assertEqual(strip_code_comments("a /* hidden */ b").split(), ["a", "b"])

    def test_docstrings_stripped(self):
        source = 'def f():\n    """hidden"""\n    return 1\n'
        self.assertNotIn("hidden", strip_code_comments(source))

    def test_string_kept_whole(self):
        tokens = raw_code_tokens('say("hello there")')
        self.assertIn('"hello there"', tokens)

    def test_string_marker(self):
        self.assertIn("STR", code_tokens('say("hello")'))

    def test_numbers_become_marker(self):
        self.assertIn("NUM", code_tokens("x = 42"))

    def test_renamed_variables_canonicalised(self):
        left = canonical_code_tokens("def total(items):\n    return items[0] + 1\n")
        right = canonical_code_tokens("def summary(rows):\n    return rows[0] + 2\n")
        self.assertEqual(left, right)

    def test_keywords_survive(self):
        tokens = canonical_code_tokens("for item in items:\n    return item\n")
        self.assertIn("for", tokens)
        self.assertIn("return", tokens)


class HashTest(unittest.TestCase):
    def test_matches_javascript_fnv1a(self):
        self.assertEqual(hash_string("abc"), 440920331)

    def test_hash_is_stable(self):
        self.assertEqual(hash_string("الشبكات"), hash_string("الشبكات"))

    def test_hash_differs_for_different_text(self):
        self.assertNotEqual(hash_string("الشبكات"), hash_string("البروتوكول"))


class ShingleTest(unittest.TestCase):
    def test_shingle_count(self):
        self.assertEqual(len(shingles(list("abcdef"), 3)), 4)

    def test_shingles_join_with_separator(self):
        self.assertEqual(shingles(["a", "b", "c"], 2), ["a\u0001b", "b\u0001c"])

    def test_short_input_becomes_one_shingle(self):
        self.assertEqual(len(shingles(["a", "b"], 5)), 1)

    def test_empty_input(self):
        self.assertEqual(shingles([], 3), [])

    def test_bad_size_rejected(self):
        with self.assertRaises(ValueError):
            shingles(["a"], 0)


class WinnowTest(unittest.TestCase):
    def test_smallest_kept_per_window(self):
        entries = [{"hash": value, "position": index} for index, value in enumerate([9, 3, 7, 1, 8, 2])]
        picked = winnow(entries, 3)
        self.assertTrue(all(entry["hash"] in (3, 1, 2) for entry in picked))

    def test_short_list_keeps_one(self):
        entries = [{"hash": value, "position": index} for index, value in enumerate([5, 2, 9])]
        self.assertEqual(len(winnow(entries, 4)), 1)

    def test_empty_list(self):
        self.assertEqual(winnow([], 3), [])


class CompareTest(unittest.TestCase):
    def test_identical_documents_score_one(self):
        tokens = arabic_words("الشبكات أساس الاتصال بين الأجهزة في كل شبكة")
        self.assertEqual(compare(tokens, tokens)["containment"], 1.0)

    def test_unrelated_documents_score_low(self):
        left = arabic_words("الشبكات أساس الاتصال بين الأجهزة في كل شبكة")
        right = arabic_words("قواعد البيانات تنظم تخزين المعلومات في جداول مترابطة")
        self.assertLess(compare(left, right)["containment"], 0.2)

    def test_short_text_inside_long_text_scores_high(self):
        long_text = arabic_words(
            "المقدمة تتحدث عن الشبكات وأنواعها ثم نتناول البروتوكولات وطبقاتها "
            "بعد ذلك نشرح التقسيم والقناع والأجهزة المتصلة في الشبكة المحلية"
        )
        short_text = arabic_words("المقدمة تتحدث عن الشبكات وأنواعها ثم نتناول")
        self.assertGreater(compare(short_text, long_text)["containment"], 0.6)

    def test_containment_empty_is_zero(self):
        self.assertEqual(containment(set(), {1}), 0.0)

    def test_jaccard_of_same_set_is_one(self):
        self.assertEqual(jaccard({1, 2}, {1, 2}), 1.0)

    def test_jaccard_empty_sets(self):
        self.assertEqual(jaccard(set(), set()), 0.0)

    def test_fingerprint_positions_ascending(self):
        positions = [entry["position"] for entry in fingerprint(arabic_words(" ".join("كلمة%d" % index for index in range(40))))]
        self.assertEqual(positions, sorted(positions))


class VerdictTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(verdict(1.0)["label"], "متطابق")
        self.assertEqual(verdict(0.9)["label"], "شبه متطابق")
        self.assertEqual(verdict(0.7)["band"], "copy")
        self.assertEqual(verdict(0.4)["band"], "suspicious")
        self.assertEqual(verdict(0.2)["band"], "low")
        self.assertEqual(verdict(0.05)["band"], "clean")


class RunsTest(unittest.TestCase):
    def test_finds_shared_passage(self):
        left = "المقدمة تتحدث عن الشبكات وأنواعها ثم نتناول البروتوكولات".split()
        right = "نتناول البروتوكولات وطبقاتها بعد ذلك".split()
        runs = matched_runs(left, right, 2, 3)
        self.assertTrue(runs)
        self.assertIn("البروتوكولات", runs[0]["text"])

    def test_no_runs_for_unrelated(self):
        self.assertEqual(matched_runs("أ ب ج د".split(), "و ز ح ط".split(), 2, 3), [])

    def test_display_tokens_used(self):
        left = ["ID0", "ID1", "ID2"]
        display = ["def", "total", "x"]
        runs = matched_runs(left, left, 2, 1, display)
        self.assertIn("def", runs[0]["text"])


class LoaderTest(unittest.TestCase):
    def test_loads_text_and_code(self):
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "a.txt"), "w", encoding="utf-8") as handle:
                handle.write("الشبكات أساس الاتصال بين الأجهزة")
            with open(os.path.join(folder, "b.py"), "w", encoding="utf-8") as handle:
                handle.write("def total(items):\n    return len(items)\n")
            documents = load_documents(folder)
        modes = {document["name"]: document["mode"] for document in documents}
        self.assertEqual(modes["a.txt"], "text")
        self.assertEqual(modes["b.py"], "code")

    def test_empty_file_skipped(self):
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "empty.txt"), "w", encoding="utf-8") as handle:
                handle.write("   ")
            self.assertEqual(load_documents(folder), [])


class ReportTest(unittest.TestCase):
    def test_pairs_sorted_by_containment(self):
        documents = [
            {"name": "a", "tokens": arabic_words("واحد اثنان ثلاثة اربعة خمسة")},
            {"name": "b", "tokens": arabic_words("واحد اثنان ثلاثة اربعة خمسة")},
            {"name": "c", "tokens": arabic_words("ستة سبعة ثمانية تسعة عشرة")},
        ]
        pairs = compare_all(documents)
        self.assertEqual(pairs[0]["containment"], 1.0)
        self.assertEqual(pairs[-1]["band"], "clean")

    def test_pair_count(self):
        documents = [{"name": name, "tokens": arabic_words("كلمة " * 12 + name)} for name in ("a", "b", "c", "d")]
        self.assertEqual(len(compare_all(documents)), 6)


if __name__ == "__main__":
    unittest.main()
