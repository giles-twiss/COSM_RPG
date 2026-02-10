# Phase Execution Prompt Template

## Overview

This template provides a structured prompt for working through each phase of the COSM framework implementation. Use this prompt at the start of each work session to ensure consistent, focused progress.

---

## Standard Phase Prompt

```
I'm working on Phase {NUMBER}: {PHASE_NAME} of the COSM framework implementation.

## Current Context

**Phase Goal**: {Brief description of phase goal from PHASED_IMPLEMENTATION_PLAN.md}

**Phase Status**: 
- Tasks Complete: X / Y
- Acceptance Criteria Met: X / Y
- Tests Passing: X / Y
- Current Task: {Current task name/number}

**Previous Work**:
{Summary of what was completed in previous session(s)}

**Current State**:
{Description of current implementation state, what's working, what's not}

## Today's Objectives

**Primary Goal**: {Main task/objective for today}

**Specific Tasks**:
1. {Task 1}
2. {Task 2}
3. {Task 3}

**Acceptance Criteria to Verify**:
- [ ] {Criterion 1}
- [ ] {Criterion 2}
- [ ] {Criterion 3}

## Questions and Blockers

**Current Blockers**:
{Any blockers or issues encountered}

**Questions**:
{Any questions about implementation approach, architecture, or requirements}

**Decisions Needed**:
{Any design decisions that need to be made}

## Integration Points to Verify

**Components Affected**:
- {Component 1}
- {Component 2}

**Integration Points**:
- {Integration point 1}
- {Integration point 2}

**Existing Features to Test**:
- {Feature 1}
- {Feature 2}

## Request

Please help me:
1. Review the current implementation and identify any issues or improvements
2. Guide me through today's tasks with specific, actionable steps
3. Help resolve any blockers or questions
4. Ensure we're following COSM architecture principles
5. Verify integration points won't break existing functionality
6. Help me test incrementally to catch issues early
7. Ensure we're meeting acceptance criteria
8. Help me document as we go

Let's start by reviewing the current state and then proceed with today's tasks.
```

---

## Example: Phase 18 Prompt

```
I'm working on Phase 18: Complete State Serialization of the COSM framework implementation.

## Current Context

**Phase Goal**: Complete state serialization and restoration to enable rollback, forking, pause/resume, and interventions.

**Phase Status**: 
- Tasks Complete: 2 / 7
- Acceptance Criteria Met: 1 / 7
- Tests Passing: 15 / 20
- Current Task: 18.3 - Complete Network State Serialization

**Previous Work**:
- Completed Task 18.1: Agent state serialization - all agent internal state can be serialized and restored
- Completed Task 18.2: Environment state serialization - environment state and history preserved
- Started Task 18.3: Network state serialization - basic structure in place

**Current State**:
- Agent serialization working correctly, all tests passing
- Environment serialization working, state history preserved
- Network serialization partially implemented - adjacency_matrix and connection_weights serialize, but trust_history and message_history need work
- Need to test network routing after restore

## Today's Objectives

**Primary Goal**: Complete network state serialization and verify round-trip works correctly

**Specific Tasks**:
1. Complete network state serialization (trust_history, message_history, all network state)
2. Test network serialization/deserialization round-trip
3. Verify message routing works after restore
4. Write comprehensive tests for network serialization
5. Update documentation

**Acceptance Criteria to Verify**:
- [ ] Network can be serialized and restored
- [ ] Topology structure preserved
- [ ] Trust weights and history intact
- [ ] Message routing works after restore

## Questions and Blockers

**Current Blockers**:
- None currently

**Questions**:
- Should we serialize the entire message_history or just recent messages? (concerned about size)
- How should we handle network topology changes during serialization?

**Decisions Needed**:
- Message history serialization strategy (full vs. recent)
- Network state versioning approach

## Integration Points to Verify

**Components Affected**:
- AgentNetwork class
- Network topology initialization
- Message routing system

**Integration Points**:
- Network initialization from serialized state
- Message routing after restore
- Trust evolution after restore

**Existing Features to Test**:
- Message routing (should work after restore)
- Trust evolution (should continue correctly)
- Network topology operations (should work after restore)

## Request

Please help me:
1. Review the current network serialization implementation
2. Guide me through completing trust_history and message_history serialization
3. Help decide on message history serialization strategy
4. Ensure network state serialization follows COSM architecture
5. Verify integration points won't break existing functionality
6. Help me write comprehensive tests
7. Ensure we're meeting acceptance criteria
8. Help me document the serialization format

Let's start by reviewing the current network serialization code and then proceed with completing the implementation.
```

