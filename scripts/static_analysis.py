"""Run checks in order and write a Markdown report."""

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path


CHECKS = (
    ("Black", ["black", "--check", "--diff", "--quiet", "."]),
    ("Flake8", ["flake8", "src", "--extend-ignore=CCR001"]),
    (
        "Flake8 Cognitive Complexity",
        [
            "flake8",
            "src",
            "--require-plugins=flake8-cognitive-complexity",
            "--select=CCR001",
            "--max-cognitive-complexity=7",
        ],
    ),
    (
        "Pyrefly",
        [
            "pyrefly",
            "check",
            "--config",
            "pyrefly.toml",
            "--summary=full",
            "--min-severity=info",
            "--python-interpreter-path",
            sys.executable,
        ],
    ),
    ("Vulture", ["vulture", "src", "vulture_whitelist.py"]),
    ("Bandit", ["bandit", "-r", "src"]),
    ("Pytest", [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=Path("static-analysis.md"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with args.report.open("w", encoding="utf-8") as report:
        report.write("# Результаты статического анализа и тестов\n")
        for index, (name, command) in enumerate(CHECKS, start=1):
            rendered = shlex.join(command)
            print(f"\n{name}: {rendered}", flush=True)
            try:
                result = subprocess.run(
                    command,
                    cwd=root,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    check=False,
                )
                output, status = result.stdout, result.returncode
            except OSError as error:
                output, status = str(error), 127

            if output:
                print(output, end="", flush=True)
            longest = max(map(len, re.findall(r"`+", rendered + output)), default=0)
            fence = "`" * max(3, longest + 1)
            report.write(
                f"\n## {index}. {name}\n\n"
                f"Код завершения: {status}\n\n"
                f"{fence}text\n$ {rendered}\n{output}"
            )
            if output and not output.endswith("\n"):
                report.write("\n")
            report.write(f"{fence}\n")
            report.flush()
            if status != 0:
                report.write(
                    "\nЦепочка остановлена: оставшиеся проверки не запускались.\n"
                )
                return status if status > 0 else 128 - status
    return 0


if __name__ == "__main__":
    sys.exit(main())
