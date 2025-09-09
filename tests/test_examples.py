"""
Tests for the examples.
"""

import pytest
import sys
import os

# Add the parent directory to the path so we can import examples
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from examples.elite_example import (
    MakePlanetSeedMove, MakePlanetCoordinatesMove, MakePlanetGovernmentMove,
    MakePlanetEconomyMove, CreateStarterPlanetMove, GenerateTradeRoutesMove,
    create_elite_generator, render_galaxy
)

from examples.story_example import (
    CreateProtagonistMove, CreateSettingMove, IntroduceConflictMove,
    AddAllyMove, CreateObstacleMove, ResolveStoryMove,
    create_story_generator, render_story
)

from ecogen import Blackboard, Fact, DeterministicSelectionStrategy, DeterministicPrioritySelectionStrategy


class TestEliteExample:
    """Tests for the Elite galaxy generation example."""

    def test_make_planet_seed_move(self):
        bb = Blackboard()
        move = MakePlanetSeedMove(max_planets=2)

        # Should be executable when no planets exist
        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2  # planet and planet-seed facts
        assert any(fact.predicate == "planet" for fact in new_facts)
        assert any(fact.predicate == "planet-seed" for fact in new_facts)

    def test_make_planet_coordinates_move(self):
        bb = Blackboard()
        # Add required facts
        bb.add_fact(Fact("planet", ("test_planet",)))
        bb.add_fact(Fact("planet-seed", ("test_planet", 12345)))

        move = MakePlanetCoordinatesMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 1
        assert new_facts[0].predicate == "planet-coordinates"
        assert new_facts[0].args[0] == "test_planet"
        assert isinstance(new_facts[0].args[1], int)  # x coordinate
        assert isinstance(new_facts[0].args[2], int)  # y coordinate

    def test_make_planet_government_move(self):
        bb = Blackboard()
        bb.add_fact(Fact("planet", ("test_planet",)))
        bb.add_fact(Fact("planet-seed", ("test_planet", 12345)))

        move = MakePlanetGovernmentMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 1
        assert new_facts[0].predicate == "planet-government"
        assert new_facts[0].args[1] in move.government_types

    def test_create_starter_planet_move(self):
        bb = Blackboard()
        move = CreateStarterPlanetMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        # Should create multiple facts for the starter planet
        assert len(new_facts) >= 4
        predicates = {fact.predicate for fact in new_facts}
        assert "planet" in predicates
        assert "starter-planet" in predicates

        # Should not be executable again
        assert not move.is_executable(bb)

    def test_generate_trade_routes_move(self):
        bb = Blackboard()
        # Set up two planets with all required properties
        bb.add_facts([
            Fact("planet-coordinates", ("planet1", 0, 0)),
            Fact("planet-economy", ("planet1", "rich-industrial")),
            Fact("planet-coordinates", ("planet2", 10, 10)),
            Fact("planet-economy", ("planet2", "poor-agricultural"))
        ])

        move = GenerateTradeRoutesMove(max_distance=50)

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 1
        assert new_facts[0].predicate == "trade-route"
        assert isinstance(new_facts[0].args[2], int)  # profit value

    def test_create_elite_generator(self):
        generator = create_elite_generator(use_starter_planet=True, deterministic=True)

        assert len(generator.design_moves) == 6  # All moves added
        assert isinstance(generator.selection_strategy, (DeterministicSelectionStrategy, DeterministicPrioritySelectionStrategy))

    def test_elite_generation_deterministic(self):
        """Test that Elite generation is deterministic with same seed."""
        gen1 = create_elite_generator(deterministic=True, seed=42)
        gen2 = create_elite_generator(deterministic=True, seed=42)

        bb1 = gen1.generate(max_steps=30)
        bb2 = gen2.generate(max_steps=30)

        # Should have same number of facts
        assert len(bb1.facts) == len(bb2.facts)

        # Should have same execution logs
        assert len(gen1.orchestrator.execution_log) == len(gen2.orchestrator.execution_log)

    def test_render_galaxy(self):
        bb = Blackboard()
        bb.add_facts([
            Fact("planet", ("test_planet",)),
            Fact("planet-coordinates", ("test_planet", 100, 150)),
            Fact("planet-government", ("test_planet", "democracy")),
            Fact("planet-economy", ("test_planet", "rich-industrial"))
        ])

        rendered = render_galaxy(bb)

        assert "test_planet" in rendered
        assert "100, 150" in rendered
        assert "democracy" in rendered
        assert "rich-industrial" in rendered


