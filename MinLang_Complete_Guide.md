# MinLang Compiler — Complete Project Guide

## 📌 What is This Project?

**MinLang** is a custom programming language and **compiler** built entirely in Python. It demonstrates the **four classical phases** of compilation taught in Compiler Design courses:

| Phase | What it Does | Module |
|-------|-------------|--------|
| **1. Lexical Analysis** | Breaks source code into tokens | `src/lexer/` |
| **2. Syntax Analysis** | Builds an Abstract Syntax Tree (AST) | `src/parser/` |
| **3. Semantic Analysis** | Type checking, scope resolution | `src/semantic/` |
| **4. Code Generation** | Produces Three-Address Code (TAC) | `src/codegen/` |

---

## 🏗️ Architecture Overview

```mermaid
flowchart LR
    A["Source Code\n(.ml file)"] --> B["Phase 1\nLexer"]
    B --> C["Token Stream"]
    C --> D["Phase 2\nParser"]
    D --> E["AST"]
    E --> F["Phase 3\nSemantic\nAnalyzer"]
    F --> G["Symbol Table\n+ Validated AST"]
    G --> H["Phase 4\nIR Generator"]
    H --> I["Three-Address\nCode (TAC)"]
```

---

## 📂 File-by-File Explanation

### `main.py` — The Entry Point
**Purpose:** Wires all 4 phases together into a command-line tool.

**What happens:**
1. Reads the `.ml` source file from disk
2. Calls `Lexer(source).tokenize()` → gets token list
3. Calls `Parser(tokens).parse()` → gets AST
4. Calls `SemanticAnalyzer().analyze(ast)` → validates types & scopes
5. Calls `IRGenerator(symbol_table).generate(ast)` → produces TAC
6. Reports success or errors at each phase

**Key CLI flags:** `--tokens`, `--ast`, `--symbols`, `--tac`, `--all`, `--verbose`

---

### Phase 1: Lexical Analysis (`src/lexer/`)

#### `src/lexer/tokens.py` — Token Definitions
**Purpose:** Defines *what* the lexer can produce.

- **`TokenType` enum** — Lists every possible token category (keywords like `INT`, `IF`; operators like `PLUS`, `LESS_EQUAL`; literals like `INTEGER_LITERAL`; delimiters like `LPAREN`, `SEMICOLON`).
- **`Token` dataclass** — Holds four fields: `type`, `value`, `line`, `column`.
- **Lookup tables** — `KEYWORDS` dict maps strings like `'if'` → `TokenType.IF`; `OPERATORS` maps `'<='` → `TokenType.LESS_EQUAL`; `DELIMITERS` maps `'('` → `TokenType.LPAREN`.
- **Helper functions** — `is_keyword()`, `get_keyword_type()`, `is_operator_char()`, `is_delimiter()`.

#### `src/lexer/lexer.py` — The Lexer (Scanner)
**Purpose:** Scans source code character-by-character and produces a list of `Token` objects.

