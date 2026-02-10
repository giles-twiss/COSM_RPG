"""
Debate Reality Function

Comprehensive refactoring from agents/actions.py - all game mechanics moved here.
This is the authoritative source of truth for how actions affect state.

Phase 2: Complete implementation with all mechanics.
"""

from typing import Dict, List, Optional
from cosm.core.agent_action import AgentAction
import random
import math

# Phase 12.3: Import provenance helpers
from cosm.applications.provenance_helpers import (
    track_solution_from_action,
    check_solution_modification
)


# Helper: Bounded stochastic roll
def _roll() -> float:
    """Bounded stochastic roll: 1 + N(0, 0.15) clamped to [0.7, 1.3]"""
    return max(0.7, min(1.3, 1.0 + random.gauss(0, 0.15)))


# Helper: Get EP cost (converted to lifepoint cost)
def _get_action_lifepoint_cost(action_type: str) -> float:
    """
    Get lifepoint cost for action (converted from EP cost).
    
    Phase 2: EP costs converted to lifepoint costs.
    Default mapping: 1 EP = 10 lifepoints
    """
    try:
        from agents.game_mechanics_config import get_ep_cost
        ep_cost = get_ep_cost(action_type)
        return ep_cost * 10.0  # Convert EP to lifepoints
    except ImportError:
        # Fallback costs
        cost_map = {
            'argue': 30.0,      # 3 EP
            'probe': 20.0,      # 2 EP
            'support': 10.0,    # 1 EP
            'defend': 10.0,     # 1 EP
            'undermine': 20.0,  # 2 EP
            'synthesize': 30.0  # 3 EP
        }
        return cost_map.get(action_type, 10.0)


# Helper: Calculate intelligence multiplier (simplified)
def _calculate_intelligence_multiplier(
    agent,
    argument_quality: float = 1.0,
    problem_type: str = "general",
    reasoning_metadata: Optional[Dict] = None
) -> float:
    """
    Calculate intelligence multiplier for damage/healing.
    
    Simplified version - full version uses intelligence_calculator.
    """
    try:
        from agents.intelligence_calculator import calculate_intelligence_damage_multiplier
        return calculate_intelligence_damage_multiplier(
            attacker=agent,
            argument_quality=argument_quality,
            problem_type=problem_type,
            reasoning_metadata=reasoning_metadata
        )
    except (ImportError, AttributeError):
        # Fallback: simple intelligence-based multiplier
        intelligence = agent.intelligence_rating if isinstance(agent.intelligence_rating, (int, float)) else 0.5
        base_mult = 1.0 + (intelligence * 0.2)  # 0.5 -> 1.1x, 1.0 -> 1.2x
        quality_mult = 0.5 + (argument_quality - 0.5) * 1.5  # Map 0.5-1.5 to 0.5-2.0
        return base_mult * quality_mult


# Helper: Calculate knowledge bonus
def _calculate_knowledge_bonus(
    agent,
    problem_type: str = "general",
    action_type: str = "argue"
) -> float:
    """
    Calculate knowledge application bonus.
    
    Simplified version - full version uses intelligence_calculator.
    """
    try:
        from agents.intelligence_calculator import calculate_knowledge_application_bonus
        return calculate_knowledge_application_bonus(
            agent=agent,
            problem_type=problem_type,
            action_type=action_type
        )
    except (ImportError, AttributeError):
        # Fallback: check if agent has semantic memory
        if hasattr(agent, 'memory_semantic') and agent.memory_semantic:
            try:
                knowledge_count = len(agent.memory_semantic.knowledge)
                return 1.0 + min(0.5, knowledge_count * 0.05)  # Up to +50%
            except:
                pass
        return 1.0


# Helper: Get meta-learning bonus
def _get_meta_learning_bonus(
    agent,
    action_type: str,
    problem_type: str = "general"
) -> float:
    """
    Get meta-learning effectiveness bonus.
    
    Simplified version - full version uses agent.get_action_effectiveness_bonus().
    """
    try:
        from agents.game_mechanics_config import get_meta_learning_bonus_config
        meta_config = get_meta_learning_bonus_config()
        if not meta_config.get("enabled", True):
            return 1.0
        
        # Try to get from agent's meta-learning optimizer
        if hasattr(agent, 'meta_learning_optimizer') and agent.meta_learning_optimizer:
            try:
                bonus = agent.meta_learning_optimizer.get_action_effectiveness_bonus(
                    action_type=action_type,
                    problem_type=problem_type,
                    context={"time_pressure": False, "collaboration_available": False}
                )
                if bonus > 1.0:
                    multiplier = meta_config.get("multiplier", 1.15)
                    return 1.0 + (bonus - 1.0) * (multiplier - 1.0) / 0.15
                return bonus
            except:
                pass
    except ImportError:
        pass
    
    return 1.0


# Helper: Get status effects from agent
def _get_status_effects(agent) -> List[str]:
    """Get list of active status effect names from agent."""
    # Status effects stored in game_properties
    status_effects = agent.conditions.game_properties.get('status_effects', [])
    if isinstance(status_effects, list):
        return [e.get('name', e) if isinstance(e, dict) else str(e) for e in status_effects]
    return []


# Helper: Add status effect to agent
def _add_status_effect(agent, effect_name: str, duration: int, effects: Dict[str, float]):
    """Add status effect to agent's game_properties."""
    if 'status_effects' not in agent.conditions.game_properties:
        agent.conditions.game_properties['status_effects'] = []
    
    # Remove existing effect with same name
    status_effects = agent.conditions.game_properties['status_effects']
    status_effects = [e for e in status_effects if e.get('name') != effect_name]
    
    # Add new effect
    status_effects.append({
        'name': effect_name,
        'duration': duration,
        'effects': effects
    })
    agent.conditions.game_properties['status_effects'] = status_effects