class TestStoryExample:
    """Tests for the story generation example."""

    def test_create_protagonist_move(self):
        bb = Blackboard()
        move = CreateProtagonistMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        predicates = {fact.predicate for fact in new_facts}
        assert "protagonist" in predicates
        assert "character-trait" in predicates

        # Should not be executable again
        assert not move.is_executable(bb)

    def test_create_setting_move(self):
        bb = Blackboard()
        move = CreateSettingMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        predicates = {fact.predicate for fact in new_facts}
        assert "setting" in predicates
        assert "atmosphere" in predicates

    def test_introduce_conflict_move(self):
        bb = Blackboard()
        # Set up prerequisites
        bb.add_facts([
            Fact("protagonist", ("Alex",)),
            Fact("character-trait", ("Alex", "brave")),
            Fact("setting", ("ancient forest",))
        ])

        move = IntroduceConflictMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        assert any(fact.predicate == "conflict" for fact in new_facts)
        assert any(fact.predicate == "story-element" for fact in new_facts)

    def test_add_ally_move(self):
        bb = Blackboard()
        bb.add_fact(Fact("conflict", ("dragon terrorizing the land",)))

        move = AddAllyMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        assert any(fact.predicate == "ally" for fact in new_facts)
        assert any(fact.predicate == "story-element" for fact in new_facts)

    def test_create_obstacle_move(self):
        bb = Blackboard()
        bb.add_facts([
            Fact("atmosphere", ("dark forest", "mysterious")),
            Fact("conflict", ("some conflict",))
        ])

        move = CreateObstacleMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        assert any(fact.predicate == "obstacle" for fact in new_facts)
        assert any(fact.predicate == "story-element" for fact in new_facts)

    def test_resolve_story_move(self):
        bb = Blackboard()
        # Set up all prerequisites
        bb.add_facts([
            Fact("protagonist", ("Alex",)),
            Fact("conflict", ("dragon terrorizing the land",)),
            Fact("ally", ("ally_0", "wise mentor"))
        ])

        move = ResolveStoryMove()

        assert move.is_executable(bb)

        bindings = move.get_all_bindings(bb)[0]
        new_facts = move.execute(bindings, bb)

        assert len(new_facts) == 2
        assert any(fact.predicate == "resolution" for fact in new_facts)
        assert any(fact.predicate == "story-element" for fact in new_facts)

    def test_create_story_generator(self):
        generator = create_story_generator(deterministic=True)

        assert len(generator.design_moves) == 6
        assert isinstance(generator.selection_strategy, (DeterministicSelectionStrategy, DeterministicPrioritySelectionStrategy))

    def test_story_generation_deterministic(self):
        """Test that story generation is deterministic with same seed."""
        gen1 = create_story_generator(deterministic=True, seed=42)
        gen2 = create_story_generator(deterministic=True, seed=42)

        bb1 = gen1.generate(max_steps=20)
        bb2 = gen2.generate(max_steps=20)

        # Should have same number of facts
        assert len(bb1.facts) == len(bb2.facts)

        # Should have same execution logs
        assert len(gen1.orchestrator.execution_log) == len(gen2.orchestrator.execution_log)

    def test_render_story(self):
        bb = Blackboard()
        bb.add_facts([
            Fact("protagonist", ("Alex",)),
            Fact("character-trait", ("Alex", "brave")),
            Fact("setting", ("ancient forest",)),
            Fact("atmosphere", ("ancient forest", "mysterious")),
            Fact("conflict", ("dragon terrorizing the land",)),
            Fact("resolution", ("hero triumph",))
        ])

        rendered = render_story(bb)

        assert "Alex" in rendered
        assert "brave" in rendered
        assert "ancient forest" in rendered
        assert "dragon terrorizing the land" in rendered
        assert "hero triumph" in rendered

    def test_complete_story_generation(self):
        """Test generating a complete story."""
        generator = create_story_generator(deterministic=True, seed=42)
        blackboard = generator.generate(max_steps=30)

        # Should have key story elements
        assert len(blackboard.get_facts("protagonist")) > 0
        assert len(blackboard.get_facts("setting")) > 0

        # Should be able to render without errors
        story = render_story(blackboard)
        assert len(story) > 50  # Should be a reasonable length
        assert "GENERATED STORY" in story


class TestExampleIntegration:
    """Integration tests for the examples."""

    def test_elite_example_full_generation(self):
        """Test complete Elite galaxy generation."""
        generator = create_elite_generator(deterministic=True, seed=42)
        blackboard = generator.generate(max_steps=50)

        # Should have planets
        planets = blackboard.get_facts("planet")
        assert len(planets) > 0

        # Should have starter planet
        assert len(blackboard.get_facts("starter-planet")) == 1

        # Each planet should have basic properties
        for planet_fact in planets:
            planet_id = planet_fact.args[0]

            # Should have coordinates (except maybe some edge cases)
            coords = blackboard.get_facts("planet-coordinates")
            planet_coords = [c for c in coords if c.args[0] == planet_id]

            # Most planets should have coordinates
            if planet_id == "starter_planet":
                assert len(planet_coords) == 1  # Starter should definitely have coords

        # Rendering should work
        rendered = render_galaxy(blackboard)
        assert "ELITE GALAXY" in rendered
        assert len(rendered) > 100

    def test_story_example_full_generation(self):
        """Test complete story generation."""
        generator = create_story_generator(deterministic=True, seed=42)
        blackboard = generator.generate(max_steps=30)

        # Should have story elements
        assert len(blackboard.get_facts("protagonist")) > 0
        assert len(blackboard.get_facts("setting")) > 0

        # Rendering should work
        rendered = render_story(blackboard)
        assert "GENERATED STORY" in rendered
        assert len(rendered) > 100
