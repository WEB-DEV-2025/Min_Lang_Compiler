"""
Token Definitions for MinLang Compiler
======================================
This file defines THREE things:
  1. TokenType enum  — every possible category of token (keyword, operator, literal, etc.)
  2. Token dataclass — the actual token object that holds type + value + position
  3. Lookup tables   — dictionaries that map source-code strings to their TokenType

Think of this file as the "vocabulary" of the language.
The Lexer (in lexer.py) uses these definitions to classify characters it reads.
"""

# 'enum' module lets us create named constants (like TokenType.INT, TokenType.PLUS)
# 'auto()' automatically assigns a unique integer to each enum member
from enum import Enum, auto

# 'dataclass' is a Python decorator that auto-generates __init__, __repr__, etc.
# We use it to create the Token class with minimal boilerplate
from dataclasses import dataclass

# 'Any' means "this can be any Python type" — used for Token.value since
# a token's value could be an int (42), float (3.14), string ("hello"), bool, etc.
# 'Optional' means "this can be the given type OR None"
from typing import Any, Optional


# ---------------------------------------------------------------------------
# TokenType Enum
# ---------------------------------------------------------------------------
# This is the MOST IMPORTANT definition in the entire lexer.
# Every token the lexer produces will have one of these types.
# When the lexer sees 'int' in source code, it creates a token with type=TokenType.INT
# When it sees '<=', it creates a token with type=TokenType.LESS_EQUAL
# And so on for every possible thing that can appear in MinLang source code.
class TokenType(Enum):
    """Enumeration of all token types in MinLang"""

    # --- Language keywords ---
    # These are reserved words that have special meaning in MinLang.
    # A keyword cannot be used as a variable name.
    INT      = auto()   # The 'int' keyword — declares an integer variable
    FLOAT    = auto()   # The 'float' keyword — declares a floating-point variable
    BOOL     = auto()   # The 'bool' keyword — declares a boolean variable
    CHAR     = auto()   # The 'char' keyword — declares a character variable
    VOID     = auto()   # The 'void' keyword — function returns nothing
    IF       = auto()   # The 'if' keyword — starts a conditional branch
    ELSE     = auto()   # The 'else' keyword — alternative branch of an if
    WHILE    = auto()   # The 'while' keyword — starts a while-loop
    FOR      = auto()   # The 'for' keyword — starts a for-loop
    RETURN   = auto()   # The 'return' keyword — exits a function with a value
    CONST    = auto()   # The 'const' keyword — declares an immutable variable
    TRUE     = auto()   # The 'true' keyword — boolean literal true
    FALSE    = auto()   # The 'false' keyword — boolean literal false
    READ     = auto()   # The 'read' keyword — built-in function to read user input
    PRINT    = auto()   # The 'print' keyword — built-in function to print output

    # --- Identifiers and literals ---
    # These are NOT fixed strings — they are categories of tokens whose
    # actual value varies (e.g., any variable name is an IDENTIFIER).
    IDENTIFIER      = auto()   # A user-defined name like 'x', 'counter', 'myFunc'
    INTEGER_LITERAL = auto()   # A whole number like 42, 0, 100
    FLOAT_LITERAL   = auto()   # A decimal number like 3.14, 0.5
    CHAR_LITERAL    = auto()   # A single character in quotes like 'a', '\n'
    STRING_LITERAL  = auto()   # A string in double quotes like "hello world"

    # --- Arithmetic operators ---
    # These perform mathematical operations on numbers.
    PLUS     = auto()   # + addition operator
    MINUS    = auto()   # - subtraction operator (also unary negation: -x)
    MULTIPLY = auto()   # * multiplication operator
    DIVIDE   = auto()   # / division operator
    MODULO   = auto()   # % remainder/modulo operator

    # --- Relational operators ---
    # These compare two values and produce a boolean (true/false) result.
    LESS_THAN     = auto()   # < strictly less than
    GREATER_THAN  = auto()   # > strictly greater than
    LESS_EQUAL    = auto()   # <= less than or equal to (TWO characters!)
    GREATER_EQUAL = auto()   # >= greater than or equal to (TWO characters!)
    EQUAL         = auto()   # == equality check (TWO characters! different from =)
    NOT_EQUAL     = auto()   # != not equal to (TWO characters!)

    # --- Logical operators ---
    # These operate on boolean values (true/false).
    AND = auto()   # && logical AND — true only if BOTH sides are true
    OR  = auto()   # || logical OR  — true if EITHER side is true
    NOT = auto()   # !  logical NOT — flips true↔false (also part of !=)

    # --- Assignment ---
    ASSIGN = auto()   # = single equals sign — assigns a value to a variable

    # --- Delimiters ---
    # These are punctuation characters that structure the code.
    SEMICOLON     = auto()   # ; ends a statement
    COMMA         = auto()   # , separates items in a list (e.g., function parameters)
    LPAREN        = auto()   # ( left parenthesis — starts a group or function call
    RPAREN        = auto()   # ) right parenthesis — ends a group or function call
    LBRACE        = auto()   # { left curly brace — starts a block of code
    RBRACE        = auto()   # } right curly brace — ends a block of code
    LBRACKET      = auto()   # [ left square bracket (for arrays, future use)
    RBRACKET      = auto()   # ] right square bracket (for arrays, future use)

    # --- Special tokens ---
    EOF     = auto()   # End Of File — signals the lexer has finished reading
    NEWLINE = auto()   # Newline character (tracked but usually skipped)


