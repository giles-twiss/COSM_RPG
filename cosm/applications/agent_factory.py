"""
Agent Factory: Create COSM agents directly.

Phase 4: Refactored from agents/learning.py to create COSM agents,
not RPG agents. Removes CombatStats dependencies and uses COSM structure.
"""

from typing import Dict, List, Optional
from cosm.core.agent import Agent
from cosm.core.network import AgentNetwork


def create_cosm_agents(
    config: Optional[Dict] = None,
    initialize_network: bool = True,
    initialize_relationships: bool = True
) -> List[Agent]:
    """
    Create COSM agents directly.
    
    Phase 4: Refactored from create_rpg_agents() to create COSM agents.
    Uses personality templates but creates proper COSM structure.
    
    Args:
        config: Configuration dictionary. If None, uses defaults.
                Expected structure:
                {
                    "agents": {
                        "num_agents": int,
                        "agent_configs": []  # Optional custom configs
                    },
                    "agent_defaults": {
                        "hp": float, "max_hp": float, "ep": float, etc.
                    }
                }
        initialize_network: If True, initialize network with agents
        initialize_relationships: If True, add agents to relationship graph
        
    Returns:
        List of COSM Agent objects
    """
    if config is None:
        config = {}
    
    # Get personality templates
    personality_templates = _get_personality_templates()
    
    # Determine which configs to use
    if config.get("agents", {}).get("agent_configs"):
        # Use custom agent configs from config file
        agent_configs = config["agents"]["agent_configs"]
        num_agents = len(agent_configs)
        print(f"[create_cosm_agents] Using {num_agents} agent_configs from config")
    else:
        # Use default personality configs, optionally limited by num_agents
        num_agents = config.get("agents", {}).get("num_agents", 10)
        agent_configs = personality_templates[:num_agents]
        print(f"[create_cosm_agents] Using {num_agents} default personality configs")
    
    # Get defaults for stats that aren't specified
    agent_defaults = config.get("agent_defaults", {})
    
    agents = []
    for agent_config in agent_configs:
        # Create COSM agent (not RPG agent)
        agent = _create_single_cosm_agent(agent_config, agent_defaults)
        agents.append(agent)
    
    # Phase 4: Initialize conviction spectrums for all agents
    _initialize_conviction_spectrums(agents)
    print(f"[create_cosm_agents] Initialized conviction spectrums for {len(agents)} agents")
    
    # Phase 4: Add agents to relationship graph
    if initialize_relationships:
        _add_agents_to_relationship_graph(agents)
    
    # Phase 4: Verify agent initialization
    _verify_agent_initialization(agents)
    
    return agents


