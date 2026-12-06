"""grep -q must not sit on the consumer side of a pipeline.

The rejected line is .github/scripts/nightly-publish.sh:148 at e270209,
the first commit of PR #21. pipefail turned the early grep exit into 141
after the nightly tag already existed.
"""

import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts/check_pipeline_grep.py"

HISTORICAL = textwrap.dedent(
    """\
    set -euo pipefail
    if grep -Eq '404|Not Found' "${list_err}"; then
      refs=""
    fi
    if ! tar -tzf "${tmp}" | grep -q '/Package.swift$'; then
      echo "archive is missing Package.swift: ${url}" >&2
      exit 1
    fi
    """
)


class PipelineGrepTests(unittest.TestCase):
    def check(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "sample.sh"
            path.write_text(source)
            return subprocess.run(
                [sys.executable, str(CHECK), str(path)],
                capture_output=True,
                text=True,
            )

    def test_repository_scripts_pass(self):
        result = subprocess.run(
            [sys.executable, str(CHECK)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_historical_archive_check_is_rejected(self):
        result = self.check(HISTORICAL)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr.count("grep ... >/dev/null"), 1)
        self.assertIn(":5:", result.stderr)

    def test_file_grep_or_list_and_drained_pipeline_are_accepted(self):
        source = textwrap.dedent(
            """\
            if grep -Eq '404|Not Found' "${list_err}"; then
              exit 0
            fi
            foo || grep -q pattern "$file"
            producer | cat; grep -q pattern "$file"
            tar -tzf "${tmp}" | grep '/Package.swift$' >/dev/null
            tar -tzf "${tmp}" | grep -E '/Package.swift$'
            # tar -tzf "${tmp}" | grep -q '/Package.swift$'
            """
        )
        result = self.check(source)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_quiet_flags_in_a_pipeline_are_rejected(self):
        for source in (
            "tar -tzf \"$tmp\" | grep --quiet pattern\n",
            "tar -tzf \"$tmp\" \\\n  | grep -E -q pattern\n",
            "tar -tzf \"$tmp\" |\n  grep -q pattern\n",
            "producer | grep -q pattern; echo done\n",
        ):
            with self.subTest(source=source):
                result = self.check(source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("grep ... >/dev/null", result.stderr)
