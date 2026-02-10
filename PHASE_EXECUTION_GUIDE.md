# Phase Execution Guide

## Overview

This guide provides a systematic approach to executing each phase of the COSM framework implementation. It includes methodologies, checklists, and a reusable prompt template to ensure consistent, high-quality progress without backtracking.

---

## Phase Execution Methodology

### Pre-Phase Preparation

Before starting any phase:

1. **Review Phase Requirements**
   - Read the phase description in `PHASED_IMPLEMENTATION_PLAN.md`
   - Understand all tasks and acceptance criteria
   - Identify dependencies and prerequisites
   - Review related code and documentation

2. **Set Up Phase Environment**
   - Create phase branch: `phase-{number}-{name}`
   - Set up test structure: `tests/test_phase{number}_*.py`
   - Create phase documentation: `PHASE{number}_STATUS.md`
   - Initialize phase checklist

3. **Plan Phase Execution**
   - Break down into daily tasks
   - Identify potential blockers
   - Plan integration points
   - Set up progress tracking

### During Phase Execution

1. **Daily Workflow**
   - Start with phase prompt (see template below)
   - Review previous day's work
   - Execute planned tasks
   - Test incrementally
   - Document as you go
   - End with status update

2. **Incremental Development**
   - Implement one task at a time
   - Test immediately after implementation
   - Fix issues before moving forward
   - Commit frequently with clear messages

3. **Continuous Validation**
   - Run tests after each change
   - Verify acceptance criteria continuously
   - Check integration points regularly
   - Validate against specification

4. **Documentation as You Go**
   - Update code comments
   - Update docstrings
   - Update phase status document
   - Note any deviations or discoveries

### Post-Phase Validation

Before marking a phase complete:

1. **Complete All Tasks**
   - Verify all tasks in phase are done
   - Check all acceptance criteria met
   - Ensure no TODOs remain

2. **Comprehensive Testing**
   - All unit tests pass
   - All integration tests pass
   - Edge cases tested
   - Performance acceptable

3. **Documentation Complete**
   - Code documented
   - API documented
   - Examples created
   - Phase status updated

4. **Integration Verification**
   - Works with existing code
   - Doesn't break existing features
   - Dependencies satisfied
   - Next phase can proceed

5. **Code Review**
   - Code quality check
   - Architecture alignment
   - Best practices followed
   - Ready for merge

---

## Phase Execution Checklist

Use this checklist for each phase to ensure nothing is missed:

### Pre-Phase
- [ ] Phase requirements reviewed
- [ ] Dependencies verified
- [ ] Environment set up
- [ ] Branch created
- [ ] Test structure created
- [ ] Phase status document created
- [ ] Phase plan reviewed with AI

### During Phase
- [ ] Daily progress updates
- [ ] Incremental testing
- [ ] Documentation updated
- [ ] Code committed regularly
- [ ] Issues tracked and resolved
- [ ] Integration points verified

### Task Completion (for each task)
- [ ] Implementation complete
- [ ] Unit tests written and passing
- [ ] Code documented
- [ ] Acceptance criteria verified
- [ ] Integration tested
- [ ] No regressions introduced

### Post-Phase
- [ ] All tasks complete
- [ ] All acceptance criteria met
- [ ] All tests passing
- [ ] Documentation complete
- [ ] Integration verified
- [ ] Code review done
- [ ] Phase status document finalized
- [ ] Ready for next phase

---

## Quality Gates

Each phase must pass these quality gates before proceeding:

### Gate 1: Functionality
- ✅ All features implemented
- ✅ All acceptance criteria met
- ✅ No critical bugs
- ✅ Edge cases handled

### Gate 2: Testing
- ✅ Unit test coverage > 80%
- ✅ Integration tests pass
- ✅ Performance tests pass (if applicable)
- ✅ Regression tests pass

### Gate 3: Documentation
- ✅ Code documented
- ✅ API documented
- ✅ Examples provided
- ✅ Phase status updated

