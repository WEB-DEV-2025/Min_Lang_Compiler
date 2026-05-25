"""
Abstract Syntax Tree (AST) Node Definitions for MinLang
========================================================
This file defines the STRUCTURE of the parse tree.
Think of it as a blueprint — each class represents one type of
grammatical construct in MinLang.

WHAT IS AN AST?
  When the parser reads "int x = 5 + 3;", it doesn't just store it as
  a flat string. It builds a TREE structure like:
  
      VariableDeclaration (type='int', name='x')
          └── initializer: BinaryExpression (operator='+')
                  ├── left:  Literal (value=5)
                  └── right: Literal (value=3)

  This tree captures the MEANING and STRUCTURE of the code, not just
  the raw text. The semantic analyzer and code generator both walk this tree.

NODE HIERARCHY (what inherits from what):
    ASTNode (base)
    ├── Program              — the root, holds all top-level declarations
    ├── FunctionDeclaration  — a function definition
    ├── VariableDeclaration  — a variable or constant definition
    ├── ParameterDeclaration — one parameter in a function signature
    ├── Block                — { … } group of statements
    ├── IfStatement          — if / else
    ├── WhileStatement       — while loop
    ├── ForStatement         — for loop
    ├── ReturnStatement      — return [expr];
    ├── ExpressionStatement  — an expression used as a statement
    ├── PrintStatement       — print(expr);
    ├── ReadStatement        — read(identifier);
    ├── AssignmentExpression — x = expr
    ├── BinaryExpression     — expr op expr  (like a + b)
    ├── UnaryExpression      — op expr  (like -x or !flag)
    ├── CallExpression       — func(args)
    ├── Identifier           — a variable name reference
    └── Literal              — a raw value (42, 3.14, true, "hello")
"""

# dataclass: auto-generates __init__, __repr__, __eq__ for classes
from dataclasses import dataclass
# List: type hint for a list of things
# Optional: type hint meaning "this value can be None"
# Any: type hint meaning "can be any type" (used for child nodes)
from typing import List, Optional, Any
# Enum: for creating the NodeType constants
from enum import Enum


# ---------------------------------------------------------------------------
# NodeType enum — a unique tag for every kind of AST node
# ---------------------------------------------------------------------------
# Each AST node carries a node_type field so we can quickly identify
# what kind of node it is without using isinstance() checks.
class NodeType(Enum):
    PROGRAM        = "Program"                # Root node — entire file
    FUNCTION_DECL  = "FunctionDeclaration"     # Function definition
    VAR_DECL       = "VariableDeclaration"     # Variable/constant declaration
    PARAM_DECL     = "ParameterDeclaration"    # Function parameter
    BLOCK          = "Block"                   # { ... } block
    IF_STMT        = "IfStatement"             # if / else
    WHILE_STMT     = "WhileStatement"          # while loop
    FOR_STMT       = "ForStatement"            # for loop
    RETURN_STMT    = "ReturnStatement"         # return statement
    EXPR_STMT      = "ExpressionStatement"     # expression used as statement
    PRINT_STMT     = "PrintStatement"          # print(expr)
    READ_STMT      = "ReadStatement"           # read(var)
    ASSIGN_EXPR    = "AssignmentExpression"     # x = expr
    BINARY_EXPR    = "BinaryExpression"        # expr op expr
    UNARY_EXPR     = "UnaryExpression"         # op expr
    CALL_EXPR      = "CallExpression"          # func(args)
    IDENTIFIER     = "Identifier"             # Variable name
    LITERAL        = "Literal"                # Raw value (42, "hi", true)


# ---------------------------------------------------------------------------
# Base class — ALL AST nodes inherit from this
# ---------------------------------------------------------------------------
@dataclass
class ASTNode:
    """Base class for all AST nodes.
    Every node carries:
      - node_type: which kind of node it is (from NodeType enum)
      - line: the line number in source where this construct appears
      - column: the column number in source where it starts
    These are used for error messages ("Error at line 5, column 10")."""
    node_type: NodeType   # What kind of node (PROGRAM, IF_STMT, etc.)
    line: int             # Source line number (1-indexed)
    column: int           # Source column number (1-indexed)

    def __repr__(self) -> str:
        # When printed, just show the node type name (e.g., "Program", "IfStatement")
        return self.node_type.value


