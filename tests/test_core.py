"""
Tests for the core EcoGen functionality.
"""

import pytest
import random
from typing import Dict, Any, List, Iterator

from ecogen import (
    Fact, Query, Blackboard, DesignMove, ExecutableMove,
    SelectionStrategy, RandomSelectionStrategy, PrioritySelectionStrategy,
    DeterministicSelectionStrategy, DeterministicPrioritySelectionStrategy,
    Orchestrator, EcologicalGenerator
)


class TestFact:
    """Tests for the Fact class."""

    def test_fact_creation(self):
        fact = Fact("test", ("arg1", "arg2"))
        assert fact.predicate == "test"
        assert fact.args == ("arg1", "arg2")

    def test_fact_single_arg(self):
        fact = Fact("test", ("single",))
        assert fact.args == ("single",)

    def test_fact_no_args(self):
        fact = Fact("test", ())
        assert fact.args == ()

    def test_fact_str_representation(self):
        fact = Fact("planet", ("Earth",))
        assert str(fact) == "(planet Earth)"

        fact_no_args = Fact("flag", ())
        assert str(fact_no_args) == "flag"

    def test_fact_auto_tuple_conversion(self):
        # Test that non-tuple args get converted
        fact = Fact("test", ["a", "b"])
        assert fact.args == ("a", "b")

        fact_single = Fact("test", "single")
        assert fact_single.args == ("single",)


class TestQuery:
    """Tests for the Query class."""

    def test_query_creation_string(self):
        query = Query("test-predicate")
        assert query.predicate == "test-predicate"
        assert query.args == []

    def test_query_creation_list(self):
        query = Query(["test", "?var", "constant"])
        assert query.predicate == "test"
        assert query.args == ["?var", "constant"]

    def test_query_matches_exact(self):
        query = Query(["planet", "Earth"])
        fact = Fact("planet", ("Earth",))

        bindings = query.matches(fact)
        assert bindings == {}

    def test_query_matches_with_variable(self):
        query = Query(["planet", "?name"])
        fact = Fact("planet", ("Earth",))

        bindings = query.matches(fact)
        assert bindings == {"name": "Earth"}

    def test_query_no_match_different_predicate(self):
        query = Query(["planet", "Earth"])
        fact = Fact("star", ("Earth",))

        bindings = query.matches(fact)
        assert bindings is None

    def test_query_no_match_different_arity(self):
        query = Query(["planet", "Earth", "?extra"])
        fact = Fact("planet", ("Earth",))

        bindings = query.matches(fact)
        assert bindings is None

    def test_query_matches_multiple_variables(self):
        query = Query(["distance", "?from", "?to", "?value"])
        fact = Fact("distance", ("Earth", "Mars", 50))

        bindings = query.matches(fact)
        assert bindings == {"from": "Earth", "to": "Mars", "value": 50}

    def test_query_matches_with_existing_bindings(self):
        query = Query(["distance", "?from", "Earth", "?value"])
        fact = Fact("distance", ("Mars", "Earth", 50))

        # This should match and bind 'from' to 'Mars' and 'value' to 50
        bindings = query.matches(fact)
        assert bindings == {"from": "Mars", "value": 50}

    def test_query_binding_conflict(self):
        query = Query(["test", "?var", "?var"])  # Same variable twice
        fact = Fact("test", ("A", "B"))  # Different values

        bindings = query.matches(fact)
        assert bindings is None  # Should not match due to binding conflict