### Gate 4: Integration
- ✅ Works with existing code
- ✅ No breaking changes (unless intentional)
- ✅ Dependencies satisfied
- ✅ Next phase can proceed

### Gate 5: Code Quality
- ✅ Follows coding standards
- ✅ Architecture aligned
- ✅ No technical debt introduced
- ✅ Ready for production

---

## Risk Mitigation Strategies

### Early Detection

1. **Daily Check-ins**
   - Review progress daily
   - Identify blockers early
   - Adjust plan as needed

2. **Incremental Testing**
   - Test after each task
   - Catch issues immediately
   - Fix before moving forward

3. **Integration Checks**
   - Verify integration points regularly
   - Test with existing code frequently
   - Catch breaking changes early

### Issue Resolution

1. **Blockers**
   - Document blocker immediately
   - Discuss with AI using phase prompt
   - Adjust plan if needed
   - Don't proceed until resolved

2. **Technical Issues**
   - Document issue clearly
   - Research solution
   - Discuss with AI
   - Implement fix
   - Test thoroughly

3. **Scope Creep**
   - Recognize scope creep early
   - Document additional requirements
   - Decide: include now or defer
   - Update plan accordingly

### Backtracking Prevention

1. **Validate Early**
   - Check acceptance criteria frequently
   - Verify against specification regularly
   - Test integration points early
   - Get feedback before deep implementation

2. **Document Decisions**
   - Document all design decisions
   - Record deviations from plan
   - Note assumptions
   - Keep decision log

3. **Continuous Integration**
   - Integrate with existing code frequently
   - Test full system regularly
   - Catch integration issues early
   - Fix before they compound

---

## Phase Status Document Template

Create `PHASE{number}_STATUS.md` for each phase:

```markdown
# Phase {Number}: {Name} - Status

## Overview
- **Status**: In Progress / Complete
- **Start Date**: YYYY-MM-DD
- **Target Completion**: YYYY-MM-DD
- **Actual Completion**: YYYY-MM-DD (if complete)

## Progress
- **Tasks Complete**: X / Y
- **Acceptance Criteria Met**: X / Y
- **Tests Passing**: X / Y

## Tasks

### Task {Number}: {Name}
- **Status**: Not Started / In Progress / Complete
- **Completion Date**: YYYY-MM-DD
- **Notes**: ...

## Issues and Blockers
- [ ] Issue 1: Description
- [ ] Issue 2: Description

## Decisions and Deviations
- Decision 1: Description and rationale
- Deviation 1: Description and rationale

## Testing Status
- Unit Tests: X / Y passing
- Integration Tests: X / Y passing
- Performance Tests: X / Y passing

## Documentation Status
- Code Documentation: Complete / In Progress
- API Documentation: Complete / In Progress
- Examples: Complete / In Progress

## Next Steps
1. Next task
2. Next task

## Completion Checklist
- [ ] All tasks complete
- [ ] All acceptance criteria met
- [ ] All tests passing
- [ ] Documentation complete
- [ ] Integration verified
- [ ] Ready for next phase
```

---

## Integration Testing Strategy

### Continuous Integration

1. **After Each Task**
   - Run unit tests
   - Run integration tests for affected components
   - Verify no regressions

2. **After Each Day**
   - Run full test suite
   - Test with existing applications
   - Verify integration points

3. **Before Phase Completion**
   - Run comprehensive test suite
   - Test all integration points
   - Test with real scenarios
   - Performance testing (if applicable)

### Integration Points to Verify

For each phase, verify these integration points:

1. **Core Components**
   - Environment integration
   - Agent integration
   - Network integration

2. **Execution Flow**
   - Execution engine integration
   - Timestep processing
   - State management

3. **Monitoring**
   - Global monitor integration
   - Local monitor integration
   - Metrics collection

4. **Output**
   - Output specification integration
   - Output retrieval integration
   - Provenance tracking integration

5. **Applications**
   - Debate consensus integration
   - Tournament integration
   - Intelligence assessment integration

---

## Progress Tracking

### Daily Progress