# Helper: Get stat modifier from status effects
def _get_stat_modifier(agent, stat_name: str) -> float:
    """Get total modifier for a stat from status effects."""
    modifier = 0.0
    status_effects = agent.conditions.game_properties.get('status_effects', [])
    for effect in status_effects:
        if isinstance(effect, dict):
            effects = effect.get('effects', {})
            if stat_name in effects:
                modifier += effects[stat_name]
    return modifier


# Helper: Tick status effects (reduce duration)
def _tick_status_effects(agent):
    """Reduce duration of all status effects by 1, remove expired ones."""
    if 'status_effects' not in agent.conditions.game_properties:
        return
    
    status_effects = agent.conditions.game_properties['status_effects']
    updated_effects = []
    
    for effect in status_effects:
        if isinstance(effect, dict):
            duration = effect.get('duration', 0) - 1
            if duration > 0:
                effect['duration'] = duration
                updated_effects.append(effect)
    
    agent.conditions.game_properties['status_effects'] = updated_effects


def debate_reality_function(
    current_state: Dict,
    interactions: List[AgentAction],
    agents: Optional[Dict] = None,
    network: Optional = None,
    provenance_tracker=None
) -> Dict:
    """
    Reality function for debate mechanics.
    
    Comprehensive refactoring: All game mechanics moved here from execute_* functions.
    This is the authoritative source of truth for how actions affect state.
    
    Args:
        current_state: Current environment state
        interactions: List of agent actions to process
        
    Returns:
        Updated state after processing all actions
    """
    new_state = current_state.copy()
    # Don't increment round here - it's incremented in consensus mode after timestep
    # Round is managed by the execution loop, not the reality function
    # new_state['round'] = new_state.get('round', 0) + 1
    
    # Get agents from state
    agents = new_state.get('_agents', {})
    
    # Tick status effects for all agents (at start of round)
    for agent in agents.values():
        _tick_status_effects(agent)
    
    # Process each action
    action_results = {}
    
    for action in interactions:
        agent_id = action.agent_id
        action_type = action.action_type
        
        # Get agent
        agent = agents.get(agent_id)
        if not agent:
            continue
        
        # Check if agent can afford action
        action_cost = _get_action_lifepoint_cost(action_type)
        if agent.conditions.lifepoints < action_cost:
            action_results[agent_id] = {
                'success': False,
                'message': 'Insufficient lifepoints',
                'lifepoint_change': 0.0,
                'observation': {
                    'action_type': action_type,
                    'success': False,
                    'effectiveness': 'none'
                }
            }
            continue
        
        # Deduct action cost
        agent.conditions.lifepoints -= action_cost
        
        # Track consecutive argues for spam penalty
        if action_type == "argue":
            consecutive = agent.conditions.game_properties.get('consecutive_argues', 0) + 1
            agent.conditions.game_properties['consecutive_argues'] = consecutive
        else:
            agent.conditions.game_properties['consecutive_argues'] = 0
        
        # Phase 12.3: Track solutions from any action before processing (except synthesize which handles its own)
        solution_id = None
        if provenance_tracker and action_type != "synthesize":
            try:
                timestep = new_state.get('timestep', new_state.get('round', 0))
                # Get existing solutions for modification checking
                existing_solution_ids = list(provenance_tracker.provenance_records.keys())
                
                # Check if this action modifies an existing solution
                modified_solution_id = check_solution_modification(
                    action, agent, timestep,
                    provenance_tracker, existing_solution_ids
                )
                
                # If not a modification, track as new solution if it contains one
                if not modified_solution_id:
                    solution_id = track_solution_from_action(
                        action, agent, timestep,
                        provenance_tracker, new_state
                    )
                else:
                    solution_id = modified_solution_id
            except Exception as e:
                # Provenance tracking is optional - don't fail if it errors
                from cosm.utils.logging_utils import get_logger
                logger = get_logger("cosm.applications.debate_reality")
                logger.warning("Error in provenance tracking: %s", e)
        
        # Process action based on type
        if action_type == "argue":
            result = _process_argue_action(action, agents, new_state)
        elif action_type == "probe":
            result = _process_probe_action(action, agents, new_state)
        elif action_type == "support":
            result = _process_support_action(action, agents, new_state)
        elif action_type == "defend":
            result = _process_defend_action(action, agents, new_state)
        elif action_type == "undermine":
            result = _process_undermine_action(action, agents, new_state)
        elif action_type == "synthesize":
            result = _process_synthesize_action(action, agents, new_state, provenance_tracker)
        else:
            result = {'success': False, 'message': f'Unknown action: {action_type}'}
        
        # Phase 12.3: Store solution_id in result if tracked (synthesize already includes it)
        if solution_id and 'solution_id' not in result:
            result['solution_id'] = solution_id
        
        # Store results
        action_results[agent_id] = {
            'lifepoint_change': result.get('lifepoint_change', 0.0),
            'new_information': result.get('observation', {}),
            'status_effects': result.get('status_effects', []),
            'success': result.get('success', False),
            'influence_applied': result.get('influence_applied', False),
            'influence_strength': result.get('influence_strength', 0.0),
            'damage': result.get('damage', 0.0),
            'healing': result.get('healing', 0.0),
            'progress': result.get('progress', 0.0)
        }
        
        # Phase 5: Update combat_log
        if 'combat_log' not in new_state:
            new_state['combat_log'] = []
        
        round_num = new_state.get('round', 0)
        combat_log_entry = {
            'round': round_num,
            'agent': agent.name,
            'action': {
                'type': action_type,
                'target': action.action_parameters.get('target'),
                'reasoning': action.action_parameters.get('reasoning', '')
            },
            'result': {
                'success': result.get('success', False),
                'message': result.get('message', ''),
                'damage': result.get('damage', 0.0),
                'healing': result.get('healing', 0.0),
                'progress': result.get('progress', 0.0)
            }
        }
        new_state['combat_log'].append(combat_log_entry)
        
        # Phase 5: Update objective_progress from synthesize actions
        if action_type == 'synthesize' and result.get('progress', 0.0) > 0:
            current_progress = new_state.get('objective_progress', 0.0)
            new_progress = min(100.0, current_progress + result['progress'])
            new_state['objective_progress'] = new_progress
        
        # Update agent conditions from results
        if result.get('lifepoint_change'):
            target_id = result.get('target_id')
            if target_id and target_id in agents:
                target = agents[target_id]
                target.conditions.lifepoints += result['lifepoint_change']
                # Ensure lifepoints don't go below 0
                target.conditions.lifepoints = max(0.0, target.conditions.lifepoints)
                
                # Check for silence (HP reaches 0)
                if target.conditions.lifepoints <= 0:
                    target.conditions.lifepoints = 1.0  # Minimum
                    target.conditions.game_properties['silenced'] = True
                    target.conditions.game_properties['silenced_turns'] = 1
        
        # Apply status effects
        if result.get('status_effects'):
            for status_effect in result['status_effects']:
                if isinstance(status_effect, dict):
                    target_id = status_effect.get('target_id', agent_id)
                    if target_id in agents:
                        target = agents[target_id]
                        _add_status_effect(
                            target,
                            status_effect['name'],
                            status_effect['duration'],
                            status_effect.get('effects', {})
                        )
        
        # Update performance tracking
        if 'performance' not in agent.model_of_reality:
            agent.model_of_reality['performance'] = {}
        
        if result.get('damage', 0) > 0:
            if 'total_damage_dealt' not in agent.model_of_reality['performance']:
                agent.model_of_reality['performance']['total_damage_dealt'] = 0.0
            agent.model_of_reality['performance']['total_damage_dealt'] += result['damage']
        
        if result.get('healing', 0) > 0:
            if 'total_healing_done' not in agent.model_of_reality['performance']:
                agent.model_of_reality['performance']['total_healing_done'] = 0.0
            agent.model_of_reality['performance']['total_healing_done'] += result['healing']
        
        if result.get('progress', 0) > 0:
            if 'total_progress_contributed' not in agent.model_of_reality['performance']:
                agent.model_of_reality['performance']['total_progress_contributed'] = 0.0
            agent.model_of_reality['performance']['total_progress_contributed'] += result['progress']
    
    # Tick silenced turns
    for agent in agents.values():
        if agent.conditions.game_properties.get('silenced', False):
            silenced_turns = agent.conditions.game_properties.get('silenced_turns', 0) - 1
            if silenced_turns <= 0:
                agent.conditions.game_properties['silenced'] = False
                agent.conditions.game_properties['silenced_turns'] = 0
            else:
                agent.conditions.game_properties['silenced_turns'] = silenced_turns
    
    # Phase 3: Process influence propagation through network
    network = new_state.get('_network')
    if network:
        round_num = new_state.get('round', 0)
        for action in interactions:
            agent_id = action.agent_id
            result = action_results.get(agent_id, {})
            
            # Process influence propagation through network topology
            if result.get('influence_applied', False):
                try:
                    network.process_influence_propagation(
                        action=action,
                        result=result,
                        agents=agents,
                        round_num=round_num
                    )
                except Exception as e:
                    print(f"[debate_reality] Error processing influence propagation: {e}")
    
    new_state['action_results'] = action_results
    return new_state


