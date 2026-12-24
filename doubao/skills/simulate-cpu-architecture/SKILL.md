---
name: simulate-cpu-architecture
description: 当需要设计或模拟小型 CPU 架构时，定义指令集架构、数据通路、控制信号及取指、译码、执行阶段，并通过手动追踪寄存器与存储器状态验证指令行为。
license: MIT
allowed-tools:
- Read
metadata:
  author: Philipp Thoss
  version: '1.1-content-review'
  domain: digital-logic
  complexity: advanced
  language: natural
  tags: digital-logic, cpu-architecture, instruction-set, datapath, fetch-decode-execute
  artifact-status: unapproved-normalized-review-derivative
  upstream-commit: cabe7834815765f915822ba1f361aa4623398871
  prepared-on: '2026-10-29'
---

# Simulate CPU Architecture

Design a minimal CPU through five linked steps: define an ISA, compose the ALU and register datapath, define the control unit, trace synchronous execution, and verify a concrete program against instruction semantics. Produce the specification, control tables and state traces in the conversation.

## Scope of This Review Derivative

Read only supplied materials and bundled methods. The default is a paper/register-transfer walkthrough. Do not execute code, install tools, write files, run HDL/synthesis/FPGA tests, publish or alter project records. Software or hardware execution is a separate authorized workflow with verified tools. Manual traces do not establish simulator success, timing closure or hardware correctness.

The project MIT notice and Read declaration do not verify the host/model/tool license closure or ActionHub isolation. Reference methods mention optional Espresso and software/HDL work; their versions and licenses remain unverified.

## When to Use

- Teach instruction encoding and multi-cycle computer architecture.
- Review an educational processor's datapath and control sequence.
- Trace a program's register, memory and flag effects.
- Prepare a specification for later, separately authorized software or HDL implementation.

## Inputs

- **Optional**: Data, address and instruction widths, register count, ISA, addressing modes and memory model.
- **Optional**: Supplied program and expected results.
- **Optional**: Requested pipeline or wait-state behavior.
- **Default**: The complete reference machine in [reference-isa.md](references/reference-isa.md). Missing choices use these declared defaults; do not silently mix alternative architectures.

## Procedure

### Step 1: Define the Instruction Set Architecture

1. Freeze independent widths: data = 8 bits, instruction = 16 bits, address/PC = 8 bits. Use 4 writable registers R0-R3; R0 is not hardwired to zero.
2. Use separate 256-byte instruction memory IM and 256-byte data memory DM (Harvard). Instructions start at even byte addresses; word = `(IM[PC]<<8)|IM[PC+1]` (big endian). Data access is one byte, with any address 00-FF.
3. Encode bits 15:12 opcode, 11:10 Rd, 9:8 Rs, 7:0 imm. Unused fields must be zero. Specify canonical operands and reject reserved encodings.
4. Define `(PC+2)&0xFF` at FETCH, absolute even branch targets, unsigned 8-bit immediates, modulo-256 arithmetic, reset and terminal behavior.
5. Declare flag effects and exact cycles before writing a program.

| Op hex | Mnemonic | Semantics | Flag write | Cycles |
|--------|----------|-----------|------------|--------|
| 0 | LD Rd,[imm] | Rd <- DM[imm] | preserve | 5 |
| 1 | ST Rs,[imm] | DM[imm] <- Rs | preserve | 4 |
| 2 | ADD Rd,Rs | Rd <- (Rd+Rs)&FF | Z,C,N,V | 4 |
| 3 | SUB Rd,Rs | Rd <- (Rd-Rs)&FF | Z,C,N,V | 4 |
| 4 | AND Rd,Rs | Rd <- Rd AND Rs | Z,N; C=V=0 | 4 |
| 5 | OR Rd,Rs | Rd <- Rd OR Rs | Z,N; C=V=0 | 4 |
| 6 | BZ imm | if Z=1, PC <- imm | preserve | 3 |
| 7 | BNZ imm | if Z=0, PC <- imm | preserve | 3 |
| 8 | LDI Rd,#imm | Rd <- imm | preserve | 4 |
| 9 | MOV Rd,Rs | Rd <- Rs | preserve | 4 |
| A | SUBI Rd,#imm | Rd <- (Rd-imm)&FF | Z,C,N,V | 4 |
| F | HALT | terminal at DECODE | preserve | 2 |

Opcodes B-E are illegal. ADD/SUB/AND/OR/MOV have imm=0; LD/LDI/SUBI have Rs=0; ST has Rd=0; BZ/BNZ have Rd=Rs=0; HALT has all lower 12 bits zero.

For arithmetic, Z=(result==0), N=bit7(result). ADD C is unsigned carry; SUB/SUBI C=1 means no borrow. V indicates signed two's-complement overflow. Compute flags in EXECUTE and commit them only in WB. LD, ST, LDI, MOV, branches and HALT preserve all flags.

**Expected:** One decodable ISA with explicit operands, units, endianness, alignment, wrapping, flags and cycle counts.