---

## Daily Check-in Prompt (Shorter Version)

```
## Phase {NUMBER} Daily Check-in

**Yesterday's Progress**:
- Completed: {What was done}
- Tests: {Test status}
- Issues: {Any issues}

**Today's Plan**:
- Task: {Main task}
- Goals: {Specific goals}

**Questions/Blockers**:
{Any questions or blockers}

**Integration Concerns**:
{Any integration points to verify}

Please review and help me proceed.
```

---

## Issue Resolution Prompt

```
## Phase {NUMBER} - Issue Encountered

**Issue Description**:
{Clear description of the issue}

**Context**:
- Task: {Which task}
- What was working: {What was working before}
- What broke: {What's not working now}
- Error messages: {Any error messages}

**Attempted Solutions**:
1. {Solution attempt 1}
2. {Solution attempt 2}

**Current State**:
{Current code/implementation state}

**Questions**:
{Specific questions about the issue}

Please help me:
1. Understand the root cause
2. Identify the best solution
3. Implement the fix
4. Test the fix
5. Ensure no regressions
```

---

## Design Decision Prompt

```
## Phase {NUMBER} - Design Decision Needed

**Decision Required**:
{What decision needs to be made}

**Context**:
- Task: {Which task}
- Current implementation: {Current state}
- Options: {Available options}

**Option 1**: {Description}
- Pros: {Pros}
- Cons: {Cons}
- Implementation effort: {Effort}

**Option 2**: {Description}
- Pros: {Pros}
- Cons: {Cons}
- Implementation effort: {Effort}

**Option 3**: {Description}
- Pros: {Pros}
- Cons: {Cons}
- Implementation effort: {Effort}

**Constraints**:
- {Constraint 1}
- {Constraint 2}

**COSM Architecture Alignment**:
{How each option aligns with COSM architecture}

**Recommendation Request**:
Please help me:
1. Evaluate each option against COSM architecture
2. Consider long-term implications
3. Recommend the best approach
4. Help implement the chosen option
```

---

## Integration Verification Prompt

```
## Phase {NUMBER} - Integration Verification

**Phase**: {Phase name}
**Task**: {Current task}

**Integration Points to Verify**:
1. {Component 1} ↔ {Component 2}
2. {Component 3} ↔ {Component 4}

**Current Implementation**:
{Description of what was implemented}

**Existing Code to Test With**:
- {Feature 1}
- {Feature 2}

**Test Scenarios**:
1. {Scenario 1}
2. {Scenario 2}

**Concerns**:
{Any concerns about integration}

Please help me:
1. Identify all integration points
2. Create test scenarios
3. Verify integration works
4. Catch any breaking changes early
5. Ensure backward compatibility
```

---

## Phase Completion Review Prompt

```
## Phase {NUMBER} - Completion Review

**Phase**: {Phase name}

**Completion Status**:
- Tasks: X / Y complete
- Acceptance Criteria: X / Y met
- Tests: X / Y passing
- Documentation: {Status}

**Implementation Summary**:
{Summary of what was implemented}

**Key Features**:
- {Feature 1}
- {Feature 2}

**Integration Points Verified**:
- {Point 1}
- {Point 2}

**Known Issues**:
{Any known issues or limitations}

**Deviations from Plan**:
{Any deviations and rationale}

**Next Phase Readiness**:
- Dependencies satisfied: {Yes/No}
- Integration verified: {Yes/No}
- Tests passing: {Yes/No}

Please help me:
1. Review all tasks and acceptance criteria
2. Verify all integration points
3. Run comprehensive tests
4. Review documentation
5. Identify any gaps or issues
6. Confirm readiness for next phase
7. Create phase completion summary
```