def _process_argue_action(action: AgentAction, agents: Dict, state: Dict) -> Dict:
    """
    Process argue action with full mechanics.
    
    Refactored: Moved from execute_argue() to reality function.
    Includes: hit chance, damage calculation, critical hits, status effects, influence.
    """
    attacker = agents[action.agent_id]
    target_name = action.action_parameters.get('target')
    target = next((a for a in agents.values() if a.name == target_name), None)
    
    if not target:
        return {'success': False, 'message': 'Target not found'}
    
    # Get parameters
    argument_quality = action.action_parameters.get('argument_quality', 1.0)
    problem_type = action.action_parameters.get('problem_type', 'general')
    reasoning_metadata = action.action_parameters.get('reasoning_metadata')
    round_num = state.get('round', 0)
    
    # Hit chance calculation
    attacker_focus = attacker.conditions.game_properties.get('focus', 20.0) + _get_stat_modifier(attacker, 'focus')
    target_focus = target.conditions.game_properties.get('focus', 20.0) + _get_stat_modifier(target, 'focus')
    
    consecutive_argues = attacker.conditions.game_properties.get('consecutive_argues', 0)
    focus_penalty = (consecutive_argues - 1) * 0.1
    
    hit_chance = max(0.35, min(0.95, 
        0.65 + 0.01 * (attacker_focus - target_focus) - focus_penalty
    ))
    
    if random.random() > hit_chance:
        return {
            'success': False,
            'message': f"{attacker.name}'s argument missed {target.name}!",
            'observation': {
                'action_type': 'argue',
                'success': False,
                'damage_dealt': 0,
                'critical_hit': False,
                'target_hp_after': target.conditions.lifepoints,
                'target_silenced': target.conditions.game_properties.get('silenced', False),
                'status_effects': _get_status_effects(target),
                'effectiveness': 'none'
            }
        }
    
    # Base damage calculation
    try:
        from agents.game_mechanics_config import get_argue_damage_coefficients
        damage_coeffs = get_argue_damage_coefficients()
    except ImportError:
        damage_coeffs = {'influence': 0.3, 'charisma': 0.2, 'insight': 0.2}
    
    influence = attacker.conditions.game_properties.get('influence', 0.0)
    charisma = attacker.conditions.game_properties.get('charisma', 0.0)
    insight = attacker.conditions.game_properties.get('insight', 0.0)
    
    base_damage = (
        influence * damage_coeffs['influence'] +
        charisma * damage_coeffs['charisma'] +
        insight * damage_coeffs['insight']
    ) * _roll()
    
    # Apply Inspired buff
    if 'Inspired' in _get_status_effects(attacker):
        base_damage *= 1.15
    
    # Apply influence multiplier (personality compatibility)
    influence_mult = _get_influence_multiplier(attacker, target, argument_quality)
    base_damage *= influence_mult
    
    # Apply intelligence multiplier
    intelligence_multiplier = _calculate_intelligence_multiplier(
        attacker, argument_quality, problem_type, reasoning_metadata
    )
    base_damage *= intelligence_multiplier
    
    # Apply knowledge bonus
    knowledge_bonus = _calculate_knowledge_bonus(attacker, problem_type, 'argue')
    base_damage *= knowledge_bonus
    
    # Apply meta-learning bonus
    meta_learning_bonus = _get_meta_learning_bonus(attacker, 'argue', problem_type)
    base_damage *= meta_learning_bonus
    
    # Apply spam penalty
    try:
        from agents.game_mechanics_config import get_spam_penalty_config
        spam_config = get_spam_penalty_config()
        if spam_config.get('enabled', True):
            spam_penalty = 1.0 - (consecutive_argues - 1) * spam_config.get('per_argue', 0.05)
            spam_penalty = max(spam_config.get('minimum', 0.7), spam_penalty)
            base_damage *= spam_penalty
    except ImportError:
        pass
    
    # Apply Exposed debuff on defender
    exposed_mult = 0.85 if 'Exposed' in _get_status_effects(target) else 1.0
    
    # Defense calculation
    target_skepticism = target.conditions.game_properties.get('skepticism', 20.0) + _get_stat_modifier(target, 'skepticism')
    target_conviction = target.conditions.game_properties.get('conviction', 20.0) + _get_stat_modifier(target, 'conviction')
    
    # Grit bonus (low HP defense boost)
    max_hp = target.conditions.game_properties.get('max_hp', target.conditions.lifepoints)
    if target.conditions.lifepoints < 0.3 * max_hp:
        target_skepticism += 10
    
    effective_damage = base_damage * exposed_mult * (1 - target_skepticism * 0.01) * (1 - target_conviction * 0.015)
    
    # Critical hit check
    attacker_insight = attacker.conditions.game_properties.get('insight', 20.0) + _get_stat_modifier(attacker, 'insight')
    target_resilience = target.conditions.game_properties.get('resilience', 20.0) + _get_stat_modifier(target, 'resilience')
    
    crit_chance = max(0.02, min(0.30,
        0.05 + 0.005 * (attacker_insight - target_resilience)
    ))
    
    is_crit = random.random() < crit_chance
    if is_crit:
        effective_damage *= 1.5
        # Apply Confused status on crit
        status_effects = [{
            'target_id': target.agent_id,
            'name': 'Confused',
            'duration': 2,
            'effects': {'focus': -10, 'insight': -10}
        }]
    else:
        status_effects = []
    
    # Apply damage
    lifepoint_change = -effective_damage
    
    # Check for influence
    influence_applied = False
    influence_strength = 0.0
    if effective_damage > 10.0:  # Threshold for influence
        influence_applied = True
        # Calculate effectiveness (0.0 to 1.0)
        max_expected_damage = 50.0
        base_effectiveness = min(1.0, effective_damage / max_expected_damage)
        if is_crit:
            base_effectiveness = min(1.0, base_effectiveness * 1.2)
        if intelligence_multiplier > 1.2:
            base_effectiveness = min(1.0, base_effectiveness * 1.1)
        influence_strength = base_effectiveness
    
    return {
        'success': True,
        'target_id': target.agent_id,
        'lifepoint_change': lifepoint_change,
        'damage': effective_damage,
        'is_crit': is_crit,
        'influence_applied': influence_applied,
        'influence_strength': influence_strength,
        'status_effects': status_effects,
        'observation': {
            'action_type': 'argue',
            'success': True,
            'damage_dealt': effective_damage,
            'critical_hit': is_crit,
            'target_hp_after': target.conditions.lifepoints + lifepoint_change,
            'target_silenced': target.conditions.lifepoints + lifepoint_change <= 1.0,
            'status_effects': _get_status_effects(target),
            'intelligence_multiplier': intelligence_multiplier,
            'knowledge_bonus': knowledge_bonus,
            'effectiveness': 'high' if is_crit or effective_damage > 25 else 'medium' if effective_damage > 15 else 'low'
        }
    }