# ===========================================================================
# TOP-LEVEL NODES
# ===========================================================================

@dataclass
class Program(ASTNode):
    """Root node of the AST — represents the ENTIRE source file.
    Contains a list of all top-level declarations (functions and global variables).
    
    Example: A file with two functions would have:
        Program
        ├── FunctionDeclaration (factorial)
        └── FunctionDeclaration (main)
    """
    declarations: List[Any]   # List of FunctionDeclaration and/or VariableDeclaration nodes

    def __init__(self, declarations: List[Any], line: int = 0, column: int = 0):
        # Call parent __init__ to set node_type, line, column
        super().__init__(NodeType.PROGRAM, line, column)
        # Store the list of declarations
        self.declarations = declarations


# ===========================================================================
# DECLARATION NODES — define new names (variables, functions, parameters)
# ===========================================================================

@dataclass
class VariableDeclaration(ASTNode):
    """A variable or constant declaration.
    
    Represents:  int x = 5;       → var_type='int', identifier='x', initializer=Literal(5)
                 float pi;        → var_type='float', identifier='pi', initializer=None
                 const int MAX=10 → is_const=True

    Fields:
        var_type:    the type as a string ('int', 'float', 'bool', 'char')
        identifier:  the variable name
        initializer: the expression on the right side of '=' (or None if no initializer)
        is_const:    True if declared with 'const' keyword
    """
    var_type: str               # Data type string: 'int', 'float', 'bool', 'char'
    identifier: str             # Variable name: 'x', 'counter', etc.
    initializer: Optional[Any]  # Right-hand side expression, or None
    is_const: bool              # Was it declared with 'const'?

    def __init__(self, var_type, identifier, initializer=None, is_const=False,
                 line=0, column=0):
        super().__init__(NodeType.VAR_DECL, line, column)
        self.var_type = var_type
        self.identifier = identifier
        self.initializer = initializer
        self.is_const = is_const


@dataclass
class ParameterDeclaration(ASTNode):
    """One parameter in a function's signature.
    
    Example: In 'int add(int a, int b)', this represents 'int a' or 'int b'.
    
    Fields:
        param_type:  the type string ('int', 'float', etc.)
        identifier:  the parameter name ('a', 'b', 'n', etc.)
    """
    param_type: str    # Data type of the parameter
    identifier: str    # Name of the parameter

    def __init__(self, param_type, identifier, line=0, column=0):
        super().__init__(NodeType.PARAM_DECL, line, column)
        self.param_type = param_type
        self.identifier = identifier


@dataclass
class FunctionDeclaration(ASTNode):
    """A complete function definition.
    
    Example: int factorial(int n) { ... }
        → return_type = 'int'
        → identifier  = 'factorial'
        → parameters  = [ParameterDeclaration('int', 'n')]
        → body        = Block([...statements...])

    Fields:
        return_type: what type the function returns ('int', 'void', etc.)
        identifier:  the function name
        parameters:  list of ParameterDeclaration nodes
        body:        a Block node containing the function's statements
    """
    return_type: str                       # Return type string
    identifier: str                        # Function name
    parameters: List[ParameterDeclaration] # List of parameters
    body: 'Block'                          # The { ... } body

    def __init__(self, return_type, identifier, parameters, body,
                 line=0, column=0):
        super().__init__(NodeType.FUNCTION_DECL, line, column)
        self.return_type = return_type
        self.identifier = identifier
        self.parameters = parameters
        self.body = body


# ===========================================================================
# STATEMENT NODES — things that DO something (control flow, I/O, etc.)
# ===========================================================================

@dataclass
class Block(ASTNode):
    """A { ... } block containing a sequence of statements.
    Used as function bodies, if/else branches, loop bodies, etc.
    
    Example: { int x = 5; print(x); return 0; }
        → statements = [VariableDeclaration, PrintStatement, ReturnStatement]
    """
    statements: List[Any]   # List of statement nodes inside the block

    def __init__(self, statements, line=0, column=0):
        super().__init__(NodeType.BLOCK, line, column)
        self.statements = statements


