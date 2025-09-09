"""
Elite Example - Demonstrates Ecological Generative System

This implements the "Ecological Elite" example from Karth's dissertation,
showing how the classic Elite galaxy generation can be refactored from
a rigid pipeline into a flexible ecological system.
"""

import random
import math
import argparse
from typing import Dict, Any, List, Iterator
from ecogen import (DesignMove, Fact, Query, EcologicalGenerator,
                   RandomSelectionStrategy, DeterministicSelectionStrategy,
                   DeterministicPrioritySelectionStrategy)


class MakePlanetSeedMove(DesignMove):
    """Creates initial planet seeds when none exist."""

    def __init__(self, max_planets: int = 8):
        super().__init__("make-planet-seed", priority=10.0)  # High priority to run first
        self.max_planets = max_planets
        self.planet_counter = 0

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Only create seeds if we don't have too many planets
        existing_planets = len(blackboard.get_facts("planet"))
        if existing_planets < self.max_planets:
            yield {"count": existing_planets}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        # Generate a deterministic seed based on blackboard state and counter
        state_seed = blackboard.get_state_seed()
        rng = random.Random(state_seed + self.planet_counter + 0x1000)  # Offset to avoid collisions
        seed = rng.randint(0, 0xFFFFFFFFFFFF)
        planet_id = f"planet_{self.planet_counter}"
        self.planet_counter += 1

        return [
            Fact("planet", (planet_id,)),
            Fact("planet-seed", (planet_id, seed))
        ]


class MakePlanetCoordinatesMove(DesignMove):
    """Generates coordinates for planets that have seeds but no coordinates."""

    def __init__(self):
        super().__init__("make-planet-coordinates", priority=5.0)

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Find planets with seeds but no coordinates
        for planet_binding in blackboard.query(Query(["planet", "?planet_id"])):
            planet_id = planet_binding["planet_id"]

            # Check if this planet has a seed
            seed_query = Query(["planet-seed", planet_id, "?seed"])
            seed_binding = blackboard.query_one(seed_query)
            if seed_binding is None:
                continue

            # Check if this planet already has coordinates
            coord_query = Query(["planet-coordinates", planet_id, "?x", "?y"])
            if blackboard.query_one(coord_query) is not None:
                continue

            yield {"planet_id": planet_id, "seed": seed_binding["seed"]}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        planet_id = bindings["planet_id"]
        seed = bindings["seed"]

        # Use seed to generate deterministic coordinates
        rng = random.Random(seed)
        x = rng.randint(0, 255)
        y = rng.randint(0, 255)

        return [Fact("planet-coordinates", (planet_id, x, y))]


class MakePlanetGovernmentMove(DesignMove):
    """Generates government type for planets with seeds but no government."""

    def __init__(self):
        super().__init__("make-planet-government", priority=5.0)
        self.government_types = [
            "anarchy", "feudal", "multi-government", "dictatorship",
            "communist", "confederacy", "democracy", "corporate-state"
        ]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        for planet_binding in blackboard.query(Query(["planet", "?planet_id"])):
            planet_id = planet_binding["planet_id"]

            # Check if this planet has a seed
            seed_query = Query(["planet-seed", planet_id, "?seed"])
            seed_binding = blackboard.query_one(seed_query)
            if seed_binding is None:
                continue

            # Check if this planet already has a government
            gov_query = Query(["planet-government", planet_id, "?gov"])
            if blackboard.query_one(gov_query) is not None:
                continue

            yield {"planet_id": planet_id, "seed": seed_binding["seed"]}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        planet_id = bindings["planet_id"]
        seed = bindings["seed"]

        # Use seed to generate deterministic government
        rng = random.Random(seed + 1)  # Offset seed for different randomness
        government = rng.choice(self.government_types)

        return [Fact("planet-government", (planet_id, government))]


class MakePlanetEconomyMove(DesignMove):
    """Generates economy type based on government and seed."""

    def __init__(self):
        super().__init__("make-planet-economy", priority=3.0)
        self.economy_types = [
            "rich-industrial", "average-industrial", "poor-industrial",
            "mainly-industrial", "mainly-agricultural", "rich-agricultural",
            "average-agricultural", "poor-agricultural"
        ]

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        for planet_binding in blackboard.query(Query(["planet", "?planet_id"])):
            planet_id = planet_binding["planet_id"]

            # Need both seed and government
            seed_query = Query(["planet-seed", planet_id, "?seed"])
            seed_binding = blackboard.query_one(seed_query)
            if seed_binding is None:
                continue

            gov_query = Query(["planet-government", planet_id, "?government"])
            gov_binding = blackboard.query_one(gov_query)
            if gov_binding is None:
                continue

            # Check if economy already exists
            econ_query = Query(["planet-economy", planet_id, "?economy"])
            if blackboard.query_one(econ_query) is not None:
                continue

            yield {
                "planet_id": planet_id,
                "seed": seed_binding["seed"],
                "government": gov_binding["government"]
            }

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        planet_id = bindings["planet_id"]
        seed = bindings["seed"]
        government = bindings["government"]

        # Economy influenced by both seed and government
        rng = random.Random(seed + 2)

        # Government affects economy probability
        if government in ["corporate-state", "democracy"]:
            # More likely to be industrial
            economy_weights = [3, 2, 1, 2, 1, 1, 1, 1]
        elif government in ["feudal", "anarchy"]:
            # More likely to be poor
            economy_weights = [1, 1, 3, 1, 1, 1, 1, 3]
        else:
            economy_weights = [1] * len(self.economy_types)

        economy = rng.choices(self.economy_types, weights=economy_weights)[0]

        return [Fact("planet-economy", (planet_id, economy))]