def _process_probe_action(action: AgentAction, agents: Dict, state: Dict) -> Dict:
    """
    Process probe action with full mechanics.
    
    Refactored: Moved from execute_probe() to reality function.
    Includes: hit chance, damage, Exposed status, knowledge extraction, Open-minded on crit.
    """
    attacker = agents[action.agent_id]
    target_name = action.action_parameters.get('target')
    target = next((a for a in agents.values() if a.name == target_name), None)
    
    if not target:
        return {'success': False, 'message': 'Target not found'}
    
    # Get parameters
    argument_quality = action.action_parameters.get('argument_quality', 1.0)
    problem_type = action.action_parameters.get('problem_type', 'general')
    reasoning_metadata = action.action_parameters.get('reasoning_metadata')
    round_num = state.get('round', 0)
    
    # Hit chance
    attacker_insight = attacker.conditions.game_properties.get('insight', 20.0) + _get_stat_modifier(attacker, 'insight')
    target_focus = target.conditions.game_properties.get('focus', 20.0) + _get_stat_modifier(target, 'focus')
    
    hit_chance = max(0.35, min(0.95,
        0.70 + 0.01 * (attacker_insight - target_focus)
    ))
    
    if random.random() > hit_chance:
        return {
            'success': False,
            'message': f"{attacker.name}'s probe of {target.name} found nothing!",
            'observation': {
                'action_type': 'probe',
                'success': False,
                'effectiveness': 'none'
            }
        }
    
    # Apply Exposed status
    status_effects = [{
        'target_id': target.agent_id,
        'name': 'Exposed',
        'duration': 2,
        'effects': {'skepticism': -15}
    }]
    
    # Calculate damage
    target_skepticism = target.conditions.game_properties.get('skepticism', 20.0) + _get_stat_modifier(target, 'skepticism')
    base_damage = (0.3 * attacker.conditions.game_properties.get('influence', 0.0) +
                   0.5 * attacker_insight) * _roll() * (1 - target_skepticism * 0.01)
    
    # Apply intelligence multiplier
    intelligence_multiplier = _calculate_intelligence_multiplier(
        attacker, argument_quality, problem_type, reasoning_metadata
    )
    base_damage *= intelligence_multiplier
    
    # Apply knowledge bonus
    knowledge_bonus = _calculate_knowledge_bonus(attacker, problem_type, 'probe')
    damage = base_damage * knowledge_bonus
    
    # Apply meta-learning bonus
    meta_learning_bonus = _get_meta_learning_bonus(attacker, 'probe', problem_type)
    damage *= meta_learning_bonus
    
    # Critical hit check (for Open-minded)
    target_resilience = target.conditions.game_properties.get('resilience', 20.0) + _get_stat_modifier(target, 'resilience')
    crit_chance = max(0.02, min(0.30,
        0.08 + 0.005 * (attacker_insight - target_resilience)
    ))
    
    is_crit = random.random() < crit_chance
    if is_crit:
        status_effects.append({
            'target_id': target.agent_id,
            'name': 'Open-minded',
            'duration': 2,
            'effects': {'conviction': -15}
        })
    
    # Knowledge extraction (Phase 3: Network topology constraint)
    extracted_knowledge = []
    extracted_info = {}
    
    # Phase 3: Check if attacker can extract knowledge from target (network topology)
    network = state.get('_network')
    can_extract = True
    if network:
        # Check if attacker is connected to target in network
        connected_agents = network.get_connections(attacker.agent_id)
        if target.agent_id not in connected_agents:
            can_extract = False
            # Check trust threshold
            key = (attacker.agent_id, target.agent_id)
            trust = network.connection_weights.get(key, 0.0) if hasattr(network, 'connection_weights') else 0.0
            if trust < 0.3:  # Low trust threshold for knowledge extraction
                can_extract = False
    
    if can_extract and hasattr(target, 'memory_semantic') and target.memory_semantic:
        try:
            # Extract relevant knowledge
            relevant_knowledge = target.memory_semantic.retrieve_relevant(
                query=problem_type,
                problem_type=problem_type
            )[:2]  # Top 2 items
            
            for knowledge in relevant_knowledge:
                # Create learned copy for attacker
                if hasattr(attacker, 'memory_semantic') and attacker.memory_semantic:
                    try:
                        from agents.memory.semantic import SemanticMemory
                        import uuid
                        from datetime import datetime
                        from agents.game_mechanics_config import get_knowledge_sharing_config
                        
                        knowledge_config = get_knowledge_sharing_config()
                        confidence_mult = knowledge_config.get('confidence_probe', 0.6) if knowledge_config.get('enabled', True) else 0.6
                        
                        learned_knowledge = SemanticMemory(
                            knowledge_id=f"probed_{uuid.uuid4().hex[:8]}",
                            knowledge_type=knowledge.knowledge_type,
                            content=knowledge.content,
                            confidence=knowledge.confidence * confidence_mult,
                            source_episodes=[],
                            extraction_round=round_num,
                            last_updated=datetime.now(),
                            applicable_problem_types=knowledge.applicable_problem_types,
                            applicable_actions=knowledge.applicable_actions,
                            learned_from=target.name
                        )
                        
                        attacker.memory_semantic.add_knowledge(learned_knowledge)
                        extracted_knowledge.append(learned_knowledge.content[:50])
                    except Exception as e:
                        print(f"[probe] Error extracting knowledge: {e}")
        except Exception as e:
            print(f"[probe] Error in knowledge extraction: {e}")
    
    # Extract information about target
    extracted_info = {
        'opponent_personality': target.personality.get('type', 'unknown'),
        'opponent_intelligence': target.intelligence_rating if isinstance(target.intelligence_rating, (int, float)) else 0.5,
        'opponent_hp_percentage': target.conditions.lifepoints / target.conditions.game_properties.get('max_hp', target.conditions.lifepoints),
        'opponent_status_effects': _get_status_effects(target)
    }
    
    # Store probed information in attacker's memory
    if hasattr(attacker, 'memory_episodic'):
        # This would be stored as an episode - simplified for now
        pass
    
    lifepoint_change = -damage
    
    # Check for influence
    influence_applied = False
    influence_strength = 0.0
    if damage > 0:
        influence_applied = True
        max_expected_damage = 50.0
        base_effectiveness = min(1.0, damage / max_expected_damage)
        if is_crit:
            base_effectiveness = min(1.0, base_effectiveness * 1.2)
        if len(extracted_knowledge) > 0:
            base_effectiveness = min(1.0, base_effectiveness * (1.0 + len(extracted_knowledge) * 0.05))
        influence_strength = base_effectiveness
    
    return {
        'success': True,
        'target_id': target.agent_id,
        'lifepoint_change': lifepoint_change,
        'damage': damage,
        'is_crit': is_crit,
        'influence_applied': influence_applied,
        'influence_strength': influence_strength,
        'status_effects': status_effects,
        'observation': {
            'action_type': 'probe',
            'success': True,
            'damage_dealt': damage,
            'critical_hit': is_crit,
            'target_hp_after': target.conditions.lifepoints + lifepoint_change,
            'status_effects': _get_status_effects(target),
            'exposed_applied': True,
            'open_minded_applied': is_crit,
            'intelligence_multiplier': intelligence_multiplier,
            'knowledge_bonus': knowledge_bonus,
            'extracted_info': extracted_info,
            'knowledge_extracted': len(extracted_knowledge),
            'effectiveness': 'high' if is_crit else 'medium' if damage > 10 else 'low'
        }
    }


