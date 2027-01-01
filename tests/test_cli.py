
"""
Command-line interface tests for SourceKernel.

These tests verify the public CLI behavior without requiring
external providers, network access, credentials, or persistent
state.

The test suite uses only the Python standard library.
"""

from __future__ import annotations

import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

import source_kernel.cli as cli

from source_kernel.capabilities import Capability


class TestCLIParser(unittest.TestCase):
    """Tests for command-line argument parsing."""

    def test_parser_has_capabilities_command(self) -> None:
        parser = cli._build_parser()

        arguments = parser.parse_args(
            ["capabilities"]
        )

        self.assertEqual(
            arguments.command,
            "capabilities",
        )

    def test_parser_accepts_no_command(self) -> None:
        parser = cli._build_parser()

        arguments = parser.parse_args([])

        self.assertIsNone(
            arguments.command,
        )

    def test_parser_rejects_unknown_command(self) -> None:
        parser = cli._build_parser()

        with self.assertRaises(SystemExit) as captured:
            parser.parse_args(
                ["unknown-command"]
            )

        self.assertEqual(
            captured.exception.code,
            2,
        )


class TestCLIMain(unittest.TestCase):
    """Tests for CLI command execution."""

    def test_no_arguments_displays_help(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            result = cli.main([])

        self.assertEqual(result, 0)

        self.assertIn(
            "usage:",
            output.getvalue(),
        )

        self.assertIn(
            "capabilities",
            output.getvalue(),
        )

    def test_capabilities_command_succeeds(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            result = cli.main(["capabilities"])

        self.assertEqual(result, 0)

    def test_capabilities_output_matches_enum(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            cli.main(["capabilities"])

        expected = [
            capability.value
            for capability in Capability
        ]

        actual = output.getvalue().splitlines()

        self.assertEqual(
            actual,
            expected,
        )

    def test_capabilities_output_is_deterministic(
        self,
    ) -> None:
        first_output = io.StringIO()
        second_output = io.StringIO()

        with redirect_stdout(first_output):
            first_result = cli.main(
                ["capabilities"]
            )

        with redirect_stdout(second_output):
            second_result = cli.main(
                ["capabilities"]
            )

        self.assertEqual(
            first_result,
            second_result,
        )

        self.assertEqual(
            first_output.getvalue(),
            second_output.getvalue(),
        )

    def test_capabilities_are_printed_one_per_line(
        self,
    ) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            cli.main(["capabilities"])

        lines = output.getvalue().splitlines()

        self.assertEqual(
            len(lines),
            len(Capability),
        )

        self.assertTrue(
            all(lines)
        )

    def test_capabilities_output_has_no_extra_text(
        self,
    ) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            cli.main(["capabilities"])

        expected = "\n".join(
            capability.value
            for capability in Capability
        ) + "\n"

        self.assertEqual(
            output.getvalue(),
            expected,
        )

    def test_empty_argument_sequence_displays_help(
        self,
    ) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            result = cli.main(())

        self.assertEqual(result, 0)

        self.assertIn(
            "usage:",
            output.getvalue(),
        )

    def test_unknown_argument_returns_parser_error(
        self,
    ) -> None:
        with patch(
            "sys.stderr",
            new_callable=io.StringIO,
        ):
            with self.assertRaises(SystemExit) as captured:
                cli.main(
                    ["unknown-command"]
                )

        self.assertEqual(
            captured.exception.code,
            2,
        )


class TestCLIEntryPoint(unittest.TestCase):
    """Tests for the Python module entry point."""

    def test_main_entry_point_delegates_to_cli(
        self,
    ) -> None:
        from source_kernel import __main__

        self.assertIs(
            __main__.main,
            cli.main,
        )

    def test_entry_point_does_not_duplicate_cli_logic(
        self,
    ) -> None:
        from source_kernel import __main__

        self.assertEqual(
            __main__.main.__module__,
            "source_kernel.cli",
        )


if __name__ == "__main__":
    unittest.main()
