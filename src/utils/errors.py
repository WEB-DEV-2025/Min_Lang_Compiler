"""
Centralised Error Handling for MinLang Compiler

Provides:
  • CompilerError — base exception with source-location formatting
  • ErrorHandler  — collects errors / warnings during compilation,
                    prints them to stderr, and tracks counts
"""

import sys
from typing import List


class CompilerError(Exception):
    """Base exception that includes source location information."""

    def __init__(self, message: str, line: int = 0, column: int = 0,
                 filename: str = ""):
        self.message = message
        self.line = line
        self.column = column
        self.filename = filename
        super().__init__(self._fmt())

    def _fmt(self) -> str:
        loc = ""
        if self.filename:
            loc += f"{self.filename}:"
        if self.line > 0:
            loc += f"{self.line}:"
        if self.column > 0:
            loc += f"{self.column}:"
        return f"{loc} {self.message}" if loc else self.message


class ErrorHandler:
    """Accumulates compilation errors and warnings."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.error_count = 0
        self.warning_count = 0
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def _format(self, level, msg, line, col, fn):
        loc = ""
        if fn:
            loc += f"{fn}:"
        if line > 0:
            loc += f"{line}:"
        if col > 0:
            loc += f"{col}:"
        return f"{loc} {level}: {msg}" if loc else f"{level}: {msg}"

    def report_error(self, msg, line=0, col=0, filename=""):
        self.error_count += 1
        s = self._format("ERROR", msg, line, col, filename)
        self.errors.append(s)
        print(s, file=sys.stderr)

    def report_warning(self, msg, line=0, col=0, filename=""):
        self.warning_count += 1
        s = self._format("WARNING", msg, line, col, filename)
        self.warnings.append(s)
        if self.verbose:
            print(s, file=sys.stderr)

    def has_errors(self) -> bool:
        return self.error_count > 0

    def print_summary(self):
        if self.error_count or self.warning_count:
            print(f"\nCompilation summary: "
                  f"{self.error_count} error(s), "
                  f"{self.warning_count} warning(s)")