Track daily progress in phase status document:
- Tasks completed
- Tests written/passing
- Issues encountered
- Decisions made
- Next day's plan

### Weekly Review

Weekly review with AI:
- Review week's progress
- Identify blockers
- Adjust plan if needed
- Plan next week

### Phase Completion Review

Before marking phase complete:
- Review all tasks
- Verify all acceptance criteria
- Run all tests
- Review documentation
- Verify integration
- Get final approval

---

## Communication Protocol

### Daily Check-ins

Use phase prompt template (below) for daily check-ins:
- Review previous work
- Plan current work
- Identify blockers
- Get guidance

### Issue Escalation

If blocker encountered:
1. Document issue clearly
2. Research solution
3. Discuss with AI using phase prompt
4. If still blocked, document for later
5. Adjust plan if needed

### Decision Making

For design decisions:
1. Document decision needed
2. Discuss options with AI
3. Make decision
4. Document decision and rationale
5. Update plan if needed

---

## Best Practices

### Code Quality

1. **Write Clean Code**
   - Follow PEP 8
   - Use type hints
   - Write clear docstrings
   - Keep functions focused

2. **Test Thoroughly**
   - Test happy paths
   - Test edge cases
   - Test error cases
   - Test integration

3. **Document Well**
   - Code comments
   - Docstrings
   - API documentation
   - Examples

### Architecture

1. **Follow COSM Architecture**
   - Align with specification
   - Maintain separation of concerns
   - Use established patterns
   - Keep components modular

2. **Maintain Consistency**
   - Follow existing patterns
   - Use established interfaces
   - Maintain naming conventions
   - Keep structure consistent

### Testing

1. **Test Incrementally**
   - Test after each change
   - Fix issues immediately
   - Don't accumulate technical debt

2. **Test Comprehensively**
   - Unit tests for all functions
   - Integration tests for all flows
   - Edge case tests
   - Performance tests (if needed)

---

## Phase-Specific Considerations

### Phase 18: State Serialization
- **Critical**: Must be perfect - blocks everything
- **Focus**: Complete serialization, reliable restore
- **Test**: Extensive round-trip testing
- **Validate**: Every component serializes correctly

### Phase 19: Intervention System
- **Dependency**: Requires Phase 18
- **Focus**: Rollback, cascade tracking, memory modes
- **Test**: All intervention types, rollback scenarios
- **Validate**: Interventions work, rollback reliable

### Phase 20: Execution Controller
- **Dependency**: Requires Phase 18
- **Focus**: Pause/resume, forking, instance management
- **Test**: All control operations, state preservation
- **Validate**: Control works, state preserved

### Phase 21: Reality Tethering
- **Can Start**: In parallel with Phase 18
- **Focus**: Four pathways, calibration, validation
- **Test**: All pathways, calibration accuracy
- **Validate**: Tethering works, calibration accurate

### Phase 22-24: Medium Priority
- **Can Start**: After critical phases
- **Focus**: Complete features, improve capabilities
- **Test**: Feature-specific testing
- **Validate**: Features work, improve system

### Phase 25: Code Quality
- **Can Do**: Incrementally throughout
- **Focus**: Refactoring, improvements, documentation
- **Test**: No regressions, improved quality
- **Validate**: Code better, no breaking changes

### Phase 26-27: Enhancements
- **Can Start**: After core phases
- **Focus**: Theoretical tools, performance
- **Test**: Feature-specific, performance benchmarks
- **Validate**: Features work, performance improved

---

## Success Criteria

A phase is successful when:

1. ✅ All tasks completed
2. ✅ All acceptance criteria met
3. ✅ All tests passing
4. ✅ Documentation complete
5. ✅ Integration verified
6. ✅ No regressions
7. ✅ Ready for next phase
8. ✅ Code quality maintained
9. ✅ Architecture aligned
10. ✅ Performance acceptable

---

## Next Steps

1. Review this guide
2. Set up phase tracking system
3. Start Phase 18 with phase prompt template
4. Follow methodology consistently
5. Update guide based on learnings