**On failure:** When the user changes widths, registers or addressing, rebuild field widths, datapath, FSM and examples as one specification. An unsupported instruction is not an implicit extension.

### Step 2: Design the Datapath

Use the bundled [combinational method](references/design-logic-circuit.md) for ALU/mux logic and [sequential method](references/build-sequential-circuit.md) for clocked storage. Read these as methods, not installed sibling Skills.

| Component | Width/interface | Role |
|-----------|-----------------|------|
| ALU | 8-bit A/B, ADD/SUB/AND/OR/PASS | result and candidate Z,C,N,V |
| Register file | 4 x 8-bit, 2 read/1 write ports | read R[Rd], R[Rs]; clocked RegWrite |
| PC | 8-bit, PCWrite/PCSel | SEQ=(PC+2)&FF or TARGET=imm |
| IR | 16-bit, IRWrite | instruction bytes from IM |
| A,B,Imm | 8-bit each, DecodeWrite | latch operands/imm in DECODE |
| ALUOut | 8-bit, ResultWrite | result for later WB |
| PendingFlags | 4 bits, PendingFlagsWrite | arithmetic flags before commit |
| MAR,StoreData | 8-bit each, AddressWrite/StoreDataWrite | direct DM address and latched Rs |
| MDR | 8-bit, MDRWrite | load result |
| Flags | 4 bits, FlagsWrite | architectural Z,C,N,V |
| IM/DM | 256 bytes each | IM read; DM read or write |

Muxes: ALU B selects B/Imm; PASS selects B for MOV or Imm for LDI. WB selects ALUOut/MDR. PC selects SEQ/TARGET. DM address is MAR, store source is StoreData, and destination is IR.Rd. Direct loads/stores latch imm into MAR; they do not sign-extend it or form an unspecified base+offset.

**Expected:** Trace a viable source-to-destination path for every catalog instruction. PC width follows address width, independently of ALU width.

**On failure:** Add the missing path explicitly and revisit control enables. Do not use Rd as store data when the ISA specifies Rs.

### Step 3: Design the Control Unit

Use one instruction at a time, no pipeline, no wait states, ideal combinational IM/DM reads and one rising-edge update per state. Each enable defaults to 0 every cycle. Selector outputs default to HOLD/PASS/ALUOut; override only for the stated row. Capture control inputs and latch inputs from pre-edge values; all updates are simultaneous.

| State/condition | Enables equal to 1 (all others 0) | Select/action | Next |
|-----------------|----------------------------------|---------------|------|
| FETCH, even PC | IMRead, IRWrite, PCWrite | IR<-IM word; PCSel=SEQ | DECODE |
| FETCH, odd PC | none | trap: misaligned fetch | TRAP |
| DECODE, legal non-HALT | DecodeWrite | A<-R[Rd], B<-R[Rs], Imm<-imm | EXECUTE |
| DECODE, HALT | none | preserve architectural state | HALTED |
| DECODE, illegal word/odd branch | none | record cause | TRAP |
| EXECUTE, ADD/SUB/AND/OR/SUBI | ResultWrite, PendingFlagsWrite | ALUop per opcode; BSel=Imm only SUBI | WB |
| EXECUTE, LDI/MOV | ResultWrite | PASS Imm/B; no flag writes | WB |
| EXECUTE, LD | AddressWrite | MAR<-Imm | MEM_LD |
| EXECUTE, ST | AddressWrite, StoreDataWrite | MAR<-Imm; StoreData<-B | MEM_ST |
| EXECUTE, BZ/BNZ taken | PCWrite | PCSel=TARGET; PC<-Imm | FETCH |
| EXECUTE, BZ/BNZ not taken | none | retain sequential PC | FETCH |
| MEM_LD | DMRead, MDRWrite | MDR<-DM[MAR] | WB_LOAD |
| MEM_ST | DMWrite | DM[MAR]<-StoreData | FETCH |
| WB, arithmetic/logical | RegWrite, FlagsWrite | R[Rd]<-ALUOut; Flags<-PendingFlags | FETCH |
| WB, LDI/MOV | RegWrite | R[Rd]<-ALUOut; Flags hold | FETCH |
| WB_LOAD | RegWrite | WBSel=MDR; R[Rd]<-MDR; Flags hold | FETCH |
| HALTED or TRAP | none | terminal; no counted idle cycles | same |
| invalid FSM code | none | suppress writes, record cause | TRAP |

Enable universe: IMRead, IRWrite, PCWrite, DecodeWrite, ResultWrite, PendingFlagsWrite, AddressWrite, StoreDataWrite, DMRead, DMWrite, MDRWrite, RegWrite, FlagsWrite. Invariants: ST never asserts RegWrite/FlagsWrite; DMRead and DMWrite never coincide; branches write PC only when taken; all reserved words trap before operand/write activity.

