# MinLang Compiler

A complete educational compiler for the **MinLang** programming language, written in Python.  
MinLang is a small, C-like language designed to demonstrate all classical phases of compilation.

## What is MinLang?

MinLang supports:
- **Data types**: `int`, `float`, `bool`, `char`
- **Control flow**: `if`/`else`, `while`, `for`
- **Functions**: with parameters and return values
- **Operators**: arithmetic (`+`, `-`, `*`, `/`, `%`), relational (`<`, `>`, `<=`, `>=`, `==`, `!=`), logical (`&&`, `||`, `!`)
- **I/O**: `read()` and `print()` built-in functions
- **Constants**: `const` declarations
- **Comments**: single-line `//` and multi-line `/* */`

## Compiler Phases

| Phase | Module | Description | Status |
|-------|--------|-------------|--------|
| 1 | `src/lexer/` | **Lexical Analysis** — Converts source code into tokens | ✅ |
| 2 | `src/parser/` | **Syntax Analysis** — Builds an Abstract Syntax Tree (AST) | ✅ |
| 3 | `src/semantic/` | **Semantic Analysis** — Type checking, scope resolution, symbol table | ✅ |
| 4 | `src/codegen/` | **IR Generation** — Produces Three-Address Code (TAC) | ✅ |

## Quick Start

```bash
# Run the compiler on an example program (shows all phases)
python main.py examples/hello.ml

# Show all phases with verbose output
python main.py examples/factorial.ml --all --verbose

# Show only specific phases
python main.py examples/factorial.ml --tokens    # Phase 1: Token stream
python main.py examples/factorial.ml --ast        # Phase 2: AST
python main.py examples/factorial.ml --symbols    # Phase 3: Symbol table
python main.py examples/factorial.ml --tac        # Phase 4: TAC output

# Quiet mode — only show errors or success
python main.py examples/calculator.ml --quiet

# Run tests
python tests/test_lexer.py
python tests/test_parser.py
python tests/test_semantic.py
python tests/test_codegen.py
```

## Project Structure

```
Min_Lang/
├── main.py                  # Entry point — runs all 4 compiler phases
├── src/
│   ├── __init__.py
│   ├── lexer/               # Phase 1: Lexical Analysis
│   │   ├── __init__.py
│   │   ├── tokens.py        # TokenType enum, Token class, keyword/operator maps
│   │   └── lexer.py         # Lexer class — scans source into tokens
│   ├── parser/              # Phase 2: Syntax Analysis
│   │   ├── __init__.py
│   │   ├── ast_nodes.py     # AST node dataclass definitions
│   │   └── parser.py        # Recursive descent parser
│   ├── semantic/            # Phase 3: Semantic Analysis
│   │   ├── __init__.py
│   │   ├── symbol_table.py  # Symbol, Scope, SymbolTable, TypeChecker
│   │   └── analyzer.py      # SemanticAnalyzer — type & scope checking
│   ├── codegen/             # Phase 4: IR Code Generation
│   │   ├── __init__.py
│   │   ├── tac.py           # TAC opcodes, instructions, program container
│   │   └── generator.py     # IRGenerator — AST → Three-Address Code
│   └── utils/
│       ├── __init__.py
│       └── errors.py        # CompilerError, ErrorHandler
├── examples/                # Sample MinLang programs
│   ├── hello.ml
│   ├── factorial.ml
│   ├── fibonacci.ml
│   └── calculator.ml
└── tests/
    ├── __init__.py
    ├── test_lexer.py
    ├── test_parser.py
    ├── test_semantic.py
    └── test_codegen.py
```

## Example MinLang Program

```c
// Compute factorial recursively
int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main() {
    int num;
    int result;
    read(num);
    result = factorial(num);
    print(result);
    return 0;
}
```

## License

MIT License
