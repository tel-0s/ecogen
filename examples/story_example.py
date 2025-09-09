"""
Story Generation Example - Demonstrates Ecological Generative System for Narrative

This example shows how EGS can be used for story generation, where narrative elements
can influence each other in flexible ways rather than following a rigid story pipeline.
"""

import random
import argparse
from typing import Dict, Any, List, Iterator
from ecogen import (DesignMove, Fact, Query, EcologicalGenerator,
                   RandomSelectionStrategy, DeterministicPrioritySelectionStrategy)


class CreateProtagonistMove(DesignMove):
    """Creates a protagonist when none exists."""

    def __init__(self):
        super().__init__("create-protagonist", priority=10.0)
        self.created = False
        self.names = ["Alex", "Jordan", "Casey", "Riley", "Morgan", "Taylor"]
        self.traits = ["brave", "cunning", "wise", "reckless", "cautious", "ambitious"]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        if not self.created and not blackboard.has_fact("protagonist"):
            yield {"create": True}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        self.created = True

        # Use blackboard state for deterministic character generation
        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 1)

        name = rng.choice(self.names)
        trait = rng.choice(self.traits)

        return [
            Fact("protagonist", (name,)),
            Fact("character-trait", (name, trait))
        ]


class CreateSettingMove(DesignMove):
    """Creates a setting for the story."""

    def __init__(self):
        super().__init__("create-setting", priority=9.0)
        self.created = False
        self.locations = ["ancient forest", "bustling city", "remote village",
                         "mysterious castle", "underground cavern", "floating island"]
        self.atmospheres = ["mysterious", "threatening", "peaceful", "chaotic", "magical", "grim"]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        if not self.created and not blackboard.has_fact("setting"):
            yield {"create": True}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        self.created = True

        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 2)

        location = rng.choice(self.locations)
        atmosphere = rng.choice(self.atmospheres)

        return [
            Fact("setting", (location,)),
            Fact("atmosphere", (location, atmosphere))
        ]


class IntroduceConflictMove(DesignMove):
    """Introduces a conflict based on protagonist traits and setting."""

    def __init__(self):
        super().__init__("introduce-conflict", priority=5.0)
        self.conflicts = {
            "brave": ["dragon terrorizing the land", "corrupt ruler oppressing people", "ancient evil awakening"],
            "cunning": ["mystery to solve", "heist to pull off", "political intrigue to navigate"],
            "wise": ["prophecy to fulfill", "young hero to mentor", "ancient knowledge to protect"],
            "reckless": ["dangerous adventure", "forbidden love", "reckless gamble"],
            "cautious": ["hidden danger to uncover", "careful investigation", "slow-burning mystery"],
            "ambitious": ["throne to claim", "empire to build", "goal to achieve at any cost"]
        }

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Need protagonist with trait and setting, but no conflict yet
        for protagonist_binding in blackboard.query(Query(["protagonist", "?name"])):
            name = protagonist_binding["name"]

            # Check for trait
            trait_query = Query(["character-trait", name, "?trait"])
            trait_binding = blackboard.query_one(trait_query)
            if trait_binding is None:
                continue

            # Check for setting
            setting_query = Query(["setting", "?location"])
            setting_binding = blackboard.query_one(setting_query)
            if setting_binding is None:
                continue

            # Check if conflict already exists
            if blackboard.query_one(Query(["conflict", "?conflict"])) is not None:
                continue

            yield {
                "name": name,
                "trait": trait_binding["trait"],
                "location": setting_binding["location"]
            }

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        trait = bindings["trait"]
        location = bindings["location"]

        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 3)

        possible_conflicts = self.conflicts.get(trait, ["mysterious challenge"])
        conflict = rng.choice(possible_conflicts)

        return [
            Fact("conflict", (conflict,)),
            Fact("story-element", ("conflict", conflict, location))
        ]


