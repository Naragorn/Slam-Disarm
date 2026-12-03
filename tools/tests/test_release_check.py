import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import release_check as rc  # noqa: E402


class VersionTests(unittest.TestCase):
    def test_manifest_version(self):
        self.assertEqual(rc.manifest_version('{"Name": "x", "ModVersion": "0.2.0"}'), "0.2.0")

    def test_changelog_top_version_skips_blank_lines(self):
        self.assertEqual(rc.changelog_top_version("\n0.2.0\n- a\n\n0.1.1\n- b\n"), "0.2.0")

    def test_changelog_empty(self):
        self.assertIsNone(rc.changelog_top_version("\n\n"))

    def test_versions_match(self):
        self.assertEqual(rc.check_versions("0.2.0", "0.2.0"), [])

    def test_versions_differ(self):
        self.assertEqual(len(rc.check_versions("0.2.0", "0.1.1")), 1)

    def test_changelog_missing_version(self):
        self.assertEqual(len(rc.check_versions("0.2.0", None)), 1)


class TextTests(unittest.TestCase):
    CS = '[ModOption("Slam Disarm Enabled", "x")]\n[ModOption("Min Slam Speed", "y", nameof(V))]\n'

    def test_option_names(self):
        self.assertEqual(rc.option_names(self.CS), ["Slam Disarm Enabled", "Min Slam Speed"])

    def test_all_options_documented(self):
        self.assertEqual(rc.check_options(["A b", "C"], "A b and C", "C, A b"), [])

    def test_option_missing_in_one_text(self):
        problems = rc.check_options(["A b", "C"], "A b and C", "only A b")
        self.assertEqual(len(problems), 1)
        self.assertIn("C", problems[0])

    def test_no_options_found_is_a_problem(self):
        self.assertEqual(len(rc.check_options([], "x", "y")), 1)

    def test_untested_marker_blocks(self):
        self.assertEqual(len(rc.check_untested_marker("[*]" + rc.UNTESTED_MARKER + ", only in")), 1)

    def test_no_untested_marker(self):
        self.assertEqual(rc.check_untested_marker("[*]Player against NPCs only."), [])


class CutListTests(unittest.TestCase):
    def test_outputs(self):
        tsv = "# c\n\nstill\ta.mp4\t1\t-\t01-thumb\nheader\ta.mp4\t1\t-\theader\ngif\ta.mp4\t1\t3\tg\nvideo\ta.mp4\t0\t9\tv\n"
        self.assertEqual(
            rc.cut_list_outputs(tsv),
            [("still", "01-thumb.jpg"), ("header", "header.jpg"), ("gif", "g.gif"), ("video", "v.mp4")],
        )

    def test_unknown_kind_is_skipped_by_parser_and_reported(self):
        self.assertEqual(rc.cut_list_outputs("poster\ta\t1\t-\tp\n"), [("poster", None)])

    def test_no_thumb_line(self):
        problems = rc.check_cut_list([("still", "02-grab.jpg"), ("header", "header.jpg")])
        self.assertTrue(any("01-thumb" in p for p in problems))

    def test_no_header_line(self):
        problems = rc.check_cut_list([("still", "01-thumb.jpg")])
        self.assertTrue(any("header" in p for p in problems))

    def test_unknown_kind_reported(self):
        problems = rc.check_cut_list([("still", "01-thumb.jpg"), ("header", "header.jpg"), ("poster", None)])
        self.assertTrue(any("poster" in p for p in problems))

    def test_complete_cut_list(self):
        self.assertEqual(rc.check_cut_list([("still", "01-thumb.jpg"), ("header", "header.jpg")]), [])


class MediaTests(unittest.TestCase):
    def test_missing_file(self):
        self.assertEqual(len(rc.check_media("still", "a.jpg", None)), 1)

    def test_still_right_size(self):
        self.assertEqual(rc.check_media("still", "a.jpg", rc.MediaFacts(1920, 1080, 300_000)), [])

    def test_still_wrong_size(self):
        self.assertEqual(len(rc.check_media("still", "a.jpg", rc.MediaFacts(960, 540, 1))), 1)

    def test_header_right(self):
        self.assertEqual(rc.check_media("header", "h.jpg", rc.MediaFacts(1300, 372, 400_000)), [])

    def test_header_too_big_file(self):
        self.assertEqual(len(rc.check_media("header", "h.jpg", rc.MediaFacts(1300, 372, 400_001))), 1)

    def test_header_wrong_size_and_too_big(self):
        self.assertEqual(len(rc.check_media("header", "h.jpg", rc.MediaFacts(1400, 396, 500_000))), 2)

    def test_video_must_be_1080p(self):
        self.assertEqual(len(rc.check_media("video", "v.mp4", rc.MediaFacts(1920, 540, 1))), 1)
        self.assertEqual(rc.check_media("video", "v.mp4", rc.MediaFacts(1920, 1080, 1)), [])

    def test_gif_any_size(self):
        self.assertEqual(rc.check_media("gif", "g.gif", rc.MediaFacts(960, 540, 5_000_000)), [])

    def test_draft_media_refused(self):
        self.assertEqual(len(rc.check_media("still", "draft-01-thumb.jpg", rc.MediaFacts(1920, 1080, 1))), 1)


class ZipTests(unittest.TestCase):
    def test_zip_missing(self):
        self.assertEqual(len(rc.check_zip(None, "abc")), 1)

    def test_zip_matches_build(self):
        entries = {"SlamDisarm/SlamDisarm.dll": "abc", "SlamDisarm/manifest.json": "m"}
        self.assertEqual(rc.check_zip(entries, "abc"), [])

    def test_zip_has_old_dll(self):
        entries = {"SlamDisarm/SlamDisarm.dll": "old", "SlamDisarm/manifest.json": "m"}
        self.assertEqual(len(rc.check_zip(entries, "abc")), 1)

    def test_zip_wrong_layout(self):
        entries = {"SlamDisarm.dll": "abc", "manifest.json": "m"}
        self.assertEqual(len(rc.check_zip(entries, "abc")), 2)


class GitTests(unittest.TestCase):
    def test_clean_and_pushed(self):
        self.assertEqual(rc.check_git("", 0), [])

    def test_dirty(self):
        self.assertEqual(len(rc.check_git(" M README.md\n", 0)), 1)

    def test_unpushed(self):
        self.assertEqual(len(rc.check_git("", 2)), 1)

    def test_upstream_unknown(self):
        self.assertEqual(len(rc.check_git("", None)), 1)


if __name__ == "__main__":
    unittest.main()