class CreateStarterPlanetMove(DesignMove):
    """Creates a special starter planet with predefined properties (demonstrates authored content)."""

    def __init__(self):
        super().__init__("create-starter-planet", priority=20.0)  # Highest priority
        self.created = False

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Only run if no planets exist and we haven't created the starter yet
        if not self.created and len(blackboard.get_facts("planet")) == 0:
            yield {"create": True}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        self.created = True
        starter_id = "starter_planet"

        return [
            Fact("planet", (starter_id,)),
            Fact("planet-coordinates", (starter_id, 128, 128)),  # Center of map
            Fact("planet-government", (starter_id, "democracy")),
            Fact("planet-economy", (starter_id, "rich-industrial")),
            Fact("planet-population", (starter_id, "high")),
            Fact("starter-planet", (starter_id,))  # Special marker
        ]


class GenerateTradeRoutesMove(DesignMove):
    """Generates trade routes between planets based on distance and economy."""

    def __init__(self, max_distance: float = 50.0):
        super().__init__("generate-trade-routes", priority=1.0)  # Low priority, runs after basics
        self.max_distance = max_distance

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Find pairs of planets with coordinates and economies but no trade route between them
        planets_with_coords = []
        for coord_binding in blackboard.query(Query(["planet-coordinates", "?planet", "?x", "?y"])):
            planet_id = coord_binding["planet"]

            # Check if this planet has an economy
            econ_query = Query(["planet-economy", planet_id, "?economy"])
            econ_binding = blackboard.query_one(econ_query)
            if econ_binding is not None:
                planets_with_coords.append({
                    "planet": planet_id,
                    "x": coord_binding["x"],
                    "y": coord_binding["y"],
                    "economy": econ_binding["economy"]
                })

        # Generate pairs
        for i, planet1 in enumerate(planets_with_coords):
            for planet2 in planets_with_coords[i+1:]:
                # Check distance
                dx = planet1["x"] - planet2["x"]
                dy = planet1["y"] - planet2["y"]
                distance = math.sqrt(dx*dx + dy*dy)

                if distance <= self.max_distance:
                    # Check if trade route already exists
                    route_query1 = Query(["trade-route", planet1["planet"], planet2["planet"], "?profit"])
                    route_query2 = Query(["trade-route", planet2["planet"], planet1["planet"], "?profit"])

                    if (blackboard.query_one(route_query1) is None and
                        blackboard.query_one(route_query2) is None):
                        yield {
                            "planet1": planet1["planet"],
                            "planet2": planet2["planet"],
                            "economy1": planet1["economy"],
                            "economy2": planet2["economy"],
                            "distance": distance
                        }

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        planet1 = bindings["planet1"]
        planet2 = bindings["planet2"]
        economy1 = bindings["economy1"]
        economy2 = bindings["economy2"]
        distance = bindings["distance"]

        # Calculate profitability based on economy types and distance
        profit_base = 0
        if "industrial" in economy1 and "agricultural" in economy2:
            profit_base = 80
        elif "agricultural" in economy1 and "industrial" in economy2:
            profit_base = 80
        elif economy1 != economy2:
            profit_base = 40
        else:
            profit_base = 20

        # Distance reduces profit
        profit = max(10, profit_base - int(distance))

        return [Fact("trade-route", (planet1, planet2, profit))]


def create_elite_generator(use_starter_planet: bool = True,
                          deterministic: bool = False,
                          seed: int = 42,
                          max_planets: int = 8) -> EcologicalGenerator:
    """Create an Elite-style galaxy generator using the ecological approach."""
    if deterministic:
        # Use deterministic priority-based selection for more predictable results
        selection_strategy = DeterministicPrioritySelectionStrategy(base_seed=seed)
    else:
        # Use random selection with a seed for reproducibility
        selection_strategy = RandomSelectionStrategy(seed=seed)

    generator = EcologicalGenerator(selection_strategy)

    # Add design moves
    if use_starter_planet:
        generator.add_design_move(CreateStarterPlanetMove())

    generator.add_design_move(MakePlanetSeedMove(max_planets=max_planets))
    generator.add_design_move(MakePlanetCoordinatesMove())
    generator.add_design_move(MakePlanetGovernmentMove())
    generator.add_design_move(MakePlanetEconomyMove())
    generator.add_design_move(GenerateTradeRoutesMove())

    return generator


