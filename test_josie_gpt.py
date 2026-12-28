import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call

from josie_gpt import main, rotate


class Rotation(unittest.TestCase):
    @patch("josie_gpt.generate", side_effect=["first", OSError(), "fallback", "third"])
    def test_rotation_and_recovery(self, generate):
        with tempfile.TemporaryDirectory() as directory:
            args = ("task", ["a", "b"], Path(directory) / "turn")
            self.assertEqual(rotate(*args), ("a", "first"))
            self.assertEqual(rotate(*args), ("a", "fallback"))
            self.assertEqual(rotate(*args), ("a", "third"))
            self.assertEqual(generate.call_args_list, [call(m, "task") for m in "abaa"])

    @patch("josie_gpt.generate", return_value="")
    def test_exhaustion(self, generate):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(RuntimeError):
                rotate("task", ["a", "b"], Path(directory) / "turn")
            self.assertEqual(generate.call_count, 2)

    @patch("josie_gpt.generate", return_value="ok")
    def test_invalid_state_starts_from_first_model(self, generate):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "turn"
            state.write_text("not-a-number")
            self.assertEqual(rotate("task", ["a", "b"], state), ("a", "ok"))
            self.assertEqual(generate.call_args_list, [call("a", "task")])
            self.assertEqual(state.read_text(), "1")


class Cli(unittest.TestCase):
    def run_main(self, argv=("josie_gpt",), stdin="", env=None):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch("sys.argv", list(argv)), patch("sys.stdin", io.StringIO(stdin)):
            with patch.dict(os.environ, env or {}, clear=True):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    main()
        return stdout.getvalue(), stderr.getvalue()

    @patch("josie_gpt.rotate", return_value=("a", "echo hi"))
    def test_reads_tasks_and_prints_proposals(self, rotate):
        with tempfile.TemporaryDirectory() as directory:
            stdout, stderr = self.run_main(stdin="task\n", env={"XDG_STATE_HOME": directory})
        self.assertEqual(stdout, "echo hi\n")
        self.assertEqual(stderr, "a\n")
        rotate.assert_called_once()
        self.assertEqual(rotate.call_args.args[0], "task")
        self.assertEqual(rotate.call_args.args[1], ["gpt-6.2-sol", "gpt-6.1-sol"])

    @patch("josie_gpt.rotate", side_effect=RuntimeError("No configured model responded."))
    def test_failure_sets_nonzero_exit_status(self, rotate):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(SystemExit) as raised:
                self.run_main(stdin="task\n", env={"XDG_STATE_HOME": directory})
        self.assertEqual(raised.exception.code, 1)

    def test_rejects_positional_arguments(self):
        with self.assertRaises(SystemExit):
            self.run_main(argv=("josie_gpt", "task"))

    def test_rejects_empty_model_list(self):
        with self.assertRaises(SystemExit):
            self.run_main(env={"JOSIE_MODELS": " , "})

    def test_help_does_not_read_tasks(self):
        stdout, _ = self.run_main(argv=("josie_gpt", "--help"))
        self.assertIn("JOSIE_MODELS", stdout)
