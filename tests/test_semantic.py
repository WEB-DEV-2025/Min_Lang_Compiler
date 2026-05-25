"""Tests for the MinLang Semantic Analyzer (Phase 3)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.lexer import Lexer
from src.parser import Parser
from src.semantic import SemanticAnalyzer


def analyze(src):
    tokens = Lexer(src).tokenize()
    ast = Parser(tokens).parse()
    sa = SemanticAnalyzer()
    ok = sa.analyze(ast)
    return ok, sa.errors


def test_valid_program():
    ok, errs = analyze("int main() { int x = 5; return 0; }")
    assert ok, f"Expected success, got errors: {errs}"
    print("  ✓ test_valid_program")


def test_missing_main():
    ok, errs = analyze("int foo() { return 0; }")
    assert not ok
    assert any("main" in e.message for e in errs)
    print("  ✓ test_missing_main")


def test_undefined_variable():
    ok, errs = analyze("int main() { x = 5; return 0; }")
    assert not ok
    assert any("Undefined" in e.message for e in errs)
    print("  ✓ test_undefined_variable")


def test_type_mismatch():
    ok, errs = analyze("int main() { bool b = 42; return 0; }")
    assert not ok
    assert any("Cannot assign" in e.message for e in errs)
    print("  ✓ test_type_mismatch")


def test_duplicate_variable():
    ok, errs = analyze("int main() { int x = 1; int x = 2; return 0; }")
    assert not ok
    assert any("already defined" in e.message for e in errs)
    print("  ✓ test_duplicate_variable")


def test_function_call_check():
    src = """
    int add(int a, int b) { return a + b; }
    int main() { int r = add(1, 2); return 0; }
    """
    ok, errs = analyze(src)
    assert ok, f"Expected success, got errors: {errs}"
    print("  ✓ test_function_call_check")


def test_wrong_arg_count():
    src = """
    int add(int a, int b) { return a + b; }
    int main() { int r = add(1); return 0; }
    """
    ok, errs = analyze(src)
    assert not ok
    print("  ✓ test_wrong_arg_count")


if __name__ == '__main__':
    print("Running Semantic Analyzer tests …")
    test_valid_program()
    test_missing_main()
    test_undefined_variable()
    test_type_mismatch()
    test_duplicate_variable()
    test_function_call_check()
    test_wrong_arg_count()
    print("All semantic tests passed! ✓\n")
