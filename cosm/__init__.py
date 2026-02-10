"""
COSM: Cognitive Society Framework

A framework for composing, understanding, and harnessing emergent intelligence
through recursive assembly of cognitive units.
"""

__version__ = "0.1.0"

from cosm.core.cosm import COSM
from cosm.core.agent import Agent
from cosm.core.environment import Environment
from cosm.core.network import AgentNetwork
from cosm.execution.engine import COSMExecutionEngine

__all__ = [
    'COSM',
    'Agent',
    'Environment',
    'AgentNetwork',
    'COSMExecutionEngine',
]