def _create_single_cosm_agent(
    agent_config: Dict,
    agent_defaults: Dict
) -> Agent:
    """
    Create a single COSM agent from config.
    
    Phase 4: Creates COSM agent structure, not RPG structure.
    """
    # Merge default stats with agent-specific stats
    merged_stats = agent_defaults.copy()
    if "stats" in agent_config:
        merged_stats.update(agent_config["stats"])
    
    # Ensure required base stats exist
    if "hp" not in merged_stats:
        merged_stats.setdefault("hp", 100.0)
    if "max_hp" not in merged_stats:
        merged_stats.setdefault("max_hp", merged_stats.get("hp", 100.0))
    if "ep" not in merged_stats:
        merged_stats.setdefault("ep", 3.0)
    if "max_ep" not in merged_stats:
        merged_stats.setdefault("max_ep", merged_stats.get("ep", 3.0))
    
    # Calculate influence (derived stat)
    level = merged_stats.get("level", 1)
    charisma = merged_stats.get("charisma", 20.0)
    influence = 10.0 + 2.0 * level + 0.6 * charisma
    
    # Create personality dict
    personality = {
        'name': agent_config["name"],
        'type': agent_config["personality"],
        'strong_convictions': agent_config.get("strong_convictions", []),
        'weak_convictions': agent_config.get("weak_convictions", []),
        'easily_influenced_by': agent_config.get("influenced_by", set()),
        'easily_dismisses': agent_config.get("dismisses", set())
    }
    
    # Create initial conditions
    initial_conditions = {
        'lifepoints': 1000.0,  # Primary survival metric (COSM)
        'game_properties': {
            # Map stats from template to game_properties
            'hp': merged_stats.get("hp", 100.0),
            'max_hp': merged_stats.get("max_hp", 100.0),
            'ep': merged_stats.get("ep", 3.0),
            'max_ep': merged_stats.get("max_ep", 3.0),
            'influence': influence,
            'charisma': merged_stats.get("charisma", 20.0),
            'insight': merged_stats.get("insight", 20.0),
            'focus': merged_stats.get("focus", 20.0),
            'skepticism': merged_stats.get("skepticism", 20.0),
            'empathy': merged_stats.get("empathy", 20.0),
            'resilience': merged_stats.get("resilience", 20.0),
            'conviction': merged_stats.get("conviction", 20.0),
            'level': level,
            'xp': merged_stats.get("xp", 0.0),
            'status_effects': [],
            'consecutive_argues': 0
        },
        'intelligence_rating': 0.5  # Default, will be updated by experiments
    }
    
    # Create COSM agent
    agent = Agent(
        agent_id=agent_config["name"],
        personality=personality,
        initial_conditions=initial_conditions
    )
    
    # Phase 4: Memory is already initialized in Agent.__init__ (Phase 1)
    # Verify it's working
    if not agent.memory_initialized:
        print(f"[create_cosm_agents] Warning: Memory not initialized for {agent.name}")
    
    # Phase 4: Initialize reasoning engine (if not already done)
    if agent.reasoning_engine is None:
        _initialize_reasoning_engine(agent)
    
    # Phase 4: Initialize performance tracking in model_of_reality
    if 'performance' not in agent.model_of_reality:
        agent.model_of_reality['performance'] = {
            'total_damage_dealt': 0.0,
            'total_healing_done': 0.0,
            'total_progress_contributed': 0.0,
            'successful_influences': 0,
            'total_actions_taken': 0,
            'total_rounds_participated': 0
        }
    
    # Phase 4: Initialize social_model (view of other agents)
    if 'other_agents' not in agent.social_model:
        agent.social_model['other_agents'] = {}
    
    # Phase 4: Ensure max_hp is set in game_properties (for HP percentage calculations)
    if 'max_hp' not in agent.conditions.game_properties:
        agent.conditions.game_properties['max_hp'] = agent.conditions.game_properties.get('hp', 100.0)
    
    return agent


def _initialize_reasoning_engine(agent: Agent) -> None:
    """
    Initialize reasoning engine for agent.
    
    Phase 4: Direct initialization in agent creation.
    """
    try:
        from agents.reasoning import UnifiedReasoningEngine
        from agents.reasoning_config import (
            get_reasoning_config_from_dict,
            get_performance_config_from_dict
        )
        
        reasoning_config = get_reasoning_config_from_dict()
        performance_config = get_performance_config_from_dict()
        
        # Note: UnifiedReasoningEngine expects legacy Agent type
        # For now, we'll set it to None and handle in agent.decide_actions()
        # This will be fully integrated when reasoning engine is refactored
        agent.reasoning_engine = None  # Placeholder until adapter is created
        
    except ImportError:
        agent.reasoning_engine = None
        print(f"[create_cosm_agents] Reasoning engine not available for {agent.name}")


def _initialize_conviction_spectrums(agents: List[Agent]) -> None:
    """
    Initialize conviction spectrums for all agents.
    
    Phase 4: Uses conviction_manager to initialize spectrums.
    """
    try:
        from agents.conviction_manager import initialize_conviction_spectrums
        
        # Convert COSM agents to legacy format for conviction manager
        # This is a temporary adapter until conviction_manager is refactored
        legacy_agents = []
        for agent in agents:
            # Create a minimal adapter that has the required attributes
            legacy_agent = _create_legacy_agent_adapter(agent)
            legacy_agents.append(legacy_agent)
        
        # Initialize spectrums
        initialize_conviction_spectrums(legacy_agents)
        
        # Copy spectrums back to COSM agents
        for cosm_agent, legacy_agent in zip(agents, legacy_agents):
            if hasattr(legacy_agent, 'conviction_spectrums') and legacy_agent.conviction_spectrums:
                # Import ConvictionSpectrum to ensure we can use it
                try:
                    from agents.base import ConvictionSpectrum
                    # Copy each spectrum (direct reference, not deep copy, so updates work)
                    for spectrum_id, spectrum in legacy_agent.conviction_spectrums.items():
                        cosm_agent.conviction_spectrums[spectrum_id] = spectrum
                except ImportError:
                    print(f"[create_cosm_agents] Warning: Could not import ConvictionSpectrum for {cosm_agent.name}")
        
    except ImportError:
        print("[create_cosm_agents] Conviction manager not available, skipping spectrum initialization")
    except Exception as e:
        print(f"[create_cosm_agents] Error initializing conviction spectrums: {e}")