@dataclass
class IfStatement(ASTNode):
    """An if/else conditional statement.
    
    Example: if (x > 0) { return 1; } else { return 0; }
        → condition   = BinaryExpression('>', Identifier('x'), Literal(0))
        → then_branch = Block([ReturnStatement(Literal(1))])
        → else_branch = Block([ReturnStatement(Literal(0))])
    
    Note: else_branch is None when there's no 'else' clause.
    """
    condition: Any                # The boolean expression inside ( )
    then_branch: Any              # What to execute if condition is true
    else_branch: Optional[Any]    # What to execute if false (None = no else)

    def __init__(self, condition, then_branch, else_branch=None, line=0, column=0):
        super().__init__(NodeType.IF_STMT, line, column)
        self.condition = condition
        self.then_branch = then_branch
        self.else_branch = else_branch


@dataclass
class WhileStatement(ASTNode):
    """A while loop.
    
    Example: while (i < 10) { i = i + 1; }
        → condition = BinaryExpression('<', Identifier('i'), Literal(10))
        → body      = Block([...])
    """
    condition: Any   # The boolean expression that controls the loop
    body: Any        # The loop body (usually a Block)

    def __init__(self, condition, body, line=0, column=0):
        super().__init__(NodeType.WHILE_STMT, line, column)
        self.condition = condition
        self.body = body


@dataclass
class ForStatement(ASTNode):
    """A for loop with three clauses.
    
    Example: for (i = 0; i < n; i = i + 1) { print(i); }
        → init      = AssignmentExpression('i', Literal(0))     # runs once before loop
        → condition = BinaryExpression('<', Identifier('i'), Identifier('n'))  # checked each iteration
        → increment = AssignmentExpression('i', BinaryExpression('+', ...))    # runs after each iteration
        → body      = Block([PrintStatement(...)])
    
    Note: init and increment can be None (e.g., for (; i<10; ) {...})
    """
    init: Optional[Any]       # Initialization clause (runs once before loop)
    condition: Any             # Continue-condition (checked before each iteration)
    increment: Optional[Any]   # Increment clause (runs after each iteration)
    body: Any                  # The loop body

    def __init__(self, init, condition, increment, body, line=0, column=0):
        super().__init__(NodeType.FOR_STMT, line, column)
        self.init = init
        self.condition = condition
        self.increment = increment
        self.body = body


@dataclass
class ReturnStatement(ASTNode):
    """A return statement that exits the current function.
    
    Examples: return 42;    → value = Literal(42)
              return x + 1; → value = BinaryExpression('+', Identifier('x'), Literal(1))
              return;       → value = None  (void function)
    """
    value: Optional[Any]   # The expression to return, or None for void return

    def __init__(self, value=None, line=0, column=0):
        super().__init__(NodeType.RETURN_STMT, line, column)
        self.value = value


@dataclass
class ExpressionStatement(ASTNode):
    """An expression used as a standalone statement.
    This wraps an expression (like an assignment or function call) that
    appears as a statement (followed by a semicolon).
    
    Example: x = 5;   → expression = AssignmentExpression('x', Literal(5))
             foo();   → expression = CallExpression('foo', [])
    """
    expression: Any   # The expression being used as a statement

    def __init__(self, expression, line=0, column=0):
        super().__init__(NodeType.EXPR_STMT, line, column)
        self.expression = expression


@dataclass
class PrintStatement(ASTNode):
    """Built-in print function call: print(expr);
    
    Example: print(42);      → expression = Literal(42)
             print(x + 1);   → expression = BinaryExpression('+', ...)
    """
    expression: Any   # The expression whose value will be printed

    def __init__(self, expression, line=0, column=0):
        super().__init__(NodeType.PRINT_STMT, line, column)
        self.expression = expression


@dataclass
class ReadStatement(ASTNode):
    """Built-in read function call: read(variable);
    Reads user input into the named variable.
    
    Example: read(num);  → identifier = 'num'
    Note: Unlike print, read takes a variable NAME, not an expression.
    """
    identifier: str   # The name of the variable to read into

    def __init__(self, identifier, line=0, column=0):
        super().__init__(NodeType.READ_STMT, line, column)
        self.identifier = identifier


