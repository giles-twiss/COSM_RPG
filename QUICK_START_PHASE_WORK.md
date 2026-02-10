# Quick Start: Working Through Phases

## Overview

This is a quick reference guide for working through COSM framework phases. For detailed information, see:
- `PHASED_IMPLEMENTATION_PLAN.md` - Complete phase plans
- `PHASE_EXECUTION_GUIDE.md` - Detailed methodology
- `PHASE_PROMPT_TEMPLATE.md` - Prompt templates

---

## Quick Start Checklist

### Before Starting a Phase

1. ✅ Read phase description in `PHASED_IMPLEMENTATION_PLAN.md`
2. ✅ Review dependencies and prerequisites
3. ✅ Create phase branch: `git checkout -b phase-{number}-{name}`
4. ✅ Create phase status document: `PHASE{number}_STATUS.md`
5. ✅ Set up test structure: `tests/test_phase{number}_*.py`
6. ✅ Review related code and documentation

### Starting Each Work Session

1. ✅ Open `PHASE_PROMPT_TEMPLATE.md`
2. ✅ Fill out "Standard Phase Prompt" with current status
3. ✅ Send prompt to AI
4. ✅ Review AI's guidance
5. ✅ Plan day's work
6. ✅ Start implementation

### During Work

1. ✅ Implement one task at a time
2. ✅ Test immediately after implementation
3. ✅ Fix issues before moving forward
4. ✅ Update phase status document
5. ✅ Commit frequently with clear messages
6. ✅ Use issue resolution prompt if blocked

### Before Completing a Phase

1. ✅ Complete all tasks
2. ✅ Verify all acceptance criteria
3. ✅ Run all tests (unit, integration, performance)
4. ✅ Complete documentation
5. ✅ Verify integration points
6. ✅ Use phase completion review prompt
7. ✅ Get final approval
8. ✅ Mark phase complete

---

## Standard Workflow

### Morning: Start Session

```
1. Open phase status document
2. Review yesterday's work
3. Fill out standard phase prompt (from PHASE_PROMPT_TEMPLATE.md)
4. Send to AI
5. Review guidance
6. Plan today's tasks
7. Start implementation
```

### During Work: Incremental Development

```
1. Implement one task
2. Write tests
3. Run tests
4. Fix issues
5. Update documentation
6. Commit changes
7. Repeat
```

### Before Completing Task: Integration Check

```
1. Test integration points
2. Verify no regressions
3. Check acceptance criteria
4. Update status
5. Move to next task
```

### End of Day: Status Update

```
1. Update phase status document
2. Run all tests
3. Update completion status
4. Note any blockers
5. Plan next day
```

---

## Essential Prompts (Copy-Paste Ready)

### Daily Start Prompt

```
I'm working on Phase {NUMBER}: {PHASE_NAME} of the COSM framework implementation.

**Phase Goal**: {From PHASED_IMPLEMENTATION_PLAN.md}

**Current Status**: 
- Tasks: X / Y complete
- Current Task: {Task name/number}
- Tests: X / Y passing

**Yesterday's Work**: {What was completed}

**Today's Objectives**:
1. {Task 1}
2. {Task 2}

**Questions/Blockers**: {Any issues}

Please help me proceed with today's tasks, ensuring we follow COSM architecture and catch issues early.
```

### Issue Encountered Prompt

```
**Phase {NUMBER} - Issue**: {Brief description}

**Context**: {What you were doing}
**Error**: {Error message or behavior}
**Attempted**: {What you tried}

Please help me understand the issue and fix it.
```

### Integration Check Prompt

```
**Phase {NUMBER} - Integration Check**

**Task**: {Current task}
**Components**: {Components affected}
**Integration Points**: {Points to verify}

Please help me verify integration works and catch any breaking changes early.
```

### Phase Completion Prompt

```
**Phase {NUMBER} - Completion Review**

**Status**: 
- Tasks: X / Y complete
- Acceptance Criteria: X / Y met
- Tests: X / Y passing

**Summary**: {What was implemented}

Please help me verify everything is complete and ready for next phase.
```

---