Reset dominates normal control: PC=0, registers=0, flags=0, internal latches=0, FSM=FETCH, cause cleared. IM is supplied program data; reset does not erase IM/DM. Unless a test states otherwise, initial DM is zero. HALTED/TRAP exit only through reset.

**Expected:** A complete per-state/per-instruction control table with safe defaults and terminal/invalid-state handling.

**On failure:** Compare the first contradictory enable to the table. STORE must return from MEM_ST directly to FETCH; a STORE-to-WB path can corrupt a register.

### Step 4: Trace the Fetch-Decode-Execute Cycle

1. FETCH reads the two instruction bytes at the pre-edge PC and advances PC by two once.
2. DECODE validates the word and captures operand values. HALT finishes here; illegal words trap here after the prior FETCH increment.
3. EXECUTE computes a result, latches a direct address or updates a taken branch target. Branches perform no further PC increment.
4. MEM_LD reads into MDR, then WB_LOAD commits the destination. MEM_ST writes memory and finishes without WB.
5. WB commits the ALU result and, only for arithmetic/logical operations, flags. Next DECODE occurs after completion, so the reference machine has no overlapping read/write pipeline hazard.

| Type | Counted phases | Cycles |
|------|----------------|--------|
| ADD/SUB/AND/OR/SUBI/LDI/MOV | FETCH, DECODE, EXECUTE, WB | 4 |
| LD | FETCH, DECODE, EXECUTE, MEM_LD, WB_LOAD | 5 |
| ST | FETCH, DECODE, EXECUTE, MEM_ST | 4 |
| BZ/BNZ, either outcome | FETCH, DECODE, EXECUTE | 3 |
| HALT | FETCH, DECODE | 2 |

**Expected:** Every instruction's phase sequence matches its catalog count and all architectural writes occur in the named phase.

**On failure:** Inspect pre-edge versus post-edge PC and destination state at the first divergence. Do not infer real setup/hold timing from this ideal clock model.

### Step 5: Verify a Concrete Program

1. Use the fully encoded 11-word Fibonacci program and oracle in [reference-isa.md](references/reference-isa.md). It uses only R0-R3 and the catalog's two-operand operations.
2. Read the program as big-endian bytes at even addresses. Start PC=00, R=[0,0,0,0], Flags=(Z,C,N,V)=(0,0,0,0), DM all zero.
3. For each counted cycle record state, pre/post PC, IR, latched inputs, ALU result, every enable, register/memory writes and pre/post flags.
4. Independently compute post-instruction snapshots; compare every loop iteration and final state.
5. Cover ST without register write, LD followed by use, preserved flags, taken/untaken branches, carry/no-borrow/signed overflow, illegal encodings, endianness and PC wrap.

Golden final result: R0=21, R1=13, R2=21, R3=0; DM[40]=21 (address hex, value decimal); PC=16 hex; Flags=(1,1,0,0); 41 executed instructions, 156 counted cycles, HALTED.

**Expected:** Consistent program encoding, phase trace and semantic oracle. Report which checks are manual and which remain unverified; do not claim tool or hardware execution.

**On failure:** Show the first mismatch with expected and observed state. A partial trace cannot be reported as a complete verification.

## Validation

- [ ] Widths, writable R0, separate IM/DM, byte addressing and endianness are explicit.
- [ ] Every catalog instruction has a canonical encoding; unused fields/illegal opcodes trap.
- [ ] Program words decode to the written mnemonics and only R0-R3.
- [ ] FETCH increments PC by 2 once; branch target is absolute and even.
- [ ] Control enables default false; ST has no WB/RegWrite/FlagsWrite.
- [ ] Arithmetic flags commit at WB; other instructions preserve them.
- [ ] Reset, HALT, trap and invalid FSM codes have bounded behavior.
- [ ] Golden loop snapshots, final state, 41 instructions and 156 cycles agree.
- [ ] Edge-case coverage and remaining evidence gaps are recorded.
- [ ] Manual functional traces are distinguished from HDL, synthesis and measured timing.

## Common Pitfalls

- Mixing byte addresses with instruction indices causes a wrong PC or branch target.
- Using three-register examples for a two-operand ISA changes the required datapath.
- Treating R0 as constant zero breaks this reference program.
- STORE-to-WB can write an unused destination; suppress all register writes for ST.
- Loading/moving a value must not destroy the SUBI flags consumed by BNZ.
- Carry is an unsigned condition; signed overflow has its own V test. Subtraction uses C=no borrow here.
- A two-flop synchronizer is for suitable single-bit asynchronous controls; multi-bit buses and pulses require a suitable handshake, FIFO or pulse-transfer design.
- An ideal phase trace says nothing about measured clock frequency, metastability or timing closure.

## Related Methods

- [Combinational gates and ALU](references/design-logic-circuit.md)
- [Registers, PC and FSM](references/build-sequential-circuit.md)
- [Boolean equations and equivalence](references/evaluate-boolean-expression.md)
- [Complete reference ISA and worked trace](references/reference-isa.md)
