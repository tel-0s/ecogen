"""
EcoGen - Ecological Generative System

A Python implementation of the Ecological Generative System (EGS) architecture
described in Isaac Karth's dissertation "Recomposing Procgen" (Chapter 12).

This library provides a flexible, modular alternative to rigid pipeline-based
procedural generation using a blackboard architecture with design moves and an orchestrator.
"""

from .core import (
    Fact,
    Query,
    Blackboard,
    DesignMove,
    ExecutableMove,
    SelectionStrategy,
    RandomSelectionStrategy,
    PrioritySelectionStrategy,
    DeterministicSelectionStrategy,
    DeterministicPrioritySelectionStrategy,
    Orchestrator,
    EcologicalGenerator
)

__version__ = "0.1.0"
__author__ = "Generated from Isaac Karth's EGS design"

__all__ = [
    "Fact",
    "Query",
    "Blackboard",
    "DesignMove",
    "ExecutableMove",
    "SelectionStrategy",
    "RandomSelectionStrategy",
    "PrioritySelectionStrategy",
    "DeterministicSelectionStrategy",
    "DeterministicPrioritySelectionStrategy",
    "Orchestrator",
    "EcologicalGenerator"
]