def _create_legacy_agent_adapter(cosm_agent: Agent):
    """
    Create a minimal adapter for legacy Agent interface.
    
    Phase 4: Temporary adapter until conviction_manager is refactored.
    This allows conviction_manager to work with COSM agents.
    """
    class LegacyAgentAdapter:
        def __init__(self, cosm_agent: Agent):
            self.name = cosm_agent.name
            self.agent_id = cosm_agent.agent_id
            self.personality = cosm_agent.personality
            self.conviction_spectrums = {}
            
            # Map personality to legacy format
            if isinstance(cosm_agent.personality, dict):
                # Store both dict and string format
                self.personality_dict = cosm_agent.personality
                self.personality = cosm_agent.personality.get('type', '')
            else:
                self.personality = cosm_agent.personality
                self.personality_dict = {'type': cosm_agent.personality}
            
            # Add strong/weak convictions from personality
            if isinstance(cosm_agent.personality, dict):
                self.strong_convictions = cosm_agent.personality.get('strong_convictions', [])
                self.weak_convictions = cosm_agent.personality.get('weak_convictions', [])
                self.easily_influenced_by = cosm_agent.personality.get('easily_influenced_by', set())
                self.easily_dismisses = cosm_agent.personality.get('easily_dismisses', set())
            else:
                self.strong_convictions = []
                self.weak_convictions = []
                self.easily_influenced_by = set()
                self.easily_dismisses = set()
            
            # Store reference to COSM agent for updates
            self._cosm_agent = cosm_agent
            
            # Ensure adapter has personality_position and current_position
            # (needed for relationship graph and conviction manager)
            if hasattr(cosm_agent, 'personality_position'):
                self.personality_position = cosm_agent.personality_position
            else:
                self.personality_position = {}
            
            if hasattr(cosm_agent, 'current_position'):
                self.current_position = cosm_agent.current_position
            else:
                self.current_position = {}
        
        def update_conviction_from_interaction(self, *args, **kwargs):
            """
            Delegate to COSM agent if it has this method.
            
            Phase 4: This allows conviction updates to work with COSM agents.
            If COSM agent doesn't have this method, return empty dict.
            The conviction_manager will update the adapter's spectrums,
            which will be copied back to COSM agent.
            """
            if hasattr(self._cosm_agent, 'update_conviction_from_interaction'):
                return self._cosm_agent.update_conviction_from_interaction(*args, **kwargs)
            # If COSM agent doesn't have this method, return empty dict
            # The conviction_manager will update the adapter's spectrums
            # which will be copied back to COSM agent
            return {}
        
        def apply_personality_attraction(self, attraction_strength: float = 0.01):
            """
            Apply personality attraction (pulls agent back toward base personality).
            
            Phase 4: This is called by relationship graph to update positions.
            We delegate to COSM agent if it has this method, otherwise do nothing.
            """
            if hasattr(self._cosm_agent, 'apply_personality_attraction'):
                return self._cosm_agent.apply_personality_attraction(attraction_strength)
            # If COSM agent doesn't have this method, update positions directly
            if hasattr(self, 'personality_position') and hasattr(self, 'current_position'):
                for dim in self.personality_position:
                    if dim in self.current_position:
                        # Pull current_position toward personality_position
                        diff = self.personality_position[dim] - self.current_position[dim]
                        self.current_position[dim] += diff * attraction_strength
                        # Update COSM agent's position
                        if hasattr(self._cosm_agent, 'current_position'):
                            self._cosm_agent.current_position[dim] = self.current_position[dim]
        
        def update_position_from_experience(self, other_agent, interaction_type: str, outcome: str, learning_rate: float = 0.05):
            """
            Update position from experience (called by relationship graph).
            
            Phase 4: Delegate to COSM agent if it has this method.
            """
            if hasattr(self._cosm_agent, 'update_position_from_experience'):
                # Need to get the COSM agent from the other_agent adapter
                if hasattr(other_agent, '_cosm_agent'):
                    return self._cosm_agent.update_position_from_experience(
                        other_agent._cosm_agent,
                        interaction_type,
                        outcome,
                        learning_rate
                    )
            # If COSM agent doesn't have this method, do nothing
            # Relationship graph will handle it
            pass
    
    return LegacyAgentAdapter(cosm_agent)


