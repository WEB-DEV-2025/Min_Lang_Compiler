"""Tests for the MinLang Lexer (Phase 1)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.lexer import Lexer, LexerError, TokenType


def test_simple_tokens():
    tokens = Lexer("int x = 42;").tokenize()
    types = [t.type for t in tokens]
    assert types == [
        TokenType.INT, TokenType.IDENTIFIER, TokenType.ASSIGN,
        TokenType.INTEGER_LITERAL, TokenType.SEMICOLON, TokenType.EOF,
    ], f"Got: {types}"
    print("  ✓ test_simple_tokens")


def test_operators():
    tokens = Lexer("a + b <= c && d != e").tokenize()
    ops = [t.type for t in tokens if t.type not in (TokenType.IDENTIFIER, TokenType.EOF)]
    assert ops == [
        TokenType.PLUS, TokenType.LESS_EQUAL, TokenType.AND, TokenType.NOT_EQUAL,
    ], f"Got: {ops}"
    print("  ✓ test_operators")


def test_string_literal():
    tokens = Lexer('"hello world"').tokenize()
    assert tokens[0].type == TokenType.STRING_LITERAL
    assert tokens[0].value == "hello world"
    print("  ✓ test_string_literal")


def test_comments_skipped():
    tokens = Lexer("// this is a comment\nint x;").tokenize()
    assert tokens[0].type == TokenType.INT
    print("  ✓ test_comments_skipped")


def test_multiline_comment():
    tokens = Lexer("/* skip\nall */int y;").tokenize()
    assert tokens[0].type == TokenType.INT
    print("  ✓ test_multiline_comment")


def test_float_literal():
    tokens = Lexer("3.14").tokenize()
    assert tokens[0].type == TokenType.FLOAT_LITERAL
    assert tokens[0].value == 3.14
    print("  ✓ test_float_literal")


def test_keywords():
    src = "if else while for return int float bool char void const true false read print"
    tokens = Lexer(src).tokenize()
    expected = [
        TokenType.IF, TokenType.ELSE, TokenType.WHILE, TokenType.FOR,
        TokenType.RETURN, TokenType.INT, TokenType.FLOAT, TokenType.BOOL,
        TokenType.CHAR, TokenType.VOID, TokenType.CONST, TokenType.TRUE,
        TokenType.FALSE, TokenType.READ, TokenType.PRINT, TokenType.EOF,
    ]
    got = [t.type for t in tokens]
    assert got == expected, f"Got: {got}"
    print("  ✓ test_keywords")


if __name__ == '__main__':
    print("Running Lexer tests …")
    test_simple_tokens()
    test_operators()
    test_string_literal()
    test_comments_skipped()
    test_multiline_comment()
    test_float_literal()
    test_keywords()
    print("All lexer tests passed! ✓\n")