---

## Testing Prompt

```
## Phase {NUMBER} - Testing Assistance

**Task**: {Current task}
**Feature**: {Feature being tested}

**Test Requirements**:
- Unit tests: {What needs unit testing}
- Integration tests: {What needs integration testing}
- Edge cases: {Edge cases to test}
- Performance: {Performance requirements}

**Current Test Status**:
- Tests written: X / Y
- Tests passing: X / Y
- Coverage: X%

**Test Scenarios**:
1. {Scenario 1}
2. {Scenario 2}

**Issues Found**:
{Any test failures or issues}

Please help me:
1. Identify all test cases needed
2. Write comprehensive tests
3. Fix any test failures
4. Improve test coverage
5. Test edge cases
6. Verify test quality
```

---

## Documentation Prompt

```
## Phase {NUMBER} - Documentation

**Task**: {Current task}
**Feature**: {Feature being documented}

**Documentation Needed**:
- Code documentation: {Status}
- API documentation: {Status}
- Examples: {Status}
- Phase status: {Status}

**Current Documentation**:
{What's already documented}

**Documentation Gaps**:
{What's missing}

Please help me:
1. Review existing documentation
2. Identify gaps
3. Write missing documentation
4. Create examples
5. Update phase status
6. Ensure documentation quality
```

---

## Usage Guidelines

### When to Use Each Prompt

1. **Standard Phase Prompt**: Start of each work session
2. **Daily Check-in**: Quick daily updates
3. **Issue Resolution**: When encountering blockers
4. **Design Decision**: When need to make architectural decisions
5. **Integration Verification**: Before completing tasks
6. **Phase Completion Review**: Before marking phase complete
7. **Testing**: When writing or fixing tests
8. **Documentation**: When documenting features

### Customization Tips

1. **Be Specific**: Fill in all relevant details
2. **Be Honest**: Include blockers and issues
3. **Be Clear**: State what you need help with
4. **Be Proactive**: Include integration concerns
5. **Be Complete**: Include all relevant context

### Best Practices

1. **Use Daily**: Start each session with a prompt
2. **Update Regularly**: Update status as you work
3. **Be Detailed**: More context = better help
4. **Track Progress**: Update completion status
5. **Document Decisions**: Record all decisions made

---

## Prompt Checklist

Before sending a prompt, ensure:

- [ ] Phase number and name included
- [ ] Current status clearly stated
- [ ] Today's objectives specific
- [ ] Blockers and questions listed
- [ ] Integration points identified
- [ ] Context sufficient for AI to help
- [ ] Request clear and actionable

---

## Example Workflow

### Morning Session Start

1. Open phase status document
2. Review previous work
3. Fill out standard phase prompt
4. Send to AI
5. Review AI's guidance
6. Plan day's work
7. Start implementation

### During Work

1. Test incrementally
2. Update status as you go
3. Use issue resolution prompt if blocked
4. Use integration verification prompt before completing tasks

### End of Day

1. Update phase status document
2. Run all tests
3. Update completion status
4. Plan next day
5. Use daily check-in prompt if needed

### Before Phase Completion

1. Use phase completion review prompt
2. Verify all acceptance criteria
3. Run comprehensive tests
4. Complete documentation
5. Get final approval
6. Mark phase complete

---

## Success Tips

1. **Be Consistent**: Use prompts regularly
2. **Be Detailed**: More context helps
3. **Be Proactive**: Identify issues early
4. **Be Organized**: Track everything
5. **Be Patient**: Take time to do it right

---

## Notes

- Customize prompts for your needs
- Add phase-specific sections as needed
- Update based on what works
- Keep prompts focused and actionable
- Use prompts to maintain momentum
