"""
Symbol Table & Type System for MinLang Compiler

The symbol table manages:
  • Nested scopes (global → function → block → …)
  • Symbol definitions (variables, constants, parameters, functions)
  • Type compatibility checking via the TypeChecker utility class

Data flow:
  SemanticAnalyzer creates a SymbolTable, enters/exits scopes as it
  traverses the AST, and calls TypeChecker methods to validate operations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class SymbolKind(Enum):
    """What kind of thing a symbol represents."""
    VARIABLE  = "variable"
    CONSTANT  = "constant"
    FUNCTION  = "function"
    PARAMETER = "parameter"


class DataType(Enum):
    """
    MinLang data types plus a special ERROR sentinel for error recovery.

    The from_string() classmethod converts a source-level type name (like
    'int') into the corresponding enum member.
    """
    INT   = "int"
    FLOAT = "float"
    BOOL  = "bool"
    CHAR  = "char"
    VOID  = "void"
    ERROR = "error"

    @classmethod
    def from_string(cls, text: str) -> 'DataType':
        _map = {'int': cls.INT, 'float': cls.FLOAT, 'bool': cls.BOOL,
                'char': cls.CHAR, 'void': cls.VOID}
        return _map.get(text.lower(), cls.ERROR)

    def is_numeric(self) -> bool:
        return self in (DataType.INT, DataType.FLOAT)

    def is_compatible_with(self, other: 'DataType') -> bool:
        if self == other:
            return True
        if self.is_numeric() and other.is_numeric():
            return True
        return False


# ---------------------------------------------------------------------------
# Symbol
# ---------------------------------------------------------------------------
@dataclass
class Symbol:
    """
    One entry in the symbol table.

    Attributes:
        name:           identifier string
        kind:           VARIABLE / CONSTANT / FUNCTION / PARAMETER
        data_type:      DataType of the value (or return type for functions)
        scope_level:    nesting depth (0 = global)
        is_initialized: has the variable been assigned a value?
        parameters:     (functions only) list of parameter DataTypes
        return_type:    (functions only) DataType of the return value
        line, column:   source location of the declaration
    """
    name: str
    kind: SymbolKind
    data_type: DataType
    scope_level: int
    is_initialized: bool = False
    parameters: Optional[List[DataType]] = None
    return_type: Optional[DataType] = None
    line: int = 0
    column: int = 0

    def __repr__(self) -> str:
        if self.kind == SymbolKind.FUNCTION:
            params = ', '.join(p.value for p in (self.parameters or []))
            return f"Function {self.name}({params}) -> {self.return_type.value}"
        return f"{self.kind.value} {self.name}: {self.data_type.value}"


# ---------------------------------------------------------------------------
# Scope
# ---------------------------------------------------------------------------
class Scope:
    """
    A single lexical scope (global, function body, if-block, …).

    Each scope knows its nesting level, its parent scope, and the symbols
    declared directly in it.
    """

    def __init__(self, level: int, parent: Optional['Scope'] = None):
        self.level = level
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> bool:
        """Add *symbol* to this scope.  Returns False if already present."""
        if symbol.name in self.symbols:
            return False
        self.symbols[symbol.name] = symbol
        return True

    def lookup_local(self, name: str) -> Optional[Symbol]:
        """Search this scope only."""
        return self.symbols.get(name)

    def lookup(self, name: str) -> Optional[Symbol]:
        """Search this scope and all ancestors."""
        sym = self.symbols.get(name)
        if sym is not None:
            return sym
        if self.parent is not None:
            return self.parent.lookup(name)
        return None


# ---------------------------------------------------------------------------
# SymbolTable — manages a stack of Scope objects
# ---------------------------------------------------------------------------
class SymbolTable:
    """
    Manages nested scopes for the entire compilation.

    Usage pattern (driven by SemanticAnalyzer):
        table.enter_scope()       # entering a function / block
        table.define_symbol(…)    # declare variables
        table.lookup_symbol(…)    # resolve names
        table.exit_scope()        # leaving the scope
    """

    def __init__(self):
        self.global_scope = Scope(level=0)
        self.current_scope = self.global_scope
        self.scope_stack: List[Scope] = [self.global_scope]
        self._init_builtins()

    # -- Built-in symbols --------------------------------------------------

    def _init_builtins(self):
        """Register built-in functions ``read`` and ``print``."""
        for name in ('read', 'print'):
            self.global_scope.define(Symbol(
                name=name, kind=SymbolKind.FUNCTION, data_type=DataType.VOID,
                scope_level=0, is_initialized=True,
                parameters=[], return_type=DataType.VOID,
            ))

    # -- Scope management --------------------------------------------------

    def enter_scope(self):
        new = Scope(level=self.current_scope.level + 1,
                     parent=self.current_scope)
        self.scope_stack.append(new)
        self.current_scope = new

    def exit_scope(self):
        if len(self.scope_stack) <= 1:
            raise RuntimeError("Cannot exit global scope")
        self.scope_stack.pop()
        self.current_scope = self.scope_stack[-1]

    # -- Symbol operations -------------------------------------------------

    def define_symbol(self, name, kind, data_type, line=0, column=0,
                      parameters=None, return_type=None) -> bool:
        sym = Symbol(name=name, kind=kind, data_type=data_type,
                     scope_level=self.current_scope.level,
                     is_initialized=(kind == SymbolKind.FUNCTION),
                     parameters=parameters, return_type=return_type,
                     line=line, column=column)
        return self.current_scope.define(sym)

    def lookup_symbol(self, name: str) -> Optional[Symbol]:
        return self.current_scope.lookup(name)

    def lookup_local(self, name: str) -> Optional[Symbol]:
        return self.current_scope.lookup_local(name)

    def mark_initialized(self, name: str):
        sym = self.lookup_symbol(name)
        if sym:
            sym.is_initialized = True

    def get_all_symbols(self) -> List[Symbol]:
        """Return every symbol across all active scopes (for debugging)."""
        result = []
        for scope in self.scope_stack:
            result.extend(scope.symbols.values())
        return result

    def print_table(self):
        """Pretty-print the symbol table (debugging aid)."""
        print("\n=== SYMBOL TABLE ===")
        for scope in self.scope_stack:
            print(f"\n  Scope Level {scope.level}:")
            for sym in scope.symbols.values():
                mark = "✓" if sym.is_initialized else "✗"
                print(f"    [{mark}] {sym}")
        print("=" * 24 + "\n")


# ---------------------------------------------------------------------------
# TypeChecker — static helper for type-related queries
# ---------------------------------------------------------------------------
class TypeChecker:
    """Collection of static methods that answer type-compatibility questions."""

    @staticmethod
    def check_binary_operation(op: str, left: DataType,
                               right: DataType) -> Optional[DataType]:
        # Arithmetic
        if op in ('+', '-', '*', '/', '%'):
            if left.is_numeric() and right.is_numeric():
                if DataType.FLOAT in (left, right):
                    return DataType.FLOAT
                return DataType.INT
            return None
        # Relational
        if op in ('<', '>', '<=', '>='):
            if left.is_numeric() and right.is_numeric():
                return DataType.BOOL
            return None
        # Equality
        if op in ('==', '!='):
            if left.is_compatible_with(right):
                return DataType.BOOL
            return None
        # Logical
        if op in ('&&', '||'):
            if left == DataType.BOOL and right == DataType.BOOL:
                return DataType.BOOL
            return None
        return None

    @staticmethod
    def check_unary_operation(op: str, operand: DataType) -> Optional[DataType]:
        if op == '-':
            return operand if operand.is_numeric() else None
        if op == '!':
            return DataType.BOOL if operand == DataType.BOOL else None
        return None

    @staticmethod
    def check_assignment(var_type: DataType, val_type: DataType) -> bool:
        if var_type == val_type:
            return True
        if var_type.is_numeric() and val_type.is_numeric():
            return True
        return False

    @staticmethod
    def check_function_call(params: List[DataType],
                            args: List[DataType]) -> bool:
        if len(params) != len(args):
            return False
        return all(p.is_compatible_with(a) for p, a in zip(params, args))

    @staticmethod
    def get_literal_type(tag: str) -> DataType:
        return DataType.from_string(tag)