## Key Principles

### 1. Test Incrementally
- ✅ Test after each change
- ✅ Fix issues immediately
- ✅ Don't accumulate technical debt

### 2. Verify Integration Early
- ✅ Test integration points frequently
- ✅ Catch breaking changes early
- ✅ Verify no regressions

### 3. Document As You Go
- ✅ Update code comments
- ✅ Update docstrings
- ✅ Update phase status
- ✅ Note decisions

### 4. Follow Architecture
- ✅ Align with COSM specification
- ✅ Maintain separation of concerns
- ✅ Use established patterns
- ✅ Keep components modular

### 5. Quality Gates
- ✅ All tests passing
- ✅ Acceptance criteria met
- ✅ Documentation complete
- ✅ Integration verified
- ✅ No regressions

---

## Common Pitfalls to Avoid

### ❌ Don't Skip Testing
- Test after each task
- Don't wait until end
- Catch issues early

### ❌ Don't Ignore Integration
- Test integration points regularly
- Don't assume it works
- Verify before moving on

### ❌ Don't Accumulate Technical Debt
- Fix issues immediately
- Don't leave TODOs
- Maintain code quality

### ❌ Don't Skip Documentation
- Document as you go
- Don't leave for later
- Keep status updated

### ❌ Don't Proceed with Blockers
- Resolve blockers first
- Don't work around issues
- Get help when needed

---

## Phase-Specific Quick References

### Phase 18: State Serialization (CRITICAL)
- **Focus**: Perfect serialization, reliable restore
- **Test**: Extensive round-trip testing
- **Validate**: Every component serializes correctly
- **Don't Skip**: Any component, any edge case

### Phase 19: Intervention System
- **Dependency**: Requires Phase 18
- **Focus**: Rollback, cascade tracking
- **Test**: All intervention types
- **Validate**: Rollback works perfectly

### Phase 20: Execution Controller
- **Dependency**: Requires Phase 18
- **Focus**: Pause/resume, forking
- **Test**: All control operations
- **Validate**: State preserved correctly

### Phase 21: Reality Tethering
- **Can Start**: In parallel with Phase 18
- **Focus**: Four pathways, calibration
- **Test**: All pathways
- **Validate**: Calibration accurate

---

## Success Indicators

You're on track when:
- ✅ Tests passing after each change
- ✅ Integration verified regularly
- ✅ Documentation up to date
- ✅ No blockers accumulating
- ✅ Progress steady and consistent
- ✅ Code quality maintained
- ✅ Architecture aligned

You need to adjust when:
- ❌ Tests failing frequently
- ❌ Integration issues accumulating
- ❌ Blockers not resolving
- ❌ Progress slowing
- ❌ Code quality degrading
- ❌ Architecture diverging

---

## Getting Help

### When to Ask for Help

1. **Blocked**: Can't proceed without help
2. **Uncertain**: Not sure about approach
3. **Stuck**: Tried solutions, still stuck
4. **Design Decision**: Need architectural guidance
5. **Integration Concern**: Worried about breaking changes

### How to Ask for Help

1. Use appropriate prompt template
2. Provide clear context
3. Describe what you tried
4. Ask specific questions
5. Be open to suggestions

---

## Progress Tracking

### Daily
- Update phase status document
- Track tasks completed
- Note blockers
- Plan next day

### Weekly
- Review week's progress
- Identify patterns
- Adjust plan if needed
- Celebrate wins

### Phase Completion
- Review all work
- Verify completion
- Document learnings
- Prepare for next phase

---

## Remember

1. **Quality over Speed**: Take time to do it right
2. **Test Early**: Catch issues before they compound
3. **Document As You Go**: Don't leave for later
4. **Follow Architecture**: Maintain consistency
5. **Ask for Help**: Don't stay stuck
6. **Celebrate Progress**: Acknowledge wins

---

## Next Steps

1. ✅ Review this guide
2. ✅ Set up phase tracking
3. ✅ Start Phase 18 with standard prompt
4. ✅ Follow workflow consistently
5. ✅ Adjust based on learnings

Good luck! 🚀