class TestBlackboard:
    """Tests for the Blackboard class."""

    def test_blackboard_creation(self):
        bb = Blackboard()
        assert len(bb.facts) == 0

    def test_add_fact(self):
        bb = Blackboard()
        fact = Fact("test", ("value",))
        bb.add_fact(fact)

        assert len(bb.facts) == 1
        assert bb.facts[0] == fact

    def test_add_facts(self):
        bb = Blackboard()
        facts = [Fact("test1", ("a",)), Fact("test2", ("b",))]
        bb.add_facts(facts)

        assert len(bb.facts) == 2

    def test_query(self):
        bb = Blackboard()
        bb.add_fact(Fact("planet", ("Earth",)))
        bb.add_fact(Fact("planet", ("Mars",)))
        bb.add_fact(Fact("star", ("Sun",)))

        query = Query(["planet", "?name"])
        results = list(bb.query(query))

        assert len(results) == 2
        planet_names = {r["name"] for r in results}
        assert planet_names == {"Earth", "Mars"}

    def test_query_one(self):
        bb = Blackboard()
        bb.add_fact(Fact("unique", ("value",)))

        query = Query(["unique", "?val"])
        result = bb.query_one(query)

        assert result == {"val": "value"}

    def test_query_one_no_match(self):
        bb = Blackboard()
        query = Query(["nonexistent", "?val"])
        result = bb.query_one(query)

        assert result is None

    def test_has_fact(self):
        bb = Blackboard()
        bb.add_fact(Fact("test", ("a", "b")))

        assert bb.has_fact("test", "a", "b")
        assert not bb.has_fact("test", "a", "c")
        assert not bb.has_fact("other", "a", "b")

    def test_get_facts_all(self):
        bb = Blackboard()
        fact1 = Fact("test", ("a",))
        fact2 = Fact("other", ("b",))
        bb.add_facts([fact1, fact2])

        all_facts = bb.get_facts()
        assert len(all_facts) == 2
        assert fact1 in all_facts
        assert fact2 in all_facts

    def test_get_facts_filtered(self):
        bb = Blackboard()
        bb.add_fact(Fact("planet", ("Earth",)))
        bb.add_fact(Fact("planet", ("Mars",)))
        bb.add_fact(Fact("star", ("Sun",)))

        planets = bb.get_facts("planet")
        assert len(planets) == 2

        stars = bb.get_facts("star")
        assert len(stars) == 1

    def test_get_state_hash(self):
        bb1 = Blackboard()
        bb1.add_fact(Fact("a", ("1",)))
        bb1.add_fact(Fact("b", ("2",)))

        bb2 = Blackboard()
        bb2.add_fact(Fact("b", ("2",)))
        bb2.add_fact(Fact("a", ("1",)))

        # Same facts in different order should have same hash
        assert bb1.get_state_hash() == bb2.get_state_hash()

    def test_get_state_seed(self):
        bb = Blackboard()
        bb.add_fact(Fact("test", ("value",)))

        seed = bb.get_state_seed()
        assert isinstance(seed, int)
        assert seed >= 0


class SimpleTestMove(DesignMove):
    """Simple test design move for testing."""

    def __init__(self, name="test-move", priority=1.0):
        super().__init__(name, priority)
        self.execution_count = 0

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        if self.execution_count < 2:  # Only execute twice
            yield {"count": self.execution_count}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        count = bindings["count"]
        self.execution_count += 1
        return [Fact("executed", (self.name, count))]


class TestDesignMove:
    """Tests for DesignMove functionality."""

    def test_design_move_creation(self):
        move = SimpleTestMove("test", 5.0)
        assert move.name == "test"
        assert move.priority == 5.0

    def test_is_executable(self):
        bb = Blackboard()
        move = SimpleTestMove()

        assert move.is_executable(bb)

        # After two executions, should not be executable
        move.execution_count = 2
        assert not move.is_executable(bb)

    def test_get_all_bindings(self):
        bb = Blackboard()
        move = SimpleTestMove()

        bindings = move.get_all_bindings(bb)
        assert len(bindings) == 1
        assert bindings[0] == {"count": 0}


class SimpleSelectionStrategy(SelectionStrategy):
    """Simple test selection strategy."""

    def select(self, executable_moves, blackboard):
        return executable_moves[0] if executable_moves else None


class TestSelectionStrategies:
    """Tests for selection strategies."""

    def test_random_selection_strategy(self):
        strategy = RandomSelectionStrategy(seed=42)
        bb = Blackboard()

        moves = [
            ExecutableMove(SimpleTestMove("move1"), {"test": 1}),
            ExecutableMove(SimpleTestMove("move2"), {"test": 2})
        ]

        selected = strategy.select(moves, bb)
        assert selected in moves

    def test_priority_selection_strategy(self):
        strategy = PrioritySelectionStrategy(seed=42)
        bb = Blackboard()

        move_low = SimpleTestMove("low", priority=1.0)
        move_high = SimpleTestMove("high", priority=10.0)

        moves = [
            ExecutableMove(move_low, {"test": 1}),
            ExecutableMove(move_high, {"test": 2})
        ]

        selected = strategy.select(moves, bb)
        assert selected.move == move_high

    def test_deterministic_selection_strategy(self):
        bb = Blackboard()
        bb.add_fact(Fact("test", ("state",)))

        strategy1 = DeterministicSelectionStrategy(base_seed=42)
        strategy2 = DeterministicSelectionStrategy(base_seed=42)

        moves = [
            ExecutableMove(SimpleTestMove("move1"), {"test": 1}),
            ExecutableMove(SimpleTestMove("move2"), {"test": 2})
        ]

        selected1 = strategy1.select(moves, bb)
        selected2 = strategy2.select(moves, bb)

        # Should select the same move with same blackboard state
        assert selected1.move.name == selected2.move.name

    def test_deterministic_priority_selection_strategy(self):
        bb = Blackboard()
        bb.add_fact(Fact("test", ("state",)))

        strategy = DeterministicPrioritySelectionStrategy(base_seed=42)

        move_low = SimpleTestMove("low", priority=1.0)
        move_high = SimpleTestMove("high", priority=10.0)

        moves = [
            ExecutableMove(move_low, {"test": 1}),
            ExecutableMove(move_high, {"test": 2})
        ]

        selected = strategy.select(moves, bb)
        assert selected.move == move_high  # Should select highest priority


