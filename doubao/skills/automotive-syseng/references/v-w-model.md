# Automotive V-Model and W-Model Reference

## V-Model: Development Phases & Artifacts

### Left Side (Decomposition)

#### 1. Concept / Stakeholder Requirements
**Artifacts:**
- Concept of Operations (ConOps)
- Stakeholder requirements document
- Use cases and operational scenarios
- Hazard Analysis & Risk Assessment (HARA)
- ASIL determination for each hazardous event
- Item definition (ISO 26262 Part 3)

#### 2. System Requirements
**Artifacts:**
- System Requirements Specification (SysRS)
- Functional requirements
- Non-functional requirements (performance, safety, security, timing, reliability)
- Interface requirements (external)
- Traceability matrix (stakeholder -> system)
- Safety goals and functional safety requirements

#### 3. System Architecture Design
**Artifacts:**
- System architecture document
- Functional architecture (block diagrams, SysML BDD/IBD)
- Physical architecture (HW topology, ECU mapping)
- Allocation of functions to HW/SW
- Technical Safety Concept (TSC)
- Dependent Failure Analysis (DFA), FTA, FMEA
- Network topology (CAN, LIN, Ethernet, FlexRay)
- Internal interface specifications

#### 4. Software Requirements
**Artifacts:**
- Software Requirements Specification (SwRS)
- SW safety requirements (with ASIL tags)
- Data dictionary
- SW interface specification (APIs, messages, signals)
- Traceability matrix (system -> SW requirements)

#### 5. Software Architecture Design
**Artifacts:**
- SW architecture document
- Component diagrams (SWC decomposition)
- Data flow diagrams
- Dynamic behavior models (state machines, sequence diagrams)
- AUTOSAR SWC descriptions (ARXML)
- SW architecture safety analysis
- Scheduling and resource allocation

#### 6. Software Detailed Design
**Artifacts:**
- Detailed design documents
- Pseudo-code / algorithm specifications
- Unit-level safety annotations
- Modeling artifacts (Simulink models if model-based)

#### 7. Implementation / Coding
**Artifacts:**
- Source code
- Code review records
- MISRA-C:2012 compliance report
- Coding standard adherence evidence
- Static analysis results

### Right Side (Integration & Verification)

#### 8. Unit Testing (verifies Detailed Design)
**Artifacts:**
- Unit test cases and results
- Code coverage report:
  - ASIL A: Statement coverage
  - ASIL B: Branch coverage
  - ASIL C/D: MC/DC (Modified Condition/Decision Coverage)
- Back-to-back test results (model vs code)

#### 9. Software Integration Testing (verifies SW Architecture)
**Artifacts:**
- Integration test plan and results
- Interface test results (SWC-to-SWC communication)
- Integration coverage analysis

#### 10. Software Qualification Testing (verifies SW Requirements)
**Artifacts:**
- SW qualification test plan and results
- Requirements coverage matrix (every SwRS has a test)
- Performance test results
- Robustness testing results

#### 11. System Integration Testing (verifies System Architecture)
**Artifacts:**
- System integration test plan
- HW/SW integration results
- HIL (Hardware-in-the-Loop) test results
- EMC test results
- Network integration tests

#### 12. System Verification Testing (verifies System Requirements)
**Artifacts:**
- System verification test plan and results
- Requirements traceability to tests (full coverage)
- Environmental testing results
- Durability testing results

#### 13. Validation (verifies Stakeholder Requirements)
**Artifacts:**
- Validation plan and results
- User acceptance testing
- Field trials / proving ground tests
- Homologation evidence
- Type approval documentation

### Cross-Cutting Activities
- Configuration management (all phases)
- Change management with impact analysis
- Safety case compilation (ISO 26262 Part 4-6)
- Bidirectional traceability at every level
- Review and audit records

---

## W-Model Extension

The W-model adds parallel test engineering alongside each development phase.

### Parallel Tracks

| Development Phase | Test Engineering Phase (runs in parallel) |
|-------------------|------------------------------------------|
| Stakeholder Requirements | Validation test design, acceptance criteria definition |
| System Requirements | System verification test design, test case specification |
| System Architecture | Integration test design, test environment specification |
| SW/HW Requirements | Component test design, test stub/driver specification |
| Detailed Design & Coding | Unit test design (TDD-style) |

### Key Differences from V-Model
1. **Early test design** - test cases written alongside requirements, not after code
2. **Test readiness reviews** - gates ensuring tests are ready before integration begins
3. **Defect prevention loop** - reviewing test designs against requirements catches gaps early
4. **Continuous verification** - MIL, SIL, PIL testing runs during development

### Benefits
- Defects found 10-100x cheaper in requirements/design phase vs integration
- Test artifacts independently validate requirements quality
- Better ISO 26262 compliance (verification planning at each level required)
- Reduces "right-side bottleneck" testing schedule crunch

---

## Artifact Checklist Template

```markdown
## V-Model Artifact Completeness Check

### Phase 1: Concept
- [ ] ConOps document
- [ ] Stakeholder requirements
- [ ] HARA completed
- [ ] ASIL determined for all hazardous events
- [ ] Item definition (ISO 26262)

### Phase 2: System Requirements
- [ ] SysRS document
- [ ] Functional requirements (EARS-compliant)
- [ ] Non-functional requirements
- [ ] Interface requirements
- [ ] Traceability to stakeholder reqs
- [ ] Safety goals defined

### Phase 3: System Architecture
- [ ] Architecture document
- [ ] Functional architecture diagrams
- [ ] Physical architecture / ECU mapping
- [ ] Technical Safety Concept
- [ ] FTA / FMEA / DFA
- [ ] Network topology

### Phase 4: SW Requirements
- [ ] SwRS document
- [ ] SW safety requirements (ASIL tagged)
- [ ] Data dictionary
- [ ] Interface specification
- [ ] Traceability to system reqs

### Phase 5: SW Architecture
- [ ] Architecture document
- [ ] Component diagrams
- [ ] AUTOSAR SWC descriptions
- [ ] State machines
- [ ] Scheduling / resource allocation

### Phase 6: Detailed Design
- [ ] Design documents
- [ ] Algorithm specifications

### Phase 7: Implementation
- [ ] Source code
- [ ] Code reviews completed
- [ ] MISRA-C report
- [ ] Static analysis clean

### W-Model: Test Engineering (parallel)
- [ ] Validation test design (Phase 1)
- [ ] System verification test design (Phase 2)
- [ ] Integration test design (Phase 3)
- [ ] Component test design (Phase 4)
- [ ] Unit test design (Phase 5-6)
```
