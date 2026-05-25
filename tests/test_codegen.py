"""Tests for the MinLang IR Generator (Phase 4 — Code Generation)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.lexer import Lexer
from src.parser import Parser
from src.semantic import SemanticAnalyzer
from src.codegen import IRGenerator, TACOpcode


def compile_to_tac(src):
    """Helper: run phases 1-4 and return the TACProgram."""
    tokens = Lexer(src).tokenize()
    ast = Parser(tokens).parse()
    sa = SemanticAnalyzer()
    ok = sa.analyze(ast)
    assert ok, f"Semantic errors: {sa.errors}"
    gen = IRGenerator(sa.symbol_table)
    tac = gen.generate(ast)
    return tac


def opcodes(tac):
    """Return list of opcode enums from a TACProgram."""
    return [i.opcode for i in tac.instructions]


# =========================================================================
# Tests
# =========================================================================

def test_simple_assignment():
    tac = compile_to_tac("int main() { int x = 5; return 0; }")
    ops = opcodes(tac)
    assert TACOpcode.BEGIN_FUNC in ops
    assert TACOpcode.ASSIGN in ops
    assert TACOpcode.RETURN in ops
    assert TACOpcode.END_FUNC in ops
    print("  ✓ test_simple_assignment")


def test_arithmetic_expression():
    tac = compile_to_tac("int main() { int a = 2 + 3 * 4; return 0; }")
    ops = opcodes(tac)
    assert TACOpcode.MUL in ops, "Expected MUL for 3*4"
    assert TACOpcode.ADD in ops, "Expected ADD for 2+result"
    print("  ✓ test_arithmetic_expression")


def test_if_else_generates_jumps():
    src = """
    int main() {
        int x = 10;
        if (x > 5) {
            print(1);
        } else {
            print(0);
        }
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    assert TACOpcode.GT in ops or TACOpcode.IF_FALSE in ops
    assert TACOpcode.IF_FALSE in ops, "Expected conditional jump"
    assert TACOpcode.GOTO in ops, "Expected unconditional jump for else branch"
    assert TACOpcode.LABEL in ops, "Expected labels for branches"
    print("  ✓ test_if_else_generates_jumps")


def test_while_loop():
    src = """
    int main() {
        int i = 0;
        while (i < 10) {
            i = i + 1;
        }
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    assert TACOpcode.LABEL in ops
    assert TACOpcode.IF_FALSE in ops
    assert TACOpcode.GOTO in ops
    assert TACOpcode.LT in ops
    print("  ✓ test_while_loop")


def test_for_loop():
    src = """
    int main() {
        int sum = 0;
        for (int i = 0; i < 5; i = i + 1) {
            sum = sum + i;
        }
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    assert TACOpcode.LABEL in ops
    assert TACOpcode.IF_FALSE in ops
    assert TACOpcode.GOTO in ops
    print("  ✓ test_for_loop")


def test_function_call():
    src = """
    int add(int a, int b) { return a + b; }
    int main() {
        int result = add(3, 4);
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    assert TACOpcode.PARAM in ops, "Expected PARAM instructions"
    assert TACOpcode.CALL in ops, "Expected CALL instruction"
    # Should have two BEGIN_FUNC (add + main)
    assert ops.count(TACOpcode.BEGIN_FUNC) == 2
    print("  ✓ test_function_call")


def test_print_read():
    src = """
    int main() {
        int x;
        read(x);
        print(x);
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    assert TACOpcode.READ in ops, "Expected READ instruction"
    assert TACOpcode.PRINT in ops, "Expected PRINT instruction"
    print("  ✓ test_print_read")


def test_temp_variables_allocated():
    tac = compile_to_tac("int main() { int x = 1 + 2 + 3; return 0; }")
    assert tac.temp_count >= 2, f"Expected ≥2 temps, got {tac.temp_count}"
    print("  ✓ test_temp_variables_allocated")


def test_nested_if():
    src = """
    int main() {
        int x = 10;
        if (x > 5) {
            if (x > 8) {
                print(1);
            }
        }
        return 0;
    }
    """
    tac = compile_to_tac(src)
    ops = opcodes(tac)
    # Should have at least 2 IF_FALSE for nested ifs
    assert ops.count(TACOpcode.IF_FALSE) >= 2
    print("  ✓ test_nested_if")


def test_tac_string_representation():
    """Ensure TAC instructions produce readable string output."""
    tac = compile_to_tac("int main() { int x = 5; return 0; }")
    output = str(tac)
    assert "begin_func main" in output
    assert "end_func main" in output
    print("  ✓ test_tac_string_representation")


if __name__ == '__main__':
    print("Running Code Generator tests …")
    test_simple_assignment()
    test_arithmetic_expression()
    test_if_else_generates_jumps()
    test_while_loop()
    test_for_loop()
    test_function_call()
    test_print_read()
    test_temp_variables_allocated()
    test_nested_if()
    test_tac_string_representation()
    print("All code generator tests passed! ✓\n")
