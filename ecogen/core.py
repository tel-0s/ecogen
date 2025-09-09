"""
Ecological Generative System (EGS) - Python Implementation

Based on Isaac Karth's dissertation "Recomposing Procgen" Chapter 12,
this implements an ecological approach to procedural generation using
a blackboard architecture with design moves and an orchestrator.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Callable, Iterator, Tuple, Union
from dataclasses import dataclass, field
import random
import copy
import hashlib
import json


@dataclass
class Fact:
    """Represents an (arti)fact on the blackboard - a piece of generated data."""
    predicate: str
    args: Tuple[Any, ...]

    def __post_init__(self):
        if not isinstance(self.args, tuple):
            self.args = tuple(self.args) if hasattr(self.args, '__iter__') and not isinstance(self.args, str) else (self.args,)

    def __str__(self) -> str:
        if len(self.args) == 0:
            return f"{self.predicate}"
        return f"({self.predicate} {' '.join(str(arg) for arg in self.args)})"

    def __repr__(self) -> str:
        return f"Fact('{self.predicate}', {self.args})"


class Query:
    """Represents a query pattern for matching facts on the blackboard."""

    def __init__(self, pattern: Union[str, List[Union[str, Any]]]):
        if isinstance(pattern, str):
            self.predicate = pattern
            self.args = []
        else:
            self.predicate = pattern[0]
            self.args = pattern[1:] if len(pattern) > 1 else []

    def matches(self, fact: Fact, bindings: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Check if this query matches a fact, returning variable bindings if successful."""
        if bindings is None:
            bindings = {}

        new_bindings = bindings.copy()

        if self.predicate != fact.predicate:
            return None

        if len(self.args) != len(fact.args):
            return None

        for query_arg, fact_arg in zip(self.args, fact.args):
            if isinstance(query_arg, str) and query_arg.startswith('?'):
                var_name = query_arg[1:]  # Remove the '?' prefix
                if var_name in new_bindings:
                    if new_bindings[var_name] != fact_arg:
                        return None
                else:
                    new_bindings[var_name] = fact_arg
            elif query_arg != fact_arg:
                return None

        return new_bindings


class Blackboard:
    """Central shared data repository that holds all (arti)facts."""

    def __init__(self):
        self.facts: List[Fact] = []

    def add_fact(self, fact: Fact) -> None:
        """Add a new fact to the blackboard."""
        self.facts.append(fact)

    def add_facts(self, facts: List[Fact]) -> None:
        """Add multiple facts to the blackboard."""
        self.facts.extend(facts)

    def query(self, query: Query) -> Iterator[Dict[str, Any]]:
        """Execute a query against the blackboard, yielding all matching bindings."""
        for fact in self.facts:
            bindings = query.matches(fact)
            if bindings is not None:
                yield bindings

    def query_one(self, query: Query) -> Optional[Dict[str, Any]]:
        """Execute a query and return the first matching binding, if any."""
        for binding in self.query(query):
            return binding
        return None

    def has_fact(self, predicate: str, *args) -> bool:
        """Check if a specific fact exists on the blackboard."""
        target_fact = Fact(predicate, args)
        return any(fact.predicate == target_fact.predicate and fact.args == target_fact.args
                  for fact in self.facts)

    def get_facts(self, predicate: Optional[str] = None) -> List[Fact]:
        """Get all facts, optionally filtered by predicate."""
        if predicate is None:
            return self.facts.copy()
        return [fact for fact in self.facts if fact.predicate == predicate]

    def __str__(self) -> str:
        return f"Blackboard({len(self.facts)} facts)"

    def __repr__(self) -> str:
        facts_str = '\n  '.join(str(fact) for fact in self.facts)
        return f"Blackboard:\n  {facts_str}"

    def get_state_hash(self) -> str:
        """Get a deterministic hash of the current blackboard state."""
        # Create a sorted, serializable representation of all facts
        fact_tuples = []
        for fact in self.facts:
            # Convert fact to a serializable tuple
            fact_tuple = (fact.predicate, fact.args)
            fact_tuples.append(fact_tuple)

        # Sort facts for deterministic ordering
        fact_tuples.sort()

        # Create hash from serialized state
        state_json = json.dumps(fact_tuples, sort_keys=True, default=str)
        return hashlib.md5(state_json.encode()).hexdigest()

    def get_state_seed(self) -> int:
        """Get a deterministic integer seed based on blackboard state."""
        hash_str = self.get_state_hash()
        # Convert first 8 characters of hash to integer
        return int(hash_str[:8], 16)