# ===========================================================================
# EXPRESSION NODES — things that produce a VALUE
# ===========================================================================

@dataclass
class AssignmentExpression(ASTNode):
    """An assignment: variable = expression
    
    Example: x = 5      → identifier='x', value=Literal(5)
             result = factorial(n)
                → identifier='result', value=CallExpression('factorial', [Identifier('n')])
    """
    identifier: str   # The variable name being assigned to
    value: Any        # The expression whose result is stored in the variable

    def __init__(self, identifier, value, line=0, column=0):
        super().__init__(NodeType.ASSIGN_EXPR, line, column)
        self.identifier = identifier
        self.value = value


@dataclass
class BinaryExpression(ASTNode):
    """An expression with TWO operands and one operator in between.
    
    Example: a + b   → operator='+', left=Identifier('a'), right=Identifier('b')
             x <= 10 → operator='<=', left=Identifier('x'), right=Literal(10)
             n * factorial(n - 1) → operator='*', left=Identifier('n'),
                                     right=CallExpression(...)
    
    The parser ensures correct operator precedence by how it builds these:
    '2 + 3 * 4' becomes BinaryExpression('+', Literal(2), BinaryExpression('*', Literal(3), Literal(4)))
    Not BinaryExpression('*', BinaryExpression('+', ...), ...)
    """
    operator: str   # The operator string: '+', '-', '*', '/', '<', '<=', '==', '&&', etc.
    left: Any       # Left-hand operand (any expression node)
    right: Any      # Right-hand operand (any expression node)

    def __init__(self, operator, left, right, line=0, column=0):
        super().__init__(NodeType.BINARY_EXPR, line, column)
        self.operator = operator
        self.left = left
        self.right = right


@dataclass
class UnaryExpression(ASTNode):
    """An expression with ONE operand and a prefix operator.
    
    Example: -x    → operator='-', operand=Identifier('x')   (negation)
             !flag → operator='!', operand=Identifier('flag') (logical NOT)
    """
    operator: str   # The prefix operator: '-' (negate) or '!' (logical NOT)
    operand: Any    # The expression being operated on

    def __init__(self, operator, operand, line=0, column=0):
        super().__init__(NodeType.UNARY_EXPR, line, column)
        self.operator = operator
        self.operand = operand


@dataclass
class CallExpression(ASTNode):
    """A function call expression.
    
    Example: add(1, 2)      → identifier='add', arguments=[Literal(1), Literal(2)]
             factorial(n-1)  → identifier='factorial',
                               arguments=[BinaryExpression('-', Identifier('n'), Literal(1))]
    """
    identifier: str     # The function name being called
    arguments: List[Any]  # List of argument expression nodes

    def __init__(self, identifier, arguments, line=0, column=0):
        super().__init__(NodeType.CALL_EXPR, line, column)
        self.identifier = identifier
        self.arguments = arguments


@dataclass
class Identifier(ASTNode):
    """A reference to a named variable (when used in an expression).
    
    Example: In 'x + 1', the 'x' is an Identifier node with name='x'.
    Note: This is for USING a variable, not DECLARING it.
    Declaration uses VariableDeclaration; usage uses Identifier.
    """
    name: str   # The variable name being referenced

    def __init__(self, name, line=0, column=0):
        super().__init__(NodeType.IDENTIFIER, line, column)
        self.name = name


@dataclass
class Literal(ASTNode):
    """A raw constant value written directly in the source code.
    
    Examples:
        42          → value=42,    literal_type='int'
        3.14        → value=3.14,  literal_type='float'
        true        → value=True,  literal_type='bool'
        'a'         → value='a',   literal_type='char'
        "hello"     → value='hello', literal_type='string'
    
    Fields:
        value:        the actual Python value (int, float, bool, or str)
        literal_type: a string tag describing what kind of literal ('int', 'float', etc.)
    """
    value: Any          # The actual value: 42, 3.14, True, 'a', "hello"
    literal_type: str   # What kind: 'int', 'float', 'bool', 'char', 'string'

    def __init__(self, value, literal_type, line=0, column=0):
        super().__init__(NodeType.LITERAL, line, column)
        self.value = value
        self.literal_type = literal_type