# ---------------------------------------------------------------------------
# Token dataclass
# ---------------------------------------------------------------------------
# This is the actual object that the Lexer creates for each piece of source code.
# For example, when the lexer reads "int" it creates:
#   Token(type=TokenType.INT, value='int', line=1, column=1)
# When it reads "42" it creates:
#   Token(type=TokenType.INTEGER_LITERAL, value=42, line=1, column=5)
@dataclass
class Token:
    """
    Represents a single token extracted from source code.

    Attributes:
        type:   Which category this token belongs to (from TokenType enum above).
        value:  The actual content — could be a string ('int'), number (42),
                boolean (True), or None (for EOF).
        line:   Which line of the source file this token is on (starts at 1).
        column: Which column on that line this token starts at (starts at 1).
    """
    type: TokenType    # The category — e.g., TokenType.INT, TokenType.PLUS
    value: Any         # The actual value — e.g., 'int', 42, '+', 'x'
    line: int          # Line number in the source (1-indexed)
    column: int        # Column number in the source (1-indexed)

    def __repr__(self) -> str:
        # This is what gets printed when you do print(repr(token))
        # Example output: Token(INT, 'int', 1:1)
        return f"Token({self.type.name}, {repr(self.value)}, {self.line}:{self.column})"

    def __str__(self) -> str:
        # This is what gets printed when you do print(token)
        # Example output: <INT: 'int'> or <EOF> (no value for EOF)
        if self.value is not None:
            return f"<{self.type.name}: {repr(self.value)}>"
        return f"<{self.type.name}>"


# ---------------------------------------------------------------------------
# Lookup Tables
# ---------------------------------------------------------------------------
# These dictionaries are used by the Lexer for FAST classification.
# Instead of writing a huge if-elif chain, the lexer simply does:
#   KEYWORDS.get(text)  → returns the TokenType if text is a keyword, else None

# KEYWORDS maps reserved word strings → their TokenType.
# When the lexer reads a sequence of letters like "while", it checks this dict.
# If found, it's a keyword (TokenType.WHILE). If not, it's an IDENTIFIER.
KEYWORDS = {
    'int':    TokenType.INT,       # 'int'    → data type keyword
    'float':  TokenType.FLOAT,     # 'float'  → data type keyword
    'bool':   TokenType.BOOL,      # 'bool'   → data type keyword
    'char':   TokenType.CHAR,      # 'char'   → data type keyword
    'void':   TokenType.VOID,      # 'void'   → return type keyword
    'if':     TokenType.IF,        # 'if'     → conditional keyword
    'else':   TokenType.ELSE,      # 'else'   → conditional keyword
    'while':  TokenType.WHILE,     # 'while'  → loop keyword
    'for':    TokenType.FOR,       # 'for'    → loop keyword
    'return': TokenType.RETURN,    # 'return' → function exit keyword
    'const':  TokenType.CONST,     # 'const'  → immutable declaration keyword
    'true':   TokenType.TRUE,      # 'true'   → boolean literal
    'false':  TokenType.FALSE,     # 'false'  → boolean literal
    'read':   TokenType.READ,      # 'read'   → built-in I/O function
    'print':  TokenType.PRINT,     # 'print'  → built-in I/O function
}

# OPERATORS maps operator strings (1 or 2 characters) → their TokenType.
# The lexer tries TWO-character matches first (like '<=') before single-char.
OPERATORS = {
    '+':  TokenType.PLUS,           # addition
    '-':  TokenType.MINUS,          # subtraction / unary negative
    '*':  TokenType.MULTIPLY,       # multiplication
    '/':  TokenType.DIVIDE,         # division
    '%':  TokenType.MODULO,         # remainder
    '<':  TokenType.LESS_THAN,      # less than (1 char)
    '>':  TokenType.GREATER_THAN,   # greater than (1 char)
    '<=': TokenType.LESS_EQUAL,     # less or equal (2 chars)
    '>=': TokenType.GREATER_EQUAL,  # greater or equal (2 chars)
    '==': TokenType.EQUAL,          # equality (2 chars — NOT assignment!)
    '!=': TokenType.NOT_EQUAL,      # not equal (2 chars)
    '&&': TokenType.AND,            # logical AND (2 chars)
    '||': TokenType.OR,             # logical OR (2 chars)
    '!':  TokenType.NOT,            # logical NOT (1 char)
    '=':  TokenType.ASSIGN,         # assignment (1 char — NOT equality!)
}

# DELIMITERS maps single punctuation characters → their TokenType.
# These are always exactly one character, so no lookahead needed.
DELIMITERS = {
    ';': TokenType.SEMICOLON,    # statement terminator
    ',': TokenType.COMMA,        # parameter/argument separator
    '(': TokenType.LPAREN,       # open parenthesis
    ')': TokenType.RPAREN,       # close parenthesis
    '{': TokenType.LBRACE,       # open curly brace (block start)
    '}': TokenType.RBRACE,       # close curly brace (block end)
    '[': TokenType.LBRACKET,     # open square bracket (arrays)
    ']': TokenType.RBRACKET,     # close square bracket (arrays)
}


# ---------------------------------------------------------------------------
# Helper functions — convenience wrappers around the lookup tables
# ---------------------------------------------------------------------------

def is_keyword(text: str) -> bool:
    """Check if a string is a reserved keyword.
    Example: is_keyword('while') → True, is_keyword('myVar') → False"""
    return text in KEYWORDS

def get_keyword_type(text: str) -> Optional[TokenType]:
    """Get the TokenType for a keyword string, or None if not a keyword.
    Example: get_keyword_type('if') → TokenType.IF"""
    return KEYWORDS.get(text)

def is_operator_char(char: str) -> bool:
    """Check if a single character could be the START of an operator.
    Example: is_operator_char('<') → True (could be < or <=)"""
    return char in '+-*/%<>=!&|'

def is_delimiter(char: str) -> bool:
    """Check if a character is a delimiter like ; , ( ) { }
    Example: is_delimiter(';') → True"""
    return char in DELIMITERS