def _process_support_action(action: AgentAction, agents: Dict, state: Dict) -> Dict:
    """
    Process support action with full mechanics.
    
    Refactored: Moved from execute_support() to reality function.
    Includes: healing calculation, Inspired status, knowledge sharing, collaboration bonus.
    """
    supporter = agents[action.agent_id]
    target_name = action.action_parameters.get('target')
    target = next((a for a in agents.values() if a.name == target_name), None)
    
    if not target:
        return {'success': False, 'message': 'Target not found'}
    
    # Get parameters
    argument_quality = action.action_parameters.get('argument_quality', 1.0)
    problem_type = action.action_parameters.get('problem_type', 'general')
    reasoning_metadata = action.action_parameters.get('reasoning_metadata')
    round_num = state.get('round', 0)
    
    # Calculate base heal
    empathy = supporter.conditions.game_properties.get('empathy', 20.0) + _get_stat_modifier(supporter, 'empathy')
    influence = supporter.conditions.game_properties.get('influence', 0.0)
    
    base_heal = (0.5 * empathy + 0.2 * influence) * _roll()
    
    # Apply intelligence healing multiplier
    try:
        from agents.intelligence_calculator import calculate_intelligence_healing_multiplier
        intelligence_multiplier = calculate_intelligence_healing_multiplier(
            supporter=supporter,
            argument_quality=argument_quality,
            problem_type=problem_type,
            reasoning_metadata=reasoning_metadata
        )
    except (ImportError, AttributeError):
        intelligence_multiplier = _calculate_intelligence_multiplier(supporter, argument_quality, problem_type, reasoning_metadata)
    
    heal = base_heal * intelligence_multiplier
    
    # Apply collaboration bonus
    try:
        from agents.game_mechanics_config import get_collaboration_bonus_config
        collab_config = get_collaboration_bonus_config()
        if collab_config.get('enabled', True):
            heal *= collab_config.get('multiplier', 1.1)
    except ImportError:
        pass
    
    # Apply intelligence rating bonus
    try:
        from agents.game_mechanics_config import get_intelligence_scaling_config
        intel_config = get_intelligence_scaling_config()
        if intel_config.get('enabled', True):
            supporter_intelligence = supporter.intelligence_rating if isinstance(supporter.intelligence_rating, (int, float)) else 0.5
            intelligence_heal_bonus = 1.0 + (supporter_intelligence / 100.0) * intel_config.get('heal_bonus_max', 0.2)
            heal *= intelligence_heal_bonus
    except ImportError:
        pass
    
    # Apply meta-learning bonus
    meta_learning_bonus = _get_meta_learning_bonus(supporter, 'support', problem_type)
    heal *= meta_learning_bonus
    
    # Cap healing at max HP
    max_hp = target.conditions.game_properties.get('max_hp', target.conditions.lifepoints)
    heal = min(heal, max_hp - target.conditions.lifepoints)
    
    lifepoint_change = heal
    
    # Apply Inspired status
    status_effects = [{
        'target_id': target.agent_id,
        'name': 'Inspired',
        'duration': 2,
        'effects': {}
    }]
    
    # Knowledge sharing (Phase 3: Network topology constraint)
    shared_knowledge_count = 0
    
    # Phase 3: Check if supporter can share knowledge with target (network topology)
    network = state.get('_network')
    can_share = True
    if network:
        # Check if supporter is connected to target in network
        connected_agents = network.get_connections(supporter.agent_id)
        if target.agent_id not in connected_agents:
            can_share = False
            # Check trust threshold
            key = (supporter.agent_id, target.agent_id)
            trust = network.connection_weights.get(key, 0.0) if hasattr(network, 'connection_weights') else 0.0
            if trust < 0.4:  # Higher trust threshold for supportive knowledge sharing
                can_share = False
    
    if can_share and hasattr(supporter, 'memory_semantic') and supporter.memory_semantic:
        try:
            relevant_knowledge = supporter.memory_semantic.retrieve_relevant(
                query=problem_type,
                problem_type=problem_type
            )[:2]  # Top 2 items
            
            for knowledge in relevant_knowledge:
                if hasattr(target, 'memory_semantic') and target.memory_semantic:
                    try:
                        from agents.memory.semantic import SemanticMemory
                        import uuid
                        from datetime import datetime
                        
                        learned_knowledge = SemanticMemory(
                            knowledge_id=f"supported_{uuid.uuid4().hex[:8]}",
                            knowledge_type=knowledge.knowledge_type,
                            content=knowledge.content,
                            confidence=knowledge.confidence * 0.8,  # Higher confidence (supportive sharing)
                            source_episodes=[],
                            extraction_round=round_num,
                            last_updated=datetime.now(),
                            applicable_problem_types=knowledge.applicable_problem_types,
                            applicable_actions=knowledge.applicable_actions,
                            learned_from=supporter.name
                        )
                        
                        target.memory_semantic.add_knowledge(learned_knowledge)
                        shared_knowledge_count += 1
                    except Exception as e:
                        print(f"[support] Error sharing knowledge: {e}")
        except Exception as e:
            print(f"[support] Error in knowledge sharing: {e}")
    
    return {
        'success': True,
        'target_id': target.agent_id,
        'lifepoint_change': lifepoint_change,
        'healing': heal,
        'influence_applied': False,
        'status_effects': status_effects,
        'observation': {
            'action_type': 'support',
            'success': True,
            'healing_done': heal,
            'target_hp_after': target.conditions.lifepoints + lifepoint_change,
            'target_hp_before': target.conditions.lifepoints,
            'status_effects': _get_status_effects(target),
            'inspired_applied': True,
            'intelligence_multiplier': intelligence_multiplier,
            'knowledge_shared': shared_knowledge_count,
            'effectiveness': 'high' if heal > 20 else 'medium' if heal > 10 else 'low'
        }
    }