def _verify_agent_initialization(agents: List[Agent]) -> None:
    """
    Verify that all agents are properly initialized.
    
    Phase 4: Comprehensive verification of agent setup.
    """
    verification_errors = []
    
    for agent in agents:
        # Check memory initialization
        if not agent.memory_initialized:
            verification_errors.append(f"{agent.name}: Memory not initialized")
        
        # Check personality position
        if not agent.personality_position:
            verification_errors.append(f"{agent.name}: Personality position not initialized")
        
        if not agent.current_position:
            verification_errors.append(f"{agent.name}: Current position not initialized")
        
        # Check conviction spectrums
        if not agent.conviction_spectrums:
            verification_errors.append(f"{agent.name}: Conviction spectrums not initialized")
        
        # Check game properties
        if not agent.conditions.game_properties:
            verification_errors.append(f"{agent.name}: Game properties not initialized")
        
        # Check performance tracking
        if 'performance' not in agent.model_of_reality:
            verification_errors.append(f"{agent.name}: Performance tracking not initialized")
    
    if verification_errors:
        print(f"[create_cosm_agents] WARNING: Verification warnings ({len(verification_errors)}):")
        for error in verification_errors[:5]:  # Show first 5
            print(f"  - {error}")
        if len(verification_errors) > 5:
            print(f"  ... and {len(verification_errors) - 5} more")
    else:
        print(f"[create_cosm_agents] All {len(agents)} agents verified successfully")


def _add_agents_to_relationship_graph(agents: List[Agent]) -> None:
    """
    Add agents to relationship graph.
    
    Phase 4: Ensures agents are registered in relationship system.
    """
    try:
        from agents.relationship_manager import initialize_relationship_graph
        
        # Convert COSM agents to legacy format for relationship manager
        # This is a temporary adapter until relationship_manager is refactored
        legacy_agents = []
        for agent in agents:
            legacy_agent = _create_legacy_agent_adapter(agent)
            legacy_agents.append(legacy_agent)
        
        # Initialize relationship graph
        initialize_relationship_graph(legacy_agents)
        
    except ImportError:
        print("[create_cosm_agents] Relationship manager not available, skipping relationship graph initialization")
    except Exception as e:
        print(f"[create_cosm_agents] Error adding agents to relationship graph: {e}")


def create_network_for_agents(
    agents: List[Agent],
    topology_type: str = "fully_connected",
    network_params: Optional[Dict] = None
) -> AgentNetwork:
    """
    Create and initialize network for agents.
    
    Phase 4: Initializes network with agents and personality positions.
    
    Args:
        agents: List of COSM agents
        topology_type: Network topology type
        network_params: Network configuration parameters
        
    Returns:
        Initialized AgentNetwork
    """
    network = AgentNetwork(
        topology_type=topology_type,
        network_params=network_params
    )
    
    # Initialize topology from agent personalities
    network.initialize_from_agent_personalities(agents)
    
    return network