class DesignMove(ABC):
    """Abstract base class for design moves - the organisms of the ecosystem."""

    def __init__(self, name: str, priority: float = 1.0):
        self.name = name
        self.priority = priority

    @abstractmethod
    def sensory_query(self, blackboard: Blackboard) -> Iterator[Dict[str, Any]]:
        """
        The sensory query - find patterns of facts this move can operate on.
        Yields dictionaries of variable bindings for each match.
        """
        pass

    @abstractmethod
    def execute(self, bindings: Dict[str, Any], blackboard: Blackboard) -> List[Fact]:
        """
        The transformation execution function - generate new facts.
        Takes the bound data from a successful query and returns new facts.
        """
        pass

    def is_executable(self, blackboard: Blackboard) -> bool:
        """Check if this design move can be executed given the current blackboard state."""
        try:
            next(self.sensory_query(blackboard))
            return True
        except StopIteration:
            return False

    def get_all_bindings(self, blackboard: Blackboard) -> List[Dict[str, Any]]:
        """Get all possible variable bindings for this move."""
        return list(self.sensory_query(blackboard))

    def __str__(self) -> str:
        return f"DesignMove({self.name}, priority={self.priority})"

    def __repr__(self) -> str:
        return self.__str__()


@dataclass
class ExecutableMove:
    """Represents a design move with specific variable bindings ready for execution."""
    move: DesignMove
    bindings: Dict[str, Any]

    def execute(self, blackboard: Blackboard) -> List[Fact]:
        """Execute this move with its bound variables."""
        return self.move.execute(self.bindings, blackboard)


class SelectionStrategy(ABC):
    """Abstract base class for move selection strategies."""

    @abstractmethod
    def select(self, executable_moves: List[ExecutableMove], blackboard: Blackboard) -> Optional[ExecutableMove]:
        """Select which executable move to run next."""
        pass


class RandomSelectionStrategy(SelectionStrategy):
    """Select moves randomly."""

    def __init__(self, seed: Optional[int] = None):
        self.random = random.Random(seed)

    def select(self, executable_moves: List[ExecutableMove], blackboard: Blackboard) -> Optional[ExecutableMove]:
        if not executable_moves:
            return None
        return self.random.choice(executable_moves)


class PrioritySelectionStrategy(SelectionStrategy):
    """Select moves based on priority, with random tiebreaking."""

    def __init__(self, seed: Optional[int] = None):
        self.random = random.Random(seed)

    def select(self, executable_moves: List[ExecutableMove], blackboard: Blackboard) -> Optional[ExecutableMove]:
        if not executable_moves:
            return None

        # Find the highest priority
        max_priority = max(move.move.priority for move in executable_moves)

        # Filter to only the highest priority moves
        highest_priority_moves = [move for move in executable_moves if move.move.priority == max_priority]

        # Random selection among highest priority
        return self.random.choice(highest_priority_moves)


class DeterministicSelectionStrategy(SelectionStrategy):
    """
    Deterministic selection strategy that uses blackboard state hashing.

    This ensures that given the same initial conditions and design moves,
    the generator will always produce the same output. The selection is
    based on hashing the current blackboard state to seed the choice.
    """

    def __init__(self, base_seed: int = 0):
        self.base_seed = base_seed

    def select(self, executable_moves: List[ExecutableMove], blackboard: Blackboard) -> Optional[ExecutableMove]:
        if not executable_moves:
            return None

        # Get deterministic seed from blackboard state
        state_seed = blackboard.get_state_seed()
        combined_seed = self.base_seed ^ state_seed  # Combine with base seed

        # Create a temporary random generator with the deterministic seed
        rng = random.Random(combined_seed)

        # Create a stable ordering of moves for deterministic selection
        # Sort by move name and binding values to ensure consistent ordering
        stable_moves = []
        for move in executable_moves:
            # Create a stable sort key from move name and bindings
            binding_key = json.dumps(move.bindings, sort_keys=True, default=str)
            sort_key = (move.move.name, binding_key)
            stable_moves.append((sort_key, move))

        # Sort for deterministic ordering
        stable_moves.sort(key=lambda x: x[0])

        # Select using the seeded random generator
        selected_pair = rng.choice(stable_moves)
        return selected_pair[1]