def _process_defend_action(action: AgentAction, agents: Dict, state: Dict) -> Dict:
    """
    Process defend action.
    
    Refactored: Moved from execute_defend() to reality function.
    Applies Shielded status.
    """
    defender = agents[action.agent_id]
    
    # Apply Shielded status
    status_effects = [{
        'target_id': defender.agent_id,
        'name': 'Shielded',
        'duration': 2,
        'effects': {'skepticism': 20}
    }]
    
    return {
        'success': True,
        'target_id': defender.agent_id,
        'lifepoint_change': 0.0,
        'influence_applied': False,
        'status_effects': status_effects,
        'observation': {
            'action_type': 'defend',
            'success': True,
            'status_effects': _get_status_effects(defender),
            'shielded_applied': True,
            'effectiveness': 'high'  # Defend always succeeds if EP available
        }
    }


def _process_undermine_action(action: AgentAction, agents: Dict, state: Dict) -> Dict:
    """
    Process undermine action with full mechanics.
    
    Refactored: Moved from execute_undermine() to reality function.
    Includes: success chance, damage, Confused status.
    """
    attacker = agents[action.agent_id]
    target_name = action.action_parameters.get('target')
    target = next((a for a in agents.values() if a.name == target_name), None)
    
    if not target:
        return {'success': False, 'message': 'Target not found'}
    
    # Get parameters
    argument_quality = action.action_parameters.get('argument_quality', 1.0)
    problem_type = action.action_parameters.get('problem_type', 'general')
    reasoning_metadata = action.action_parameters.get('reasoning_metadata')
    
    # Success chance (test vs conviction)
    attacker_insight = attacker.conditions.game_properties.get('insight', 20.0) + _get_stat_modifier(attacker, 'insight')
    target_conviction = target.conditions.game_properties.get('conviction', 20.0) + _get_stat_modifier(target, 'conviction')
    
    success_chance = max(0.3, min(0.9,
        0.6 - 0.01 * (target_conviction - attacker_insight)
    ))
    
    if random.random() > success_chance:
        return {
            'success': False,
            'message': f"{attacker.name}'s undermining of {target.name} failed!",
            'observation': {
                'action_type': 'undermine',
                'success': False,
                'effectiveness': 'none'
            }
        }
    
    # Apply Confused status
    status_effects = [{
        'target_id': target.agent_id,
        'name': 'Confused',
        'duration': 2,
        'effects': {'focus': -15, 'insight': -15}
    }]
    
    # Calculate damage
    base_damage = 0.3 * attacker.conditions.game_properties.get('influence', 0.0) * _roll()
    
    # Apply intelligence multiplier
    intelligence_multiplier = _calculate_intelligence_multiplier(
        attacker, argument_quality, problem_type, reasoning_metadata
    )
    base_damage *= intelligence_multiplier
    
    # Apply knowledge bonus
    knowledge_bonus = _calculate_knowledge_bonus(attacker, problem_type, 'undermine')
    damage = base_damage * knowledge_bonus
    
    # Apply meta-learning bonus
    meta_learning_bonus = _get_meta_learning_bonus(attacker, 'undermine', problem_type)
    damage *= meta_learning_bonus
    
    lifepoint_change = -damage
    
    return {
        'success': True,
        'target_id': target.agent_id,
        'lifepoint_change': lifepoint_change,
        'damage': damage,
        'influence_applied': False,
        'status_effects': status_effects,
        'observation': {
            'action_type': 'undermine',
            'success': True,
            'damage_dealt': damage,
            'target_hp_after': target.conditions.lifepoints + lifepoint_change,
            'status_effects': _get_status_effects(target),
            'confused_applied': True,
            'intelligence_multiplier': intelligence_multiplier,
            'knowledge_bonus': knowledge_bonus,
            'effectiveness': 'high' if damage > 10 else 'medium'
        }
    }