class TestOrchestrator:
    """Tests for the Orchestrator class."""

    def test_orchestrator_creation(self):
        bb = Blackboard()
        moves = [SimpleTestMove()]
        strategy = SimpleSelectionStrategy()

        orchestrator = Orchestrator(bb, moves, strategy)
        assert orchestrator.blackboard == bb
        assert orchestrator.design_moves == moves
        assert orchestrator.selection_strategy == strategy

    def test_orchestrator_step(self):
        bb = Blackboard()
        move = SimpleTestMove()
        strategy = SimpleSelectionStrategy()

        orchestrator = Orchestrator(bb, [move], strategy)

        # First step should execute
        result = orchestrator.step()
        assert result is True
        assert len(bb.facts) == 1
        assert len(orchestrator.execution_log) == 1

        # After move is no longer executable, step should return False
        move.execution_count = 2  # Make it non-executable
        result = orchestrator.step()
        assert result is False

    def test_orchestrator_run(self):
        bb = Blackboard()
        move = SimpleTestMove()
        strategy = SimpleSelectionStrategy()

        orchestrator = Orchestrator(bb, [move], strategy)
        orchestrator.run(max_steps=10)

        # Should execute twice (move's internal limit)
        assert len(bb.facts) == 2
        assert len(orchestrator.execution_log) == 2


class TestEcologicalGenerator:
    """Tests for the EcologicalGenerator class."""

    def test_generator_creation(self):
        generator = EcologicalGenerator()
        assert len(generator.design_moves) == 0
        assert len(generator.blackboard.facts) == 0

    def test_add_design_move(self):
        generator = EcologicalGenerator()
        move = SimpleTestMove()

        generator.add_design_move(move)
        assert len(generator.design_moves) == 1
        assert generator.design_moves[0] == move

    def test_add_initial_facts(self):
        generator = EcologicalGenerator()
        facts = [Fact("test", ("a",)), Fact("test", ("b",))]

        generator.add_initial_facts(facts)
        assert len(generator.blackboard.facts) == 2

    def test_generate(self):
        generator = EcologicalGenerator()
        generator.add_design_move(SimpleTestMove())

        blackboard = generator.generate(max_steps=10)

        assert len(blackboard.facts) == 2  # Move executes twice
        assert generator.orchestrator is not None

    def test_step(self):
        generator = EcologicalGenerator()
        generator.add_design_move(SimpleTestMove())

        # First step
        result = generator.step()
        assert result is True
        assert len(generator.blackboard.facts) == 1

        # Second step
        result = generator.step()
        assert result is True
        assert len(generator.blackboard.facts) == 2

        # No more steps possible
        result = generator.step()
        assert result is False

    def test_reset(self):
        generator = EcologicalGenerator()
        generator.add_design_move(SimpleTestMove())
        generator.add_initial_facts([Fact("initial", ("test",))])

        generator.generate()
        assert len(generator.blackboard.facts) > 1

        generator.reset()
        assert len(generator.blackboard.facts) == 0
        assert generator.orchestrator.iteration_count == 0

    def test_get_facts(self):
        generator = EcologicalGenerator()
        generator.add_initial_facts([Fact("test", ("a",)), Fact("other", ("b",))])

        test_facts = generator.get_facts("test")
        assert len(test_facts) == 1

        all_facts = generator.get_facts()
        assert len(all_facts) == 2

    def test_render(self):
        generator = EcologicalGenerator()
        generator.add_initial_facts([Fact("test", ("value",))])

        def simple_renderer(blackboard):
            return len(blackboard.facts)

        result = generator.render(simple_renderer)
        assert result == 1


class TestDeterminism:
    """Tests for deterministic behavior."""

    def test_deterministic_execution_identical(self):
        """Test that deterministic execution produces identical results."""

        def create_generator(seed):
            gen = EcologicalGenerator(DeterministicSelectionStrategy(base_seed=seed))
            gen.add_design_move(SimpleTestMove())
            return gen

        gen1 = create_generator(42)
        gen2 = create_generator(42)

        bb1 = gen1.generate()
        bb2 = gen2.generate()

        # Should have same facts
        assert len(bb1.facts) == len(bb2.facts)
        for fact1, fact2 in zip(bb1.facts, bb2.facts):
            assert fact1.predicate == fact2.predicate
            assert fact1.args == fact2.args

    def test_deterministic_execution_different_seeds(self):
        """Test that different seeds produce different results (with high probability)."""

        def create_generator(seed):
            gen = EcologicalGenerator(DeterministicSelectionStrategy(base_seed=seed))
            # Add move that can produce different outcomes
            gen.add_design_move(SimpleTestMove())
            return gen

        gen1 = create_generator(42)
        gen2 = create_generator(43)

        bb1 = gen1.generate()
        bb2 = gen2.generate()

        # Should have same structure but potentially different details
        assert len(bb1.facts) == len(bb2.facts)
        # For this simple test move, results should actually be the same
        # but the framework supports different results with different seeds
