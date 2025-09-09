# EcoGen - Ecological Generative System

[![Python Version](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/tests-pytest-green.svg)](https://docs.pytest.org/)

A Python implementation of the Ecological Generative System (EGS) architecture described in Isaac Karth's dissertation "Recomposing Procgen" (Chapter 12). This library provides a flexible, modular alternative to rigid pipeline-based procedural generation.

## Overview

Instead of fixed, linear pipelines, EcoGen models generation as an ecosystem of independent "design moves" that operate on a shared blackboard of facts. This approach enables:

- **Flexible execution order** - No predefined sequence of operations
- **Modular design** - Easy to add, remove, or modify generation steps  
- **Complex interdependencies** - Handles circular and non-linear relationships
- **Mixed-initiative generation** - Humans or AI can participate by adding facts or selecting moves
- **Dynamic systems** - Supports modification during generation

## Core Architecture

The system consists of three main components:

### 1. Blackboard
The central data repository that stores all generated facts (artifacts). Facts are simple predicate-argument structures like `(planet Earth)` or `(distance Earth Mars 50)`.

### 2. Design Moves
Self-contained generative operations with two parts:
- **Sensory Query**: Searches the blackboard for patterns of facts to operate on
- **Execution Function**: Takes matched data and produces new facts

### 3. Orchestrator  
Manages the generation cycle by:
1. Finding executable design moves (those whose queries match current facts)
2. Selecting which move to execute next
3. Running the move and adding new facts to the blackboard
4. Repeating until no more moves can execute

## Quick Start

```python
from ecogen import DesignMove, Fact, Query, EcologicalGenerator

# Define a simple design move
class CreatePlanetMove(DesignMove):
    def __init__(self):
        super().__init__("create-planet", priority=5.0)
        self.planet_count = 0
    
    def sensory_query(self, blackboard):
        # Only create planets if we have fewer than 3
        if len(blackboard.get_facts("planet")) < 3:
            yield {"create": True}
    
    def execute(self, bindings, blackboard):
        planet_name = f"planet_{self.planet_count}"
        self.planet_count += 1
        return [Fact("planet", (planet_name,))]

# Create and run generator
generator = EcologicalGenerator()
generator.add_design_move(CreatePlanetMove())

# Generate and view results
blackboard = generator.generate()
for fact in blackboard.facts:
    print(fact)  # Output: (planet planet_0), (planet planet_1), (planet planet_2)
```

## Examples

### Elite Galaxy Generation

The library includes a complete reimplementation of the classic Elite galaxy generator using the ecological approach:

```python
from elite_example import create_elite_generator, render_galaxy

# Create an Elite-style generator
generator = create_elite_generator(use_starter_planet=True)

# Generate a galaxy
blackboard = generator.generate(max_steps=50)

# Render the results
print(render_galaxy(blackboard))
```

This demonstrates how the rigid Elite pipeline (seed → coordinates → government → economy) can be refactored into flexible design moves that can execute in any order as their dependencies become available.

### Simple World Building

```python
from demo import create_simple_world_generator, render_simple_world

# Create a world generator
generator = create_simple_world_generator()

# Generate step by step
for step in range(10):
    if not generator.step():
        break
    print(f"Step {step + 1}: {len(generator.blackboard.facts)} facts")

# View the result
print(render_simple_world(generator.blackboard))
```

## Key Classes

### Fact
Represents a piece of generated data on the blackboard:
```python
fact = Fact("distance", ("Earth", "Mars", 50))
print(fact)  # Output: (distance Earth Mars 50)
```

### Query
Pattern for matching facts with variable binding:
```python
query = Query(["planet", "?name"])  # Matches any planet, binds name
bindings = list(blackboard.query(query))  # [{"name": "Earth"}, {"name": "Mars"}]
```

### DesignMove
Base class for generation operations:
```python
class MyMove(DesignMove):
    def sensory_query(self, blackboard):
        # Yield variable bindings for facts this move can process
        for binding in blackboard.query(Query(["planet", "?name"])):
            yield binding
    
    def execute(self, bindings, blackboard):
        # Return new facts to add to blackboard
        planet_name = bindings["name"]
        return [Fact("planet-size", (planet_name, "medium"))]
```

### Selection Strategies

Control which executable move runs next:

```python
from ecogen import (RandomSelectionStrategy, PrioritySelectionStrategy,
                   DeterministicSelectionStrategy, DeterministicPrioritySelectionStrategy)

# Random selection
generator = EcologicalGenerator(RandomSelectionStrategy(seed=42))

# Priority-based selection (higher priority moves run first)
generator = EcologicalGenerator(PrioritySelectionStrategy(seed=42))

# Deterministic selection (same seed always produces identical results)
generator = EcologicalGenerator(DeterministicSelectionStrategy(base_seed=42))

# Deterministic priority-based selection with deterministic tiebreaking
generator = EcologicalGenerator(DeterministicPrioritySelectionStrategy(base_seed=42))
```

### Deterministic Execution

EcoGen supports truly deterministic generation where the same initial conditions and seed will always produce identical results. This is achieved through blackboard state hashing as described in Karth's design notes:

```python
# Create two generators with the same deterministic strategy
gen1 = EcologicalGenerator(DeterministicSelectionStrategy(base_seed=123))
gen2 = EcologicalGenerator(DeterministicSelectionStrategy(base_seed=123))

# Add the same design moves to both
gen1.add_design_move(MyMove())
gen2.add_design_move(MyMove())

# Both will produce identical results
result1 = gen1.generate()
result2 = gen2.generate()
# result1.facts == result2.facts  # True
```

**Important**: For true determinism, design moves must derive their randomness from the blackboard state rather than using global random functions:

```python
# Non-deterministic (uses global random state)
def bad_execute(self, bindings, blackboard):
    value = random.randint(1, 100)  # BAD: Non-deterministic
    return [Fact("random-value", (value,))]

# Deterministic (uses blackboard state)
def good_execute(self, bindings, blackboard):
    state_seed = blackboard.get_state_seed()
    rng = random.Random(state_seed + some_offset)
    value = rng.randint(1, 100)  # GOOD: Deterministic
    return [Fact("random-value", (value,))]
```

## Advanced Features

### Step-by-step Execution
```python
generator = EcologicalGenerator()
# ... add moves ...

while generator.step():
    print(f"Facts: {len(generator.blackboard.facts)}")
    # Examine state, add facts, or modify moves
```

### Custom Renderers
```python
def my_renderer(blackboard):
    planets = blackboard.get_facts("planet")
    return f"Generated {len(planets)} planets"

result = generator.render(my_renderer)
```

### Execution Logging
```python
generator.generate()
if generator.orchestrator:
    print(generator.orchestrator.get_execution_summary())
```

## Comparison to Pipeline Approach

| Pipeline | Ecological |
|----------|------------|
| Fixed execution order | Dynamic, opportunistic execution |
| Rigid dependencies | Flexible interdependencies |
| Hard to modify | Modular, easy to extend |
| Sequential processing | Parallel possibility discovery |
| Author-driven | Data-driven |

## Use Cases

- **Game World Generation**: Complex worlds with interdependent systems
- **Story Generation**: Narrative elements that can influence each other
- **Mixed-Initiative Tools**: Human-AI collaborative generation
- **Meta-Generation**: Building generators that create other generators
- **Dynamic Content**: Systems that evolve during runtime

## Installation

### From Source

```bash
git clone https://github.com/your-username/ecogen.git
cd ecogen
pip install -e .
```

### For Development

```bash
git clone https://github.com/your-username/ecogen.git
cd ecogen
pip install -e ".[dev]"
```

## Requirements

- Python 3.7+
- No external dependencies (uses only standard library)

## Running the Examples

### From Command Line (after installation)

```bash
# Run Elite galaxy generation example
ecogen-elite --help
ecogen-elite --deterministic --seed 123
ecogen-elite --compare

# Run story generation example  
ecogen-story --help
ecogen-story --deterministic --multiple 3
```

### From Python Scripts

```bash
# Run examples directly
python -m examples.elite_example --deterministic --seed 123
python -m examples.story_example --deterministic --multiple 3

# Run the main demo
python -m examples.demo
```

### Import and Use in Your Code

```python
from ecogen import EcologicalGenerator, DesignMove, Fact, Query
# ... your code here
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=ecogen

# Run specific test file
pytest tests/test_core.py
```

### Code Formatting

```bash
# Format code
black ecogen/ examples/ tests/

# Check formatting
black --check ecogen/ examples/ tests/

# Lint code  
flake8 ecogen/ examples/ tests/
```

### Package Structure

```
ecogen/
├── ecogen/           # Main package
│   ├── __init__.py   # Package exports
│   └── core.py       # Core EGS implementation
├── examples/         # Example applications
│   ├── elite_example.py    # Elite galaxy generation
│   ├── story_example.py    # Story generation
│   └── demo.py            # Basic demo
├── tests/            # Test suite
│   ├── test_core.py       # Core functionality tests
│   └── test_examples.py   # Example tests
├── docs/             # Documentation
├── README.md         # This file
├── pyproject.toml    # Package configuration
├── setup.py          # Setup script
├── requirements.txt  # Development dependencies
└── LICENSE          # MIT license
```

### Command Line Options

Both example applications support several command-line options:

**Elite Example (`ecogen-elite`):**
- `--deterministic, -d`: Use deterministic execution (same seed produces identical results)
- `--seed, -s SEED`: Set the seed for generation (default: 42)
- `--no-starter`: Generate without the starter planet
- `--max-steps STEPS`: Set maximum generation steps (default: 50)
- `--compare, -c`: Compare deterministic vs non-deterministic runs side-by-side
- `--verbose, -v`: Show detailed execution log

**Story Example (`ecogen-story`):**
- `--deterministic, -d`: Use deterministic execution
- `--seed, -s SEED`: Set the seed for generation (default: 42)
- `--max-steps STEPS`: Set maximum generation steps (default: 30)
- `--multiple, -m COUNT`: Generate multiple stories (default: 1)
- `--verbose, -v`: Show detailed execution log

## License

This implementation is based on the research described in Isaac Karth's dissertation "Recomposing Procgen". Please cite appropriately if using for academic purposes.

## Contributing

This is a research implementation demonstrating the EGS architecture. Extensions and improvements are welcome, particularly:

- Additional selection strategies
- More sophisticated query patterns  
- Performance optimizations
- Additional examples and use cases