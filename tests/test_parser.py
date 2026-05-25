"""Tests for the MinLang Parser (Phase 2)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.lexer import Lexer
from src.parser import Parser
from src.parser.ast_nodes import *


def parse(src):
    return Parser(Lexer(src).tokenize()).parse()


def test_variable_declaration():
    ast = parse("int main() { int x = 5; return 0; }")
    func = ast.declarations[0]
    assert isinstance(func, FunctionDeclaration)
    var = func.body.statements[0]
    assert isinstance(var, VariableDeclaration)
    assert var.var_type == 'int'
    assert var.identifier == 'x'
    print("  ✓ test_variable_declaration")


def test_function_with_params():
    ast = parse("int add(int a, int b) { return a + b; }")
    func = ast.declarations[0]
    assert func.identifier == 'add'
    assert len(func.parameters) == 2
    assert func.parameters[0].param_type == 'int'
    assert func.parameters[1].identifier == 'b'
    print("  ✓ test_function_with_params")


def test_if_else():
    ast = parse("int main() { if (x > 0) { return 1; } else { return 0; } }")
    ifstmt = ast.declarations[0].body.statements[0]
    assert isinstance(ifstmt, IfStatement)
    assert ifstmt.else_branch is not None
    print("  ✓ test_if_else")


def test_while_loop():
    ast = parse("int main() { while (x > 0) { x = x - 1; } return 0; }")
    wh = ast.declarations[0].body.statements[0]
    assert isinstance(wh, WhileStatement)
    print("  ✓ test_while_loop")


def test_for_loop():
    ast = parse("int main() { for (i = 0; i < 10; i = i + 1) { print(i); } return 0; }")
    f = ast.declarations[0].body.statements[0]
    assert isinstance(f, ForStatement)
    print("  ✓ test_for_loop")


def test_binary_expression():
    ast = parse("int main() { int r = 2 + 3 * 4; return 0; }")
    var = ast.declarations[0].body.statements[0]
    # 2 + (3 * 4) due to precedence
    expr = var.initializer
    assert isinstance(expr, BinaryExpression)
    assert expr.operator == '+'
    assert isinstance(expr.right, BinaryExpression)
    assert expr.right.operator == '*'
    print("  ✓ test_binary_expression")


def test_function_call():
    ast = parse("int main() { int r = add(1, 2); return 0; }")
    var = ast.declarations[0].body.statements[0]
    call = var.initializer
    assert isinstance(call, CallExpression)
    assert call.identifier == 'add'
    assert len(call.arguments) == 2
    print("  ✓ test_function_call")


if __name__ == '__main__':
    print("Running Parser tests …")
    test_variable_declaration()
    test_function_with_params()
    test_if_else()
    test_while_loop()
    test_for_loop()
    test_binary_expression()
    test_function_call()
    print("All parser tests passed! ✓\n")
