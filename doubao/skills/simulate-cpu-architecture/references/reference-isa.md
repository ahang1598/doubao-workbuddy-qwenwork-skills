# Reference ISA, Program and Trace

This local addition is a fully specified educational model, not an upstream CPU implementation. Read it with the parent SKILL. No simulator/HDL execution is implied.

## Architecture

Data=8 bits, PC/address=8 bits, instruction=16 bits, registers=4 writable R0-R3.
Harvard IM/DM each 256 bytes. Instruction words are big endian, aligned at even addresses.
FETCH: IR=(IM[PC]<<8)|IM[PC+1]; PC=(PC+2)&FF. Thus FETCH at FE reads FE/FF then wraps PC to 00.
Direct data addresses may be odd. Immediates are unsigned 8-bit patterns, not sign-extended offsets.
Fields: opcode15:12, Rd11:10, Rs9:8, imm7:0.
Encoding: word=(opcode<<12)|(rd<<10)|(rs<<8)|imm, with all fields range-checked.

```json
{
  "data_bits": 8, "address_bits": 8, "instruction_bits": 16,
  "register_count": 4, "pc_step": 2, "endianness": "big",
  "opcodes": {"LD":0,"ST":1,"ADD":2,"SUB":3,"AND":4,"OR":5,"BZ":6,"BNZ":7,"LDI":8,"MOV":9,"SUBI":10,"HALT":15},
  "cycles": {"LD":5,"ST":4,"ADD":4,"SUB":4,"AND":4,"OR":4,"BZ":3,"BNZ":3,"LDI":4,"MOV":4,"SUBI":4,"HALT":2},
  "program": [
    {"addr":0,"hex":"8401","asm":"LDI R1,#1"},
    {"addr":2,"hex":"8801","asm":"LDI R2,#1"},
    {"addr":4,"hex":"8C06","asm":"LDI R3,#6"},
    {"addr":6,"hex":"9100","asm":"MOV R0,R1"},
    {"addr":8,"hex":"2200","asm":"ADD R0,R2"},
    {"addr":10,"hex":"9600","asm":"MOV R1,R2"},
    {"addr":12,"hex":"9800","asm":"MOV R2,R0"},
    {"addr":14,"hex":"AC01","asm":"SUBI R3,#1"},
    {"addr":16,"hex":"7006","asm":"BNZ 0x06"},
    {"addr":18,"hex":"1240","asm":"ST R2,[0x40]"},
    {"addr":20,"hex":"F000","asm":"HALT"}
  ],
  "expected": {"regs":[21,13,21,0],"pc":22,"dm_64":21,"flags":[1,1,0,0],"instructions":41,"cycles":156}
}
```

The JSON uses decimal numeric addresses/values and hexadecimal instruction strings.
All program words must decode to their written asm; this is not a placeholder program.

## Canonical Encodings and Exceptions

- LD/LDI/SUBI: Rs=0. ST: Rd=0, source is Rs.
- ADD/SUB/AND/OR/MOV: imm=0.
- BZ/BNZ: Rd=Rs=0, imm even, branch on current Z (not an implicit register comparison).
- HALT: rd=rs=imm=0.
- B-E, nonzero unused fields and odd branch targets trap in DECODE without register/memory/flag writes, regardless of branch outcome.
- Odd PC traps in FETCH without IM/IR/PC writes.
- A fetched illegal word has already advanced sequential PC by two; record that PC and the faulting pre-fetch address.
- HALT consumes FETCH/DECODE, preserves flags and leaves PC pointing to the sequential address.
- Invalid FSM codes suppress writes and go to TRAP. HALTED/TRAP are terminal until reset; no idle cycles are included in program counts.

## Arithmetic Flags

Let a and b be unsigned 8-bit operands, r the masked result, and msb=0x80.
Z=(r==0); N=bool(r&msb).

- ADD: r=(a+b)&FF; C=(a+b>255); V=bool((~(a^b)&(a^r))&msb).
- SUB/SUBI: r=(a-b)&FF; C=(a>=b), meaning no borrow; V=bool(((a^b)&(a^r))&msb).
- AND/OR: mask result to 8 bits; update Z,N and clear C,V.
- LD/ST/LDI/MOV/BZ/BNZ/HALT preserve all four flags.
- Flags become architectural only at arithmetic/logical WB; branches consume the most recently committed flags.

