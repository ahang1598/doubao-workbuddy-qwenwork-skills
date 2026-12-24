# MISRA-C:2012 Key Rules Reference

## Mandatory Rules (Must Never Be Violated)

| Rule | Description | Common Violation |
|------|-------------|-----------------|
| 1.3 | No undefined or critical unspecified behavior | Signed integer overflow, null pointer dereference |
| 2.1 | No unreachable code | Dead branches after return/break |
| 2.2 | No dead code (code with no effect) | Unused assignments, statements with no side effect |
| 9.1 | Variables must have a value before being read | Uninitialized local variables |
| 12.5 | sizeof shall not have operand with side effect | sizeof(x++) |
| 21.13-21.21 | Standard library usage constraints | Various ctype.h, stdlib.h misuse |

## Required Rules (Most Commonly Violated)

### Type Safety (Rules 10.x) - #1 Source of Violations
| Rule | Description | Example |
|------|-------------|---------|
| 10.1 | No implicit conversion of operand to different essential type | int32_t x = u16_val + u8_val; |
| 10.3 | No implicit narrowing conversions in assignments | uint8_t x = uint16_val; |
| 10.4 | Both operands same essential type category | if (signed_val < unsigned_val) |
| 10.5 | No inappropriate cast of composite expression | (uint8_t)(a + b) where a,b are uint16_t |
| 10.6 | Composite expression assigned to wider type | uint32_t x = u16_a * u16_b; |
| 10.7 | Composite expression with narrower operand | u32 = u32 + u16; (u16 should be cast) |
| 10.8 | Composite expression cast to different category | (float)(int_a / int_b) |

### Pointer Rules (Rules 11.x)
| Rule | Description |
|------|-------------|
| 11.1 | No conversion between pointer to function and other type |
| 11.2 | No conversion between pointer to incomplete and other type |
| 11.3 | No cast between pointer to object and different object type |
| 11.4 | No conversion between pointer to object and integer |
| 11.5 | No conversion from pointer to void to pointer to object |
| 11.6 | No cast between pointer to void and arithmetic type |
| 11.8 | No cast that removes const/volatile qualification |
| 11.9 | NULL macro shall be the only null pointer constant |

### Control Flow (Rules 14.x-16.x)
| Rule | Description |
|------|-------------|
| 14.3 | Controlling expressions shall not be invariant |
| 15.1 | goto shall not be used (or restricted use) |
| 15.5 | Function should have single point of exit (Advisory) |
| 15.6 | Loop/selection body shall be compound statement |
| 15.7 | All if...else if chains terminated with else |
| 16.1 | Switch shall be well-formed |
| 16.2 | Switch shall have every case terminated with break |
| 16.3 | Unconditional break at end of every switch clause |
| 16.4 | Switch must have default case |
| 16.6 | Switch shall have at least two clauses |

### Functions (Rules 17.x)
| Rule | Description |
|------|-------------|
| 17.1 | No stdarg.h usage |
| 17.2 | No recursive functions |
| 17.3 | No implicit function declarations |
| 17.7 | Return value of non-void functions shall be used |

### Preprocessor (Rules 20.x)
| Rule | Description |
|------|-------------|
| 20.1 | #include preceded only by preprocessor directives or comments |
| 20.2 | No ' or \ or /* or // in header file names |
| 20.3 | #include shall use <> or "" |
| 20.4 | No macro defined with same name as keyword |
| 20.5 | #undef should not be used |
| 20.7 | Macro parameters shall be enclosed in parentheses |

### Declarations (Rules 8.x)
| Rule | Description |
|------|-------------|
| 8.1 | Types shall be explicitly specified |
| 8.2 | Function types shall be in prototype form with named parameters |
| 8.4 | Compatible declaration shall be visible when function/object defined |
| 8.5 | External object/function declared only once |
| 8.6 | Identifier with external linkage shall have one external definition |
| 8.13 | Pointer to const should be used where appropriate |

## Advisory Rules (Should Follow)

| Rule | Description |
|------|-------------|
| 2.3 | No unused type declarations |
| 2.4 | No unused tag declarations |
| 2.5 | No unused macro declarations |
| 4.1 | Run-time failures shall be minimized (Directive) |
| 15.5 | Single point of exit per function |

## Compliance Process

1. **Adopt a GRP (Guidelines Re-classification Plan)**
   - Specify which advisory rules are promoted to required
   - Specify which rules are demoted (with justification)

2. **CI Integration**
   - Run static analysis on every build
   - Block merges that introduce new mandatory/required violations

3. **Deviation Documentation**
   - Each deviation needs: rule number, code location, rationale, risk assessment, approver

4. **Certified Tools**
   - Polyspace (MathWorks) - deep analysis, Simulink integration
   - PC-lint Plus (Gimpel) - lightweight, fast
   - QA-C (Perforce/PRQA) - original MISRA reference checker
   - LDRA TBvision - ISO 26262 certification support
   - Parasoft C/C++test - enterprise CI/CD integration
   - Cppcheck - open-source, partial MISRA addon
   - Klocwork (Perforce) - large codebase scaling
