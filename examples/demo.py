"""
EcoGen Demo - Simple demonstration of the Ecological Generative System

This script shows basic usage of the EGS library with a simple world-building example.
"""

from ecogen import DesignMove, Fact, Query, EcologicalGenerator, PrioritySelectionStrategy
from examples.elite_example import create_elite_generator, render_galaxy
from typing import Dict, Any, List, Iterator


class SimpleWorldMove(DesignMove):
    """A simple design move that creates a basic world structure."""

    def __init__(self):
        super().__init__("create-world", priority=10.0)
        self.created = False

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        if not self.created and not blackboard.has_fact("world"):
            yield {"create": True}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        self.created = True
        return [
            Fact("world", ("main_world",)),
            Fact("world-size", ("main_world", "medium")),
            Fact("world-climate", ("main_world", "temperate"))
        ]


class AddCityMove(DesignMove):
    """Adds cities to worlds that don't have enough."""

    def __init__(self, max_cities: int = 3):
        super().__init__("add-city", priority=5.0)
        self.max_cities = max_cities
        self.city_counter = 0

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        for world_binding in blackboard.query(Query(["world", "?world_id"])):
            world_id = world_binding["world_id"]

            # Count existing cities in this world
            city_count = len([f for f in blackboard.get_facts("city")
                             if len(f.args) >= 2 and f.args[1] == world_id])

            if city_count < self.max_cities:
                yield {"world_id": world_id, "current_cities": city_count}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        world_id = bindings["world_id"]
        city_id = f"city_{self.city_counter}"
        self.city_counter += 1

        # Get world climate to influence city type
        climate_query = Query(["world-climate", world_id, "?climate"])
        climate_binding = blackboard.query_one(climate_query)
        climate = climate_binding["climate"] if climate_binding else "unknown"

        city_type = "port" if climate == "temperate" else "mountain"

        return [
            Fact("city", (city_id, world_id)),
            Fact("city-type", (city_id, city_type)),
            Fact("city-population", (city_id, "small"))
        ]


class ConnectCitiesMove(DesignMove):
    """Creates roads between cities in the same world."""

    def __init__(self):
        super().__init__("connect-cities", priority=1.0)

    def sensory_query(self, blackboard) -> Iterator[Dict[str, Any]]:
        # Find pairs of cities in the same world that aren't connected
        cities_by_world = {}
        for city_binding in blackboard.query(Query(["city", "?city_id", "?world_id"])):
            world_id = city_binding["world_id"]
            city_id = city_binding["city_id"]

            if world_id not in cities_by_world:
                cities_by_world[world_id] = []
            cities_by_world[world_id].append(city_id)

        for world_id, cities in cities_by_world.items():
            for i, city1 in enumerate(cities):
                for city2 in cities[i+1:]:
                    # Check if road already exists
                    road_query1 = Query(["road", city1, city2])
                    road_query2 = Query(["road", city2, city1])

                    if (blackboard.query_one(road_query1) is None and
                        blackboard.query_one(road_query2) is None):
                        yield {"city1": city1, "city2": city2, "world": world_id}

    def execute(self, bindings: Dict[str, Any], blackboard) -> List[Fact]:
        city1 = bindings["city1"]
        city2 = bindings["city2"]

        return [Fact("road", (city1, city2))]


def create_simple_world_generator() -> EcologicalGenerator:
    """Create a simple world generator for demonstration."""
    generator = EcologicalGenerator(PrioritySelectionStrategy(seed=123))

    generator.add_design_move(SimpleWorldMove())
    generator.add_design_move(AddCityMove(max_cities=4))
    generator.add_design_move(ConnectCitiesMove())

    return generator


def render_simple_world(blackboard) -> str:
    """Render the simple world as a readable string."""
    output = ["=== SIMPLE WORLD ===\n"]

    worlds = blackboard.get_facts("world")
    if not worlds:
        return "No worlds generated."

    for world_fact in worlds:
        world_id = world_fact.args[0]
        output.append(f"World: {world_id}")

        # Get world properties
        size_query = Query(["world-size", world_id, "?size"])
        size_binding = blackboard.query_one(size_query)
        if size_binding:
            output.append(f"  Size: {size_binding['size']}")

        climate_query = Query(["world-climate", world_id, "?climate"])
        climate_binding = blackboard.query_one(climate_query)
        if climate_binding:
            output.append(f"  Climate: {climate_binding['climate']}")

        # Get cities
        output.append("  Cities:")
        city_facts = [f for f in blackboard.get_facts("city")
                     if len(f.args) >= 2 and f.args[1] == world_id]

        for city_fact in city_facts:
            city_id = city_fact.args[0]

            # Get city properties
            type_query = Query(["city-type", city_id, "?type"])
            type_binding = blackboard.query_one(type_query)
            city_type = type_binding["type"] if type_binding else "unknown"

            pop_query = Query(["city-population", city_id, "?pop"])
            pop_binding = blackboard.query_one(pop_query)
            population = pop_binding["pop"] if pop_binding else "unknown"

            output.append(f"    - {city_id} ({city_type}, {population} population)")

        output.append("")

    # Show roads
    roads = blackboard.get_facts("road")
    if roads:
        output.append("=== ROADS ===")
        for road in roads:
            city1, city2 = road.args
            output.append(f"{city1} <-> {city2}")

    return "\n".join(output)


def main():
    """Main demo function."""
    print("=== EcoGen Library Demo ===\n")

    # Demo 1: Simple World Generation
    print("1. Simple World Generation:")
    print("-" * 40)

    world_gen = create_simple_world_generator()
    world_blackboard = world_gen.generate(max_steps=20)

    print(render_simple_world(world_blackboard))

    if world_gen.orchestrator:
        print("Execution Summary:")
        print(world_gen.orchestrator.get_execution_summary())

    print("\n" + "="*60 + "\n")

    # Demo 2: Elite Galaxy Generation
    print("2. Elite Galaxy Generation:")
    print("-" * 40)

    elite_gen = create_elite_generator(use_starter_planet=True)
    elite_blackboard = elite_gen.generate(max_steps=30)

    print(render_galaxy(elite_blackboard))

    if elite_gen.orchestrator:
        print("Execution Summary:")
        print(elite_gen.orchestrator.get_execution_summary())

    print(f"\nTotal facts in Elite galaxy: {len(elite_blackboard.facts)}")

    # Demo 3: Step-by-step execution
    print("\n" + "="*60 + "\n")
    print("3. Step-by-step Execution Demo:")
    print("-" * 40)

    step_gen = create_simple_world_generator()
    print("Initial state:", len(step_gen.blackboard.facts), "facts")

    for step in range(5):
        executed = step_gen.step()
        if not executed:
            print(f"Step {step + 1}: No moves can be executed")
            break
        print(f"Step {step + 1}: Executed move, now {len(step_gen.blackboard.facts)} facts")

        if step_gen.orchestrator and step_gen.orchestrator.execution_log:
            last_move = step_gen.orchestrator.execution_log[-1]
            print(f"  -> {last_move[0]} with {last_move[1]} produced {len(last_move[2])} facts")


if __name__ == "__main__":
    main()