def _get_personality_templates() -> List[Dict]:
    """
    Get default personality templates.
    
    Phase 4: Preserves personality templates from original create_rpg_agents().
    """
    return [
        {
            "name": "Alex",
            "personality": "The Pragmatist",
            "stats": {"conviction": 30, "skepticism": 25, "focus": 25, "charisma": 15, "insight": 20, "empathy": 15, "resilience": 25},
            "strong_convictions": ["Practical solutions with proven track records", "Cost-effectiveness is paramount"],
            "weak_convictions": ["Innovation has some value", "Speed matters occasionally"],
            "influenced_by": {"The Analyst", "The Traditionalist"},
            "dismisses": {"The Visionary", "The Innovator"}
        },
        {
            "name": "Blake",
            "personality": "The Visionary",
            "stats": {"conviction": 35, "charisma": 30, "insight": 25, "focus": 20, "skepticism": 10, "empathy": 20, "resilience": 15},
            "strong_convictions": ["Transformative change is necessary", "Think big for breakthroughs"],
            "weak_convictions": ["Details can be figured out later", "Stakeholder buy-in matters"],
            "influenced_by": {"The Innovator", "The Optimist"},
            "dismisses": {"The Pragmatist", "The Skeptic", "The Traditionalist"}
        },
        {
            "name": "Casey",
            "personality": "The Analyst",
            "stats": {"insight": 35, "focus": 30, "skepticism": 25, "conviction": 20, "charisma": 15, "empathy": 15, "resilience": 20},
            "strong_convictions": ["Data-driven decisions are superior", "Quantifiable metrics are essential"],
            "weak_convictions": ["Intuition has limited value", "Qualitative factors matter somewhat"],
            "influenced_by": {"The Pragmatist", "The Perfectionist"},
            "dismisses": {"The Visionary", "The Contrarian"}
        },
        {
            "name": "Dakota",
            "personality": "The Skeptic",
            "stats": {"skepticism": 35, "resilience": 30, "conviction": 25, "insight": 25, "focus": 20, "charisma": 10, "empathy": 10},
            "strong_convictions": ["Most solutions have critical flaws", "Rigorous testing prevents disasters"],
            "weak_convictions": ["Some ideas are worth trying", "Optimism can be useful"],
            "influenced_by": {"The Analyst", "The Perfectionist"},
            "dismisses": {"The Optimist", "The Visionary"}
        },
        {
            "name": "Elliot",
            "personality": "The Optimist",
            "stats": {"empathy": 35, "charisma": 30, "focus": 20, "conviction": 15, "skepticism": 10, "insight": 20, "resilience": 20},
            "strong_convictions": ["Collaboration produces best outcomes", "Every idea has potential merit"],
            "weak_convictions": ["Some criticism is valid", "Trade-offs are sometimes necessary"],
            "influenced_by": {"The Diplomat", "The Visionary"},
            "dismisses": {"The Skeptic", "The Contrarian"}
        },
        {
            "name": "Finley",
            "personality": "The Traditionalist",
            "stats": {"conviction": 35, "resilience": 30, "skepticism": 25, "focus": 20, "charisma": 15, "insight": 15, "empathy": 15},
            "strong_convictions": ["Historical methods have stood the test of time", "Radical change is risky"],
            "weak_convictions": ["Some modernization is acceptable", "Efficiency improvements are good"],
            "influenced_by": {"The Pragmatist", "The Skeptic"},
            "dismisses": {"The Innovator", "The Visionary"}
        },
        {
            "name": "Gray",
            "personality": "The Innovator",
            "stats": {"insight": 30, "charisma": 25, "focus": 25, "conviction": 20, "empathy": 20, "skepticism": 15, "resilience": 15},
            "strong_convictions": ["Experimental approaches drive progress", "Challenge conventions for breakthroughs"],
            "weak_convictions": ["Some proven methods work", "Risk management matters"],
            "influenced_by": {"The Visionary", "The Contrarian"},
            "dismisses": {"The Traditionalist", "The Pragmatist"}
        },
        {
            "name": "Harper",
            "personality": "The Diplomat",
            "stats": {"empathy": 35, "charisma": 30, "focus": 25, "conviction": 20, "insight": 20, "skepticism": 15, "resilience": 20},
            "strong_convictions": ["Consensus-building is crucial", "Stakeholder alignment ensures success"],
            "weak_convictions": ["Sometimes decisive action is needed", "Perfect agreement isn't always possible"],
            "influenced_by": {"The Optimist", "The Pragmatist"},
            "dismisses": {"The Contrarian", "The Skeptic"}
        },
        {
            "name": "Indigo",
            "personality": "The Contrarian",
            "stats": {"insight": 30, "conviction": 30, "skepticism": 25, "focus": 20, "charisma": 15, "empathy": 10, "resilience": 20},
            "strong_convictions": ["Conventional wisdom is often wrong", "Questioning assumptions is essential"],
            "weak_convictions": ["Some mainstream ideas have merit", "Collaboration can be productive"],
            "influenced_by": {"The Innovator", "The Skeptic"},
            "dismisses": {"The Diplomat", "The Optimist", "The Traditionalist"}
        },
        {
            "name": "Jordan",
            "personality": "The Perfectionist",
            "stats": {"insight": 35, "conviction": 30, "focus": 30, "skepticism": 25, "resilience": 25, "charisma": 10, "empathy": 15},
            "strong_convictions": ["Comprehensive solutions are mandatory", "Edge cases must be addressed"],
            "weak_convictions": ["Sometimes good enough is acceptable", "Speed has value"],
            "influenced_by": {"The Analyst", "The Skeptic"},
            "dismisses": {"The Optimist", "The Pragmatist"}
        }
    ]

