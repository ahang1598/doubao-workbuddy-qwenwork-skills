# ISO 26262 Functional Safety & ASIL Reference

## ASIL Determination (HARA)

### Parameters

**Severity (S):**
| Rating | Description | Examples |
|--------|------------|---------|
| S0 | No injuries | Cosmetic damage only |
| S1 | Light/moderate injuries | Bruises, minor cuts |
| S2 | Severe/life-threatening injuries (survival probable) | Broken bones, concussion |
| S3 | Life-threatening/fatal injuries (survival uncertain) | Fatal crash scenarios |

**Exposure (E):**
| Rating | Description | Probability |
|--------|------------|-------------|
| E0 | Incredibly unlikely | < 1% of operating time |
| E1 | Very low probability | Rare driving situations |
| E2 | Low probability | Occasional situations |
| E3 | Medium probability | Common driving conditions |
| E4 | High probability | Almost always present |

**Controllability (C):**
| Rating | Description | Driver ability |
|--------|------------|---------------|
| C0 | Controllable in general | > 99% of drivers |
| C1 | Simply controllable | > 99% of drivers |
| C2 | Normally controllable | > 90% of drivers |
| C3 | Difficult to control or uncontrollable | < 90% of drivers |

### ASIL Determination Matrix

```
         C1      C2      C3
S1/E1    QM      QM      QM
S1/E2    QM      QM      QM
S1/E3    QM      QM      A
S1/E4    QM      A       B
S2/E1    QM      QM      QM
S2/E2    QM      QM      A
S2/E3    QM      A       B
S2/E4    A       B       C
S3/E1    QM      QM      A
S3/E2    QM      A       B
S3/E3    A       B       C
S3/E4    B       C       D
```

**QM** = Quality Management (no special safety measures)
**ASIL A** = Lowest safety integrity
**ASIL B** = Moderate
**ASIL C** = High
**ASIL D** = Highest (steering, primary braking)

---

## Development Rigor by ASIL

| Activity | QM | ASIL A | ASIL B | ASIL C | ASIL D |
|----------|-------|--------|--------|--------|--------|
| Semi-formal requirements methods | - | R | R | HR | HR |
| Formal methods | - | - | - | R | HR |
| Requirements review/inspection | - | R | R | HR | HR |
| Code review | - | R | HR | HR | HR |
| Static analysis (MISRA) | - | R | HR | HR | HR |
| Unit test structural coverage | - | Statement | Branch | MC/DC | MC/DC |
| Back-to-back testing | - | - | R | HR | HR |
| Requirements-based testing | - | R | HR | HR | HR |
| Fault injection testing | - | - | R | R | HR |
| Safety analysis (FTA, FMEA) | - | R | R | HR | HR |
| Dependent failure analysis | - | R | R | HR | HR |
| HW architectural metrics | - | - | SPFM >=90% | SPFM >=97% | SPFM >=99% |
| | | | LFM >=60% | LFM >=80% | LFM >=90% |

R = Recommended, HR = Highly Recommended
SPFM = Single Point Fault Metric, LFM = Latent Fault Metric

---

## ASIL Decomposition (Part 9)

A high-ASIL requirement can be split into redundant lower-ASIL sub-requirements if independence is demonstrated.

**Decomposition Rules:**
| Original ASIL | Decomposition Options |
|---------------|----------------------|
| D | D = B(D) + B(D) |
| D | D = C(D) + A(D) |
| D | D = D + QM(D) |
| C | C = B(C) + A(C) |
| C | C = C + QM(C) |
| B | B = A(B) + A(B) |
| B | B = B + QM(B) |

The notation X(Y) means "developed to ASIL X with evidence of independence required by original ASIL Y."

**Independence Requirements:**
- Different SW modules (no shared code)
- Different HW (or proven HW independence)
- Different development teams (recommended for ASIL D)
- Different tools or tool versions
- Diversity in algorithms/approaches

---

## ISO 26262 Parts Overview

| Part | Title | Key Content |
|------|-------|-------------|
| 1 | Vocabulary | Definitions |
| 2 | Management of functional safety | Safety plan, lifecycle |
| 3 | Concept phase | Item definition, HARA, safety goals |
| 4 | Product development: system level | TSC, system design, integration |
| 5 | Product development: hardware level | HW metrics, FMEDA |
| 6 | Product development: software level | SW lifecycle, MISRA, testing |
| 7 | Production, operation, service | Manufacturing, field monitoring |
| 8 | Supporting processes | Config mgmt, change mgmt, qualification |
| 9 | ASIL-oriented analyses | Decomposition, dependent failures |
| 10 | Guidelines | Application guidance |
| 11 | Semiconductors | IC-specific guidance |
| 12 | Motorcycles | Adaptation for motorcycles |

---

## Safety Case Structure

```
Safety Case
├── Item Definition
├── HARA Results & ASIL Determination
├── Safety Goals (with ASIL)
├── Functional Safety Concept
│   └── Functional Safety Requirements
├── Technical Safety Concept
│   └── Technical Safety Requirements
├── System Design Verification Evidence
├── HW Design & Verification
│   ├── HW Safety Requirements
│   ├── FMEDA / HW Metrics
│   └── HW Test Results
├── SW Design & Verification
│   ├── SW Safety Requirements
│   ├── SW Architecture Analysis
│   ├── MISRA Compliance Report
│   ├── Unit/Integration/Qualification Test Results
│   └── Code Coverage Report (MC/DC for C/D)
├── System Integration & Verification Results
├── Safety Validation Results
├── Dependent Failure Analysis
├── ASIL Decomposition Arguments
└── Confirmation Reviews (audit evidence)
```