**How it works:**
1. Maintains a `position` cursor, `line` / `column` counters, and `current_char`.
2. The main loop (`get_next_token()`) checks what `current_char` is:
   - **Whitespace / newline** → skip
   - **`//` or `/*`** → skip comment
   - **Digit** → call `read_number()` (handles integers and floats)
   - **Letter / `_`** → call `read_identifier()` (checks if it's a keyword)
   - **`"`** → call `read_string()` (handles escape sequences like `\n`)
   - **`'`** → call `read_char()` (single character literal)
   - **Operator char** → call `read_operator()` (tries two-char operators like `<=` first)
   - **Delimiter** → emit directly
   - **Anything else** → raise `LexerError`
3. `tokenize()` calls `get_next_token()` in a loop until EOF, returns the full list.

> [!IMPORTANT]
> **Key concept:** The lexer uses a technique called **lookahead** (`peek()` method) to distinguish between `<` and `<=`, or `=` and `==`, by checking the *next* character without consuming it.

---

### Phase 2: Syntax Analysis (`src/parser/`)

#### `src/parser/ast_nodes.py` — AST Node Definitions
**Purpose:** Defines the tree structure that represents the program's grammar.

Every node is a `@dataclass` inheriting from `ASTNode` (which carries `node_type`, `line`, `column`).

| Node | Represents | Key Fields |
|------|-----------|------------|
| `Program` | Entire file | `declarations` |
| `FunctionDeclaration` | `int foo(int x) { … }` | `return_type`, `identifier`, `parameters`, `body` |
| `VariableDeclaration` | `int x = 5;` | `var_type`, `identifier`, `initializer`, `is_const` |
| `ParameterDeclaration` | `int n` in signatures | `param_type`, `identifier` |
| `Block` | `{ … }` | `statements` |
| `IfStatement` | `if / else` | `condition`, `then_branch`, `else_branch` |
| `WhileStatement` | `while` loop | `condition`, `body` |
| `ForStatement` | `for` loop | `init`, `condition`, `increment`, `body` |
| `ReturnStatement` | `return expr;` | `value` |
| `ExpressionStatement` | expression as statement | `expression` |
| `PrintStatement` | `print(expr);` | `expression` |
| `ReadStatement` | `read(var);` | `identifier` |
| `BinaryExpression` | `a + b` | `operator`, `left`, `right` |
| `UnaryExpression` | `-x` or `!flag` | `operator`, `operand` |
| `AssignmentExpression` | `x = 5` | `identifier`, `value` |
| `CallExpression` | `func(args)` | `identifier`, `arguments` |
| `Identifier` | variable name | `name` |
| `Literal` | `42`, `3.14`, `true` | `value`, `literal_type` |

#### `src/parser/parser.py` — The Recursive Descent Parser
**Purpose:** Reads the token stream and constructs the AST.

**Technique: Recursive Descent Parsing** — Each grammar rule becomes a method:
- `parse()` → `parse_declaration()` → `_parse_function()` or `_parse_var_decl()`
- Statements: `_parse_if()`, `_parse_while()`, `_parse_for()`, `_parse_return()`

**Operator Precedence** is handled by having separate methods for each level:
```
_parse_assignment         (lowest — right-associative)
  └── _parse_logical_or   ( || )
       └── _parse_logical_and  ( && )
            └── _parse_equality  ( == != )
                 └── _parse_relational  ( < > <= >= )
                      └── _parse_additive  ( + - )
                           └── _parse_multiplicative  ( * / % )
                                └── _parse_unary  ( - ! )
                                     └── _parse_postfix  ( function calls )
                                          └── _parse_primary  (literals, identifiers, parenthesized)
```

> [!TIP]
> **Why this works:** Each method calls the *next higher precedence* method. `_parse_additive` calls `_parse_multiplicative`, so `2 + 3 * 4` correctly becomes `2 + (3 * 4)` because `*` binds tighter.

**Key helper methods:**
- `advance()` — consume current token, return it
- `expect(type)` — assert current token matches, consume it, else error
- `match(*types)` — check if current token is any of the given types (no consume)

---

### Phase 3: Semantic Analysis (`src/semantic/`)

#### `src/semantic/symbol_table.py` — Symbol Table & Type Checker
**Purpose:** Manages program symbols (variables, functions) with proper scoping.

**Key classes:**

1. **`DataType` enum** — `INT`, `FLOAT`, `BOOL`, `CHAR`, `VOID`, `ERROR`
   - `from_string("int")` → `DataType.INT`
   - `is_numeric()` → True for INT and FLOAT
   - `is_compatible_with()` → allows int↔float compatibility

2. **`Symbol` dataclass** — One entry: `name`, `kind`, `data_type`, `scope_level`, `is_initialized`, plus function metadata (`parameters`, `return_type`).

3. **`Scope` class** — One lexical scope with a dict of symbols and a `parent` pointer.
   - `lookup_local()` — search this scope only
   - `lookup()` — search this scope + all ancestors (scope chain)

4. **`SymbolTable` class** — Stack of `Scope` objects.
   - `enter_scope()` / `exit_scope()` — push / pop scopes
   - `define_symbol()` — add a new symbol
   - `lookup_symbol()` — find a symbol walking up the scope chain
   - Pre-registers built-in functions `read` and `print`

5. **`TypeChecker` class** — Static methods for validation:
   - `check_binary_operation('+', INT, FLOAT)` → `FLOAT`
   - `check_assignment(INT, FLOAT)` → `True` (numeric compatibility)
   - `check_function_call(params, args)` → validates count + types

#### `src/semantic/analyzer.py` — The Semantic Analyzer
**Purpose:** Walks the AST and enforces all semantic rules.

**Rules enforced:**
1. A `main` function returning `int` must exist
2. Variables must be declared before use
3. No duplicate declarations in the same scope
4. Types must be compatible in assignments, operations, and returns
5. Constants must be initialized and cannot be reassigned
6. Function calls must match the declared signature (arg count + types)
7. Control-flow conditions must be boolean

**Non-fatal error collection:** Errors are appended to a list rather than throwing immediately, so the analyzer can report *all* errors in one pass.

---

### Phase 4: Code Generation (`src/codegen/`)

#### `src/codegen/tac.py` — TAC Data Structures
**Purpose:** Defines the intermediate representation.

- **`TACOpcode` enum** — All IR operations: `ADD`, `SUB`, `MUL`, `DIV`, `LT`, `EQ`, `GOTO`, `IF_FALSE`, `CALL`, `RETURN`, `PRINT`, `READ`, `BEGIN_FUNC`, `END_FUNC`, etc.
- **`TACInstruction` dataclass** — One instruction: `opcode`, `result`, `arg1`, `arg2`. Has a `__str__` method for pretty-printing.
- **`TACProgram` class** — Holds the instruction list + counters for temps (`t0`, `t1`, …) and labels (`L0`, `L1`, …). Provides `emit_*()` convenience methods.

#### `src/codegen/generator.py` — The IR Generator
**Purpose:** Translates the AST into a flat list of TAC instructions.

**Key translations:**

| AST construct | TAC output |
|---------------|-----------|
| `x = a + b` | `t0 = a + b` → `x = t0` |
| `if (cond) { A } else { B }` | `iffalse cond goto else0` → A → `goto endif1` → `else0:` → B → `endif1:` |
| `while (cond) { body }` | `while_start0:` → cond → `iffalse goto while_end1` → body → `goto while_start0` → `while_end1:` |
| `factorial(n-1)` | `t0 = n - 1` → `param t0` → `t1 = call factorial, 1` |
| `return x` | `return x` |

---

### Utilities (`src/utils/`)

#### `src/utils/errors.py`
- **`CompilerError`** — Base exception with filename:line:column formatting
- **`ErrorHandler`** — Collects errors/warnings, prints to stderr, tracks counts

---

### Tests (`tests/`)

| File | What it tests |
|------|--------------|
| `test_lexer.py` | Token generation, operators, strings, comments, keywords |
| `test_parser.py` | Variable declarations, functions, if/else, loops, precedence |
| `test_semantic.py` | Valid programs, missing main, undefined vars, type mismatches |

---

## 🎓 Viva Preparation Guide

### Files You MUST Study (Priority Order)

1. **`src/lexer/tokens.py`** — Understand TokenType and lookup tables
2. **`src/lexer/lexer.py`** — Understand the scanning loop and `peek()`
3. **`src/parser/ast_nodes.py`** — Know every node type and what it represents
4. **`src/parser/parser.py`** — Understand recursive descent and operator precedence
5. **`src/semantic/symbol_table.py`** — Understand scopes, symbols, and type checking
6. **`src/semantic/analyzer.py`** — Know the validation rules
7. **`src/codegen/tac.py`** — Understand TAC format and opcodes
8. **`src/codegen/generator.py`** — Know how AST maps to TAC
9. **`main.py`** — Understand how all phases connect

### Expected Viva Questions & Answers

#### Q1: What are the phases of your compiler?
> Our compiler has 4 phases: (1) Lexical Analysis — converts source code into tokens, (2) Syntax Analysis — builds an AST using recursive descent parsing, (3) Semantic Analysis — type checking, scope resolution, and symbol table construction, (4) Code Generation — produces Three-Address Code (TAC) as intermediate representation.

#### Q2: What is a token? Give examples.
> A token is the smallest meaningful unit of source code. For example, `int` becomes `Token(INT, 'int', 1:1)`, `42` becomes `Token(INTEGER_LITERAL, 42, 1:5)`, `<=` becomes `Token(LESS_EQUAL, '<=', 1:8)`.

#### Q3: How does your lexer handle two-character operators like `<=`?
> The lexer uses a **lookahead** technique. When it sees `<`, it peeks at the next character. If it's `=`, it consumes both and emits `LESS_EQUAL`. Otherwise it emits just `LESS_THAN`. This is implemented in the `read_operator()` method.

#### Q4: What is recursive descent parsing?
> It's a top-down parsing technique where each grammar rule is implemented as a function. The parser starts from the top rule (`parse()`) and recursively calls sub-rules. For example, `parse_declaration()` calls `_parse_function()` or `_parse_var_decl()` based on what token it sees next.

#### Q5: How do you handle operator precedence?
> We use **precedence climbing** — each precedence level has its own method. `_parse_additive()` handles `+` and `-` and calls `_parse_multiplicative()` for its operands. Since `*` is handled at a deeper level, it binds tighter. So `2 + 3 * 4` correctly parses as `2 + (3 * 4)`.

#### Q6: What is a symbol table?
> A symbol table is a data structure that maps identifiers (variable/function names) to their attributes (type, scope level, initialization status). Our implementation uses a **stack of scopes** — when entering a function or block, we push a new scope; when leaving, we pop it. Name lookup walks up the scope chain.

#### Q7: What semantic checks do you perform?
> We check: (1) variables declared before use, (2) no duplicates in the same scope, (3) type compatibility in assignments and operations, (4) function call argument count and types match, (5) return types match the function signature, (6) constants are initialized and not reassigned, (7) a `main` function exists.

#### Q8: What is Three-Address Code (TAC)?
> TAC is an intermediate representation where each instruction has at most 3 operands: `result = arg1 op arg2`. For example, `a + b * c` becomes:  
> ```
> t0 = b * c
> t1 = a + t0
> ```
> Temporaries (`t0`, `t1`, …) hold intermediate results.

#### Q9: How do you handle if-else in TAC?
> We use conditional jumps and labels:
> ```
> iffalse condition goto else_label
>   [then-branch code]
>   goto end_label
> else_label:
>   [else-branch code]
> end_label:
> ```

#### Q10: How does scope resolution work?
> When looking up a variable, we start at the current (innermost) scope. If not found, we check the parent scope, then its parent, all the way up to global scope. This is the **scope chain** pattern. It's implemented by each `Scope` object having a `parent` pointer.

#### Q11: What design pattern does the semantic analyzer use?
> It uses the **Visitor pattern** — it traverses the AST by dispatching to type-specific visit methods (`_visit_function_decl`, `_visit_binary`, etc.). Each method processes the node and recursively visits children.

#### Q12: What happens if there's a type error?
> The semantic analyzer doesn't crash immediately. It records the error in a list and continues analyzing, so it can report **all** errors in a single pass. This is called **error recovery**. The compilation only stops after Phase 3 if errors were found.

---

## 🚀 Running the Project

```bash
# Full compilation with all output
python main.py examples/factorial.ml --all

# Just check for errors
python main.py examples/hello.ml

# See only the TAC output
python main.py examples/calculator.ml --tac --verbose

# Run tests
python tests/test_lexer.py
python tests/test_parser.py
python tests/test_semantic.py
```
