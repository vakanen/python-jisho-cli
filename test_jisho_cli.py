"""Exercise dictionary links without contacting the API."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import jisho_cli


class LinkTests(unittest.TestCase):
    """Links belong to individual senses, not alternative word forms."""

    def output(self, links, tty=False, term="xterm"):
        """Run a lookup with a second sense and an alternative form."""
        result = {
            "japanese": [{"word": "日本"}, {"reading": "にほん"}],
            "senses": [
                {"parts_of_speech": ["Noun"], "english_definitions": ["Japan"]},
                {
                    "parts_of_speech": ["Wikipedia definition"],
                    "english_definitions": ["Japan"],
                    "links": links,
                },
            ],
        }
        stream = io.StringIO()
        stream.isatty = lambda: tty
        with (
            patch("sys.argv", ["jisho-cli", "日本"]),
            patch.dict("os.environ", TERM=term),
            patch("jisho_cli.requests.get") as get,
            redirect_stdout(stream),
        ):
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"meta": {"status": 200}, "data": [result]}
            jisho_cli.main()
            get.assert_called_once()
        return stream.getvalue()

    def test_plain_output(self):
        """Piped output includes both links once without terminal escapes."""
        output = self.output([
            {"text": "Wikipedia", "url": "https://example.org/Japan"},
            {"url": "http://example.org/日本"},
        ])
        self.assertEqual(output.count("Wikipedia: https://example.org/Japan"), 1)
        self.assertEqual(output.count("http://example.org/日本"), 1)
        self.assertNotIn("\033]8;", output)

    def test_dumb_terminal(self):
        """Keep URLs as plain text on a dumb terminal."""
        output = self.output([{"url": "https://example.org/"}], tty=True, term="dumb")
        self.assertIn("https://example.org/", output)
        self.assertNotIn("\033]8;", output)

    def test_terminal_link(self):
        """Keep the visible URL even on terminals that ignore OSC 8."""
        output = self.output([{"url": "https://example.org/日本"}], tty=True)
        self.assertIn(
            "\033]8;;https://example.org/%E6%97%A5%E6%9C%AC\033\\"
            "https://example.org/日本\033]8;;\033\\",
            output,
        )

    def test_missing_or_unsafe_link(self):
        """Ignore empty URLs, non-web schemes and terminal control characters."""
        links = [
            {},
            {"url": "file:///example"},
            {"url": "https://example.org/\033\\"},
            {"text": "title\007", "url": "https://example.org/"},
        ]
        self.assertEqual(self.output(links, tty=True), self.output([], tty=True))