class AddAllyMove(DesignMove):
    """Adds allies based on the type of conflict."""

    def __init__(self):
        super().__init__("add-ally", priority=3.0)
        self.ally_counter = 0
        self.allies = ["wise mentor", "loyal friend", "mysterious stranger",
                      "skilled warrior", "clever thief", "noble knight"]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Need conflict but not too many allies
        conflict_facts = blackboard.get_facts("conflict")
        ally_facts = blackboard.get_facts("ally")

        if conflict_facts and len(ally_facts) < 2:
            for conflict_fact in conflict_facts:
                yield {"conflict": conflict_fact.args[0]}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 4 + self.ally_counter)

        ally = rng.choice(self.allies)
        ally_id = f"ally_{self.ally_counter}"
        self.ally_counter += 1

        return [
            Fact("ally", (ally_id, ally)),
            Fact("story-element", ("ally", ally, "joins the quest"))
        ]


class CreateObstacleMove(DesignMove):
    """Creates obstacles based on setting atmosphere."""

    def __init__(self):
        super().__init__("create-obstacle", priority=4.0)
        self.obstacle_counter = 0
        self.obstacles = {
            "mysterious": ["hidden trap", "riddle to solve", "illusion to see through"],
            "threatening": ["dangerous beast", "hostile guards", "treacherous path"],
            "peaceful": ["moral dilemma", "difficult choice", "competing loyalties"],
            "chaotic": ["random disaster", "unpredictable ally", "changing rules"],
            "magical": ["cursed artifact", "spell gone wrong", "magical barrier"],
            "grim": ["betrayal", "loss of hope", "impossible odds"]
        }

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Need setting with atmosphere and conflict, but not too many obstacles
        obstacle_facts = blackboard.get_facts("obstacle")
        if len(obstacle_facts) >= 2:
            return

        for atmosphere_binding in blackboard.query(Query(["atmosphere", "?location", "?atmosphere"])):
            # Check if there's a conflict
            if blackboard.query_one(Query(["conflict", "?conflict"])) is not None:
                yield {
                    "location": atmosphere_binding["location"],
                    "atmosphere": atmosphere_binding["atmosphere"]
                }

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        atmosphere = bindings["atmosphere"]
        location = bindings["location"]

        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 5 + self.obstacle_counter)

        possible_obstacles = self.obstacles.get(atmosphere, ["unexpected challenge"])
        obstacle = rng.choice(possible_obstacles)

        obstacle_id = f"obstacle_{self.obstacle_counter}"
        self.obstacle_counter += 1

        return [
            Fact("obstacle", (obstacle_id, obstacle)),
            Fact("story-element", ("obstacle", obstacle, location))
        ]


class ResolveStoryMove(DesignMove):
    """Creates resolution when all story elements are in place."""

    def __init__(self):
        super().__init__("resolve-story", priority=1.0)
        self.created = False
        self.resolutions = [
            "hero triumph", "pyrrhic victory", "bittersweet ending",
            "unexpected twist", "heroic sacrifice", "wisdom gained"
        ]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        if self.created:
            return

        # Need protagonist, conflict, at least one ally or obstacle
        if (blackboard.query_one(Query(["protagonist", "?name"])) and
            blackboard.query_one(Query(["conflict", "?conflict"])) and
            (blackboard.get_facts("ally") or blackboard.get_facts("obstacle"))):
            yield {"resolve": True}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        self.created = True

        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + 6)

        resolution = rng.choice(self.resolutions)

        return [
            Fact("resolution", (resolution,)),
            Fact("story-element", ("resolution", resolution, "the end"))
        ]


def create_story_generator(deterministic: bool = False, seed: int = 42) -> EcologicalGenerator:
    """Create a story generator using the ecological approach."""
    if deterministic:
        selection_strategy = DeterministicPrioritySelectionStrategy(base_seed=seed)
    else:
        selection_strategy = RandomSelectionStrategy(seed=seed)

    generator = EcologicalGenerator(selection_strategy)

    # Add design moves in logical priority order
    generator.add_design_move(CreateProtagonistMove())
    generator.add_design_move(CreateSettingMove())
    generator.add_design_move(IntroduceConflictMove())
    generator.add_design_move(AddAllyMove())
    generator.add_design_move(CreateObstacleMove())
    generator.add_design_move(ResolveStoryMove())

    return generator