def render_galaxy(blackboard) -> str:
    """Render the generated galaxy as a human-readable string."""
    output = ["=== ELITE GALAXY ===\n"]

    planets = blackboard.get_facts("planet")
    if not planets:
        return "No planets generated."

    for planet_fact in planets:
        planet_id = planet_fact.args[0]
        output.append(f"Planet: {planet_id}")

        # Get coordinates
        coord_query = Query(["planet-coordinates", planet_id, "?x", "?y"])
        coord_binding = blackboard.query_one(coord_query)
        if coord_binding:
            output.append(f"  Coordinates: ({coord_binding['x']}, {coord_binding['y']})")

        # Get government
        gov_query = Query(["planet-government", planet_id, "?gov"])
        gov_binding = blackboard.query_one(gov_query)
        if gov_binding:
            output.append(f"  Government: {gov_binding['gov']}")

        # Get economy
        econ_query = Query(["planet-economy", planet_id, "?economy"])
        econ_binding = blackboard.query_one(econ_query)
        if econ_binding:
            output.append(f"  Economy: {econ_binding['economy']}")

        # Check if starter planet
        if blackboard.has_fact("starter-planet", planet_id):
            output.append(f"  [STARTER PLANET]")

        output.append("")

    # Show trade routes
    trade_routes = blackboard.get_facts("trade-route")
    if trade_routes:
        output.append("=== TRADE ROUTES ===")
        for route in trade_routes:
            planet1, planet2, profit = route.args
            output.append(f"{planet1} <-> {planet2} (Profit: {profit})")

    return "\n".join(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate Elite galaxy using Ecological Generative System')
    parser.add_argument('--deterministic', '-d', action='store_true',
                        help='Use deterministic execution (same seed always produces same result)')
    parser.add_argument('--seed', '-s', type=int, default=None,
                        help='Seed for generation (default: None)')
    parser.add_argument('--no-starter', action='store_true',
                        help='Generate without starter planet')
    parser.add_argument('--max-steps', type=int, default=50,
                        help='Maximum generation steps (default: 50)')
    parser.add_argument('--max-planets', type=int, default=8,
                        help='Maximum number of planets (default: 8)')
    parser.add_argument('--compare', '-c', action='store_true',
                        help='Compare deterministic vs non-deterministic runs')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Show detailed execution log')

    args = parser.parse_args()

    if args.compare:
        print("=== COMPARISON: Deterministic vs Non-Deterministic ===\n")

        print("1. DETERMINISTIC RUN (same seed will always produce same result):")
        print("-" * 70)
        det_generator = create_elite_generator(
            use_starter_planet=not args.no_starter,
            deterministic=True,
            seed=args.seed,
            max_planets=args.max_planets
        )
        det_blackboard = det_generator.generate(max_steps=args.max_steps)
        print(render_galaxy(det_blackboard))

        print("\n" + "="*70 + "\n")

        print("2. NON-DETERMINISTIC RUN (random selection):")
        print("-" * 70)
        rand_generator = create_elite_generator(
            use_starter_planet=not args.no_starter,
            deterministic=False,
            seed=args.seed,
            max_planets=args.max_planets
        )
        rand_blackboard = rand_generator.generate(max_steps=args.max_steps)
        print(render_galaxy(rand_blackboard))

        print("\n3. RUNNING DETERMINISTIC AGAIN (should be identical to run 1):")
        print("-" * 70)
        det2_generator = create_elite_generator(
            use_starter_planet=not args.no_starter,
            deterministic=True,
            seed=args.seed,
            max_planets=args.max_planets
        )
        det2_blackboard = det2_generator.generate(max_steps=args.max_steps)
        print(render_galaxy(det2_blackboard))

        # Compare execution logs
        if args.verbose and det_generator.orchestrator and det2_generator.orchestrator:
            det1_log = det_generator.orchestrator.execution_log
            det2_log = det2_generator.orchestrator.execution_log

            print(f"\nDeterministic runs identical: {det1_log == det2_log}")
            print(f"Det1 facts: {len(det_blackboard.facts)}, Det2 facts: {len(det2_blackboard.facts)}")

    else:
        # Single run
        mode = "DETERMINISTIC" if args.deterministic else "NON-DETERMINISTIC"
        print(f"Generating Elite galaxy using Ecological Generative System ({mode})...\n")

        # Create and run the generator
        generator = create_elite_generator(
            use_starter_planet=not args.no_starter,
            deterministic=args.deterministic,
            seed=args.seed,
            max_planets=args.max_planets
        )
        blackboard = generator.generate(max_steps=args.max_steps)

        # Render the result
        galaxy_description = render_galaxy(blackboard)
        print(galaxy_description)

        # Show execution log
        if args.verbose and generator.orchestrator:
            print("\n=== EXECUTION LOG ===")
            print(generator.orchestrator.get_execution_summary())

        print(f"\nTotal facts generated: {len(blackboard.facts)}")
        print("Fact types:", set(fact.predicate for fact in blackboard.facts))
        print(f"Mode: {'Deterministic' if args.deterministic else 'Non-deterministic'}")
        print(f"Seed: {args.seed}")

        if args.deterministic:
            print("\nNote: Running with the same seed will always produce identical results.")