def _process_synthesize_action(
    action: AgentAction,
    agents: Dict,
    state: Dict,
    provenance_tracker=None
) -> Dict:
    """
    Process synthesize action with full mechanics.
    
    Refactored: Moved from execute_synthesize() to reality function.
    Includes: progress calculation, knowledge sharing, intelligence bonuses.
    """
    synthesizer = agents[action.agent_id]
    
    # Get parameters
    problem_type = action.action_parameters.get('problem_type', 'general')
    reasoning_metadata = action.action_parameters.get('reasoning_metadata')
    round_num = state.get('round', 0)
    
    # Base progress calculation
    insight = synthesizer.conditions.game_properties.get('insight', 20.0) + _get_stat_modifier(synthesizer, 'insight')
    empathy = synthesizer.conditions.game_properties.get('empathy', 20.0) + _get_stat_modifier(synthesizer, 'empathy')
    level = synthesizer.conditions.game_properties.get('level', 1)
    
    avg_stat = (insight + empathy) / 2
    base_progress = 10.0 + 0.1 * (avg_stat + level)
    
    # Intelligence-based progress bonus
    intelligence_rating = synthesizer.intelligence_rating if isinstance(synthesizer.intelligence_rating, (int, float)) else 0.5
    try:
        from agents.game_mechanics_config import get_intelligence_scaling_config
        intel_config = get_intelligence_scaling_config()
        if intel_config.get('enabled', True):
            intelligence_bonus = (intelligence_rating / 100.0) * intel_config.get('progress_bonus_max', 10.0)
            base_progress += intelligence_bonus
    except ImportError:
        intelligence_bonus = (intelligence_rating / 100.0) * 10.0
        base_progress += intelligence_bonus
    
    # Knowledge application bonus
    knowledge_bonus_mult = _calculate_knowledge_bonus(synthesizer, problem_type, 'synthesize')
    knowledge_progress_bonus = (knowledge_bonus_mult - 1.0) * 10.0
    base_progress += knowledge_progress_bonus
    
    # Reasoning depth bonus
    if reasoning_metadata:
        techniques_used = reasoning_metadata.get('techniques_used', {})
        if techniques_used.get('tot'):
            base_progress += 3.0
        elif techniques_used.get('reflection'):
            base_progress += 2.0
        elif techniques_used.get('react'):
            base_progress += 1.5
    
    # Count alive allies
    alive_allies = sum(1 for a in agents.values() 
                      if a.agent_id != synthesizer.agent_id and a.conditions.lifepoints > 0)
    ally_bonus = 0.5 * alive_allies
    
    # Debuff bonus
    debuff_bonus = 0
    for other in agents.values():
        if other.agent_id != synthesizer.agent_id:
            other_statuses = _get_status_effects(other)
            if any(status in ['Confused', 'Open-minded', 'Exposed'] for status in other_statuses):
                debuff_bonus += 1.0
    
    total_progress = base_progress + ally_bonus + debuff_bonus
    
    # Cap progress
    try:
        from agents.game_mechanics_config import get_synthesize_progress_config
        progress_config = get_synthesize_progress_config()
        total_progress = min(progress_config.get('max', 25.0), total_progress)
    except ImportError:
        total_progress = min(25.0, total_progress)
    
    # Knowledge sharing (Phase 3: Network topology constraint)
    shared_knowledge_count = 0
    
    # Phase 3: Check network topology for knowledge sharing
    network = state.get('_network')
    connected_agents_for_sharing = []
    if network:
        # Get agents that synthesizer is connected to
        connected_agent_ids = network.get_connections(synthesizer.agent_id)
        connected_agents_for_sharing = [
            agents[aid] for aid in connected_agent_ids
            if aid in agents and agents[aid].conditions.lifepoints > 0
        ]
    else:
        # No network - share with all alive agents (backward compatibility)
        connected_agents_for_sharing = [
            a for a in agents.values()
            if a.agent_id != synthesizer.agent_id and a.conditions.lifepoints > 0
        ]
    
    if hasattr(synthesizer, 'memory_semantic') and synthesizer.memory_semantic:
        try:
            relevant_knowledge = synthesizer.memory_semantic.retrieve_relevant(
                query=problem_type,
                problem_type=problem_type
            )[:3]  # Top 3 items
            
            for other_agent in connected_agents_for_sharing:
                # Additional trust check for synthesize (more selective)
                if network:
                    key = (synthesizer.agent_id, other_agent.agent_id)
                    trust = network.connection_weights.get(key, 0.0) if hasattr(network, 'connection_weights') else 0.0
                    if trust < 0.5:  # Higher trust threshold for synthesize knowledge sharing
                        continue
                    for knowledge in relevant_knowledge:
                        if hasattr(other_agent, 'memory_semantic') and other_agent.memory_semantic:
                            try:
                                from agents.memory.semantic import SemanticMemory
                                import uuid
                                from datetime import datetime
                                from agents.game_mechanics_config import get_knowledge_sharing_config
                                
                                knowledge_config = get_knowledge_sharing_config()
                                confidence_mult = knowledge_config.get('confidence_synthesize', 0.7) if knowledge_config.get('enabled', True) else 0.7
                                
                                learned_knowledge = SemanticMemory(
                                    knowledge_id=f"learned_{uuid.uuid4().hex[:8]}",
                                    knowledge_type=knowledge.knowledge_type,
                                    content=knowledge.content,
                                    confidence=knowledge.confidence * confidence_mult,
                                    source_episodes=[],
                                    extraction_round=round_num,
                                    last_updated=datetime.now(),
                                    applicable_problem_types=knowledge.applicable_problem_types,
                                    applicable_actions=knowledge.applicable_actions,
                                    learned_from=synthesizer.name
                                )
                                
                                other_agent.memory_semantic.add_knowledge(learned_knowledge)
                                shared_knowledge_count += 1
                            except Exception as e:
                                print(f"[synthesize] Error sharing knowledge: {e}")
        except Exception as e:
            print(f"[synthesize] Error in knowledge sharing: {e}")
    
    return {
        'success': True,
        'target_id': synthesizer.agent_id,
        'lifepoint_change': 0.0,
        'progress': total_progress,
        'influence_applied': False,
        'observation': {
            'action_type': 'synthesize',
            'success': True,
            'progress_contributed': total_progress,
            'intelligence_bonus': intelligence_bonus,
            'knowledge_bonus': knowledge_progress_bonus,
            'knowledge_shared': shared_knowledge_count,
            'effectiveness': 'high' if total_progress > 20 else 'medium' if total_progress > 10 else 'low'
        }
    }


# Helper: Get influence multiplier (personality compatibility)
def _get_influence_multiplier(attacker, target, argument_quality: float = 1.0) -> float:
    """
    Calculate influence multiplier based on personality compatibility.
    
    Simplified version - full version uses agent.get_influence_multiplier().
    """
    try:
        # Try to use agent's method if available
        if hasattr(attacker, 'get_influence_multiplier'):
            return attacker.get_influence_multiplier(
                target.personality.get('type', ''),
                argument_quality=argument_quality,
                target_agent=target
            )
    except:
        pass
    
    # Fallback: simple personality compatibility
    attacker_personality = attacker.personality.get('type', '')
    target_personality = target.personality.get('type', '')
    
    # Check if target is easily influenced by attacker's personality
    if hasattr(target, 'easily_influenced_by'):
        if attacker_personality in target.easily_influenced_by:
            return 1.4
    
    # Check if target easily dismisses attacker's personality
    if hasattr(target, 'easily_dismisses'):
        if attacker_personality in target.easily_dismisses:
            return 0.6
    
    return 1.0
