# COSM_RPG: Cognitive Society Framework

A complete implementation of the COSM (Cognitive Society) framework for composing, understanding, and harnessing emergent intelligence through recursive assembly of cognitive units.

## Architecture

COSM_RPG is built on three foundational pillars:

1. **Environment**: Maintains authoritative state and processes agent interactions through reality functions
2. **Agents**: Atomic units of intelligence with internal models of reality
3. **Network Topology**: Defines and constrains information flow between agents

## Core Principles

- **Survival Pressure**: Lifepoints serve as the fundamental harmonic driving all agent behavior
- **Information as Substrate**: Intelligence manifests through information exchange and model updates
- **Recursive Composition**: Cognitive societies can be composed hierarchically
- **Emergent Intelligence**: Macro-level intelligence emerges from micro-level interactions

## Project Structure

```
COSM_RPG/
├── cosm/                    # Core COSM framework
│   ├── core/               # Foundational primitives
│   ├── execution/           # Execution engine
│   ├── output/              # Output specification & retrieval
│   ├── monitoring/          # Global & local monitoring
│   ├── control/             # Intervention & execution control
│   └── applications/       # COSM applications (game modes)
├── tests/                   # Test suite
└── examples/                # Example configurations
```

## Quick Start

```python
from cosm.core.cosm import COSM
from cosm.applications.debate_consensus import create_debate_consensus_cosm

# Create a COSM application
config = {
    'problem': 'How can we design sustainable energy systems?',
    'num_agents': 10,
    'output_type': 'consensus',
    'validation_requirements': {'consensus_threshold': 0.7}
}

cosm = create_debate_consensus_cosm(config)

# Run the COSM
result = await cosm.run(max_timesteps=100)

# Access output
print(f"Consensus reached: {result.output.value}")
print(f"Confidence: {result.output.confidence}")
```

## Migration from Existing Codebase

This framework is designed to import and adapt code from the existing debate simulation platform:

- **Agent System**: `agents/base.py` → `cosm/core/agent.py`
- **Game Mechanics**: `game_modes/*` → `cosm/applications/*`
- **Memory System**: `agents/memory/*` → Integrated into Agent model
- **Intelligence Assessment**: `game_modes/intelligence_assessment.py` → COSM application
- **Experiments**: `experiments/*` → COSM applications with output specs

## Documentation

See `COSM_TRANSFORMATION_PLAN.md` for the complete transformation roadmap.