## Hand Oracle

Three LDI instructions cost 12 cycles. Each of six loop iterations consists of MOV, ADD, MOV, MOV, SUBI (5*4 cycles) and BNZ (3): 23 cycles. ST costs 4 and HALT costs 2.
Total=12+6*23+4+2=156 cycles; 3+6*6+1+1=41 instructions.

| Iteration completed | R0 | R1 | R2 | R3 | Z | C | N | V | PC after BNZ hex | Cycles cumulative |
|---------------------|----|----|----|----|---|---|---|---|------------------|-------------------|
| initialization | 0 | 1 | 1 | 6 | 0 | 0 | 0 | 0 | 06 | 12 |
| 1 | 2 | 1 | 2 | 5 | 0 | 1 | 0 | 0 | 06 | 35 |
| 2 | 3 | 2 | 3 | 4 | 0 | 1 | 0 | 0 | 06 | 58 |
| 3 | 5 | 3 | 5 | 3 | 0 | 1 | 0 | 0 | 06 | 81 |
| 4 | 8 | 5 | 8 | 2 | 0 | 1 | 0 | 0 | 06 | 104 |
| 5 | 13 | 8 | 13 | 1 | 0 | 1 | 0 | 0 | 06 | 127 |
| 6 | 21 | 13 | 21 | 0 | 1 | 1 | 0 | 0 | 12 | 150 |

ST at 12 hex writes decimal 21 to DM[40 hex], costs cycles151-154, changes no register/flag and leaves PC=14 hex.
HALT at 14 hex costs cycles155-156, leaves PC=16 hex, R=[21,13,21,0], Flags=(Z,C,N,V)=(1,1,0,0).

## Cycle Trace of First LDI

All enables not named here are 0. States name the work done on that cycle; values are pre -> post edge.

| Cycle | State | PC hex | IR hex | A/B/Imm post | Result | Enabled writes/reads | R1 post | Flags post |
|-------|-------|--------|--------|--------------|--------|----------------------|---------|------------|
| 1 | FETCH | 00->02 | 0000->8401 | 0/0/0 | - | IMRead, IRWrite, PCWrite(SEQ) | 0 | 0,0,0,0 |
| 2 | DECODE | 02->02 | 8401 | 0/0/1 | - | DecodeWrite | 0 | 0,0,0,0 |
| 3 | EXECUTE | 02->02 | 8401 | 0/0/1 | 1 | ResultWrite(PASS Imm) | 0 | 0,0,0,0 |
| 4 | WB | 02->02 | 8401 | 0/0/1 | 1 | RegWrite(Rd=1) | 1 | 0,0,0,0 |

For full traces, include pre/post state, PC, IR, register file, DM updates, flags and all enables. Internal result/operand latches retain their prior values unless enabled. A reference trace models ideal semantics, not measured timing.

## Edge-Case Oracles

| Case | Expected result |
|------|-----------------|
| ADD FF+01 | r=00; Z,C,N,V=1,1,0,0 |
| ADD 7F+01 | r=80; Z,C,N,V=0,0,1,1 |
| SUB 00-01 | r=FF; Z,C,N,V=0,0,1,0 |
| SUB 80-01 | r=7F; Z,C,N,V=0,1,0,1 |
| SUB 01-01 | r=00; Z,C,N,V=1,1,0,0 |
| AND 80,7F | r=00; Z,C,N,V=1,0,0,0 |
| OR 80,01 | r=81; Z,C,N,V=0,0,1,0 |
| ST R2,[41] with R0=A5,R2=3C | DM[41]=3C; R0=A5; all registers/flags preserved; 4 cycles |
| LD R1,[41] with DM[41]=3C | R1=3C; flags preserved; 5 cycles |
| BNZ 06 after Z=1 | PC retains sequential address; 3 cycles |
| BZ 06 after Z=1 | PC=06; 3 cycles |
| Word 6007 | odd branch target: TRAP in DECODE |
| Word 2401 | ADD with nonzero unused imm: TRAP in DECODE |
| Word F001 or B000 | illegal word: TRAP in DECODE |
| HALT F000 at FE | fetch bytes F0,00 at FE,FF; PC wraps to 00; 2 cycles |