class DeterministicPrioritySelectionStrategy(SelectionStrategy):
    """
    Deterministic priority-based selection with deterministic tiebreaking.

    Selects highest priority moves first, but uses blackboard state hashing
    for deterministic tiebreaking when multiple moves have the same priority.
    """

    def __init__(self, base_seed: int = 0):
        self.base_seed = base_seed

    def select(self, executable_moves: List[ExecutableMove], blackboard: Blackboard) -> Optional[ExecutableMove]:
        if not executable_moves:
            return None

        # Find the highest priority
        max_priority = max(move.move.priority for move in executable_moves)

        # Filter to only the highest priority moves
        highest_priority_moves = [move for move in executable_moves if move.move.priority == max_priority]

        if len(highest_priority_moves) == 1:
            return highest_priority_moves[0]

        # Use deterministic selection for tiebreaking
        deterministic_selector = DeterministicSelectionStrategy(self.base_seed)
        return deterministic_selector.select(highest_priority_moves, blackboard)


class Orchestrator:
    """The central control loop that manages the execution of design moves."""

    def __init__(self,
                 blackboard: Blackboard,
                 design_moves: List[DesignMove],
                 selection_strategy: Optional[SelectionStrategy] = None,
                 max_iterations: int = 1000):
        self.blackboard = blackboard
        self.design_moves = design_moves
        self.selection_strategy = selection_strategy or RandomSelectionStrategy()
        self.max_iterations = max_iterations
        self.iteration_count = 0
        self.execution_log: List[Tuple[str, Dict[str, Any], List[Fact]]] = []

    def step(self) -> bool:
        """Execute one step of the generation process. Returns True if a move was executed."""
        # 1. Filtering: Find all executable moves
        executable_moves = []
        for move in self.design_moves:
            for bindings in move.sensory_query(self.blackboard):
                executable_moves.append(ExecutableMove(move, bindings))

        if not executable_moves:
            return False  # No moves can be executed

        # 2. Selection: Choose which move to execute
        selected_move = self.selection_strategy.select(executable_moves, self.blackboard)
        if selected_move is None:
            return False

        # 3. Execution: Run the selected move
        new_facts = selected_move.execute(self.blackboard)

        # 4. Update: Add new facts to the blackboard
        self.blackboard.add_facts(new_facts)

        # Log the execution
        self.execution_log.append((selected_move.move.name, selected_move.bindings, new_facts))

        return True

    def run(self, max_steps: Optional[int] = None) -> None:
        """Run the generation process until no more moves can be executed or max steps reached."""
        steps = max_steps or self.max_iterations

        for i in range(steps):
            self.iteration_count += 1
            if not self.step():
                break  # No more executable moves

    def reset(self) -> None:
        """Reset the orchestrator state (but not the blackboard)."""
        self.iteration_count = 0
        self.execution_log.clear()

    def get_execution_summary(self) -> str:
        """Get a summary of the execution log."""
        summary = f"Executed {len(self.execution_log)} moves in {self.iteration_count} iterations:\n"
        for i, (move_name, bindings, new_facts) in enumerate(self.execution_log):
            summary += f"  {i+1}. {move_name} with {bindings} -> {len(new_facts)} new facts\n"
        return summary


class EcologicalGenerator:
    """Main interface for the Ecological Generative System."""

    def __init__(self, selection_strategy: Optional[SelectionStrategy] = None):
        self.blackboard = Blackboard()
        self.design_moves: List[DesignMove] = []
        self.selection_strategy = selection_strategy or RandomSelectionStrategy()
        self.orchestrator: Optional[Orchestrator] = None

    def add_design_move(self, move: DesignMove) -> None:
        """Add a design move to the system."""
        self.design_moves.append(move)

    def add_initial_facts(self, facts: List[Fact]) -> None:
        """Add initial facts to seed the generation process."""
        self.blackboard.add_facts(facts)

    def generate(self, max_steps: Optional[int] = None) -> Blackboard:
        """Run the generation process and return the final blackboard state."""
        self.orchestrator = Orchestrator(
            self.blackboard,
            self.design_moves,
            self.selection_strategy,
            max_steps or 1000
        )
        self.orchestrator.run(max_steps)
        return self.blackboard

    def step(self) -> bool:
        """Execute a single generation step. Returns True if a move was executed."""
        if self.orchestrator is None:
            self.orchestrator = Orchestrator(self.blackboard, self.design_moves, self.selection_strategy)
        return self.orchestrator.step()

    def reset(self) -> None:
        """Reset the entire system."""
        self.blackboard = Blackboard()
        if self.orchestrator:
            self.orchestrator.reset()

    def get_facts(self, predicate: Optional[str] = None) -> List[Fact]:
        """Get facts from the blackboard."""
        return self.blackboard.get_facts(predicate)

    def render(self, renderer: Callable[[Blackboard], Any]) -> Any:
        """Apply a renderer function to the current blackboard state."""
        return renderer(self.blackboard)