def render_story(blackboard) -> str:
    """Render the generated story as a narrative."""
    output = ["=== GENERATED STORY ===\n"]

    # Get protagonist
    protagonist_query = Query(["protagonist", "?name"])
    protagonist_binding = blackboard.query_one(protagonist_query)
    if not protagonist_binding:
        return "No story generated."

    protagonist_name = protagonist_binding["name"]

    # Get character trait
    trait_query = Query(["character-trait", protagonist_name, "?trait"])
    trait_binding = blackboard.query_one(trait_query)
    trait = trait_binding["trait"] if trait_binding else "mysterious"

    # Get setting and atmosphere
    setting_query = Query(["setting", "?location"])
    setting_binding = blackboard.query_one(setting_query)
    location = setting_binding["location"] if setting_binding else "unknown place"

    atmosphere_query = Query(["atmosphere", location, "?atmosphere"])
    atmosphere_binding = blackboard.query_one(atmosphere_query)
    atmosphere = atmosphere_binding["atmosphere"] if atmosphere_binding else "strange"

    # Build narrative
    output.append(f"In the {atmosphere} {location}, there lived a {trait} person named {protagonist_name}.")

    # Add conflict
    conflict_query = Query(["conflict", "?conflict"])
    conflict_binding = blackboard.query_one(conflict_query)
    if conflict_binding:
        conflict = conflict_binding["conflict"]
        output.append(f"One day, {protagonist_name} faced a great challenge: {conflict}.")

    # Add allies
    ally_facts = blackboard.get_facts("ally")
    if ally_facts:
        output.append(f"Fortunately, {protagonist_name} was not alone:")
        for ally_fact in ally_facts:
            ally_name, ally_type = ally_fact.args
            output.append(f"  • A {ally_type} joined the quest")

    # Add obstacles
    obstacle_facts = blackboard.get_facts("obstacle")
    if obstacle_facts:
        output.append(f"However, the journey was not easy. {protagonist_name} encountered:")
        for obstacle_fact in obstacle_facts:
            obstacle_name, obstacle_type = obstacle_fact.args
            output.append(f"  • {obstacle_type}")

    # Add resolution
    resolution_query = Query(["resolution", "?resolution"])
    resolution_binding = blackboard.query_one(resolution_query)
    if resolution_binding:
        resolution = resolution_binding["resolution"]
        output.append(f"In the end, the story concluded with a {resolution}.")

    return "\n".join(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate stories using Ecological Generative System')
    parser.add_argument('--deterministic', '-d', action='store_true',
                        help='Use deterministic execution (same seed always produces same result)')
    parser.add_argument('--seed', '-s', type=int, default=42,
                        help='Seed for generation (default: 42)')
    parser.add_argument('--max-steps', type=int, default=30,
                        help='Maximum generation steps (default: 30)')
    parser.add_argument('--multiple', '-m', type=int, default=1,
                        help='Generate multiple stories (default: 1)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Show detailed execution log')

    args = parser.parse_args()

    for i in range(args.multiple):
        if args.multiple > 1:
            print(f"\n{'='*60}")
            print(f"STORY {i+1}")
            print('='*60)

        # Create and run the generator
        generator = create_story_generator(
            deterministic=args.deterministic,
            seed=args.seed + i  # Different seed for each story if generating multiple
        )
        blackboard = generator.generate(max_steps=args.max_steps)

        # Render the result
        story = render_story(blackboard)
        print(story)

        # Show execution log
        if args.verbose and generator.orchestrator:
            print(f"\n--- Execution Log ---")
            print(generator.orchestrator.get_execution_summary())

        print(f"\nFacts generated: {len(blackboard.facts)}")
        if args.deterministic:
            print(f"Mode: Deterministic (seed: {args.seed + i})")
        else:
            print(f"Mode: Random (seed: {args.seed + i})")
