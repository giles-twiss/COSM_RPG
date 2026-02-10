"""
COSMExecutionEngine: Manages synchronous and asynchronous processing.

The execution engine manages both synchronous and asynchronous processing
of agent interactions while maintaining perfect causality tracking.
"""

import asyncio
from typing import List, Dict
from queue import Queue

from cosm.core.agent import Agent
from cosm.core.environment import Environment
from cosm.core.network import AgentNetwork
from cosm.core.agent_action import AgentAction
from cosm.execution.timestep import TimeStepResult


class StateLogger:
    """Simple state logger for execution tracking."""
    
    def __init__(self):
        self.log = []
    
    def log_state(self, timestep: int, state: Dict):
        """Log state at timestep."""
        self.log.append({'timestep': timestep, 'state': state})


class COSMExecutionEngine:
    """
    Manages synchronous and asynchronous processing of agent interactions.
    
    Supports both execution modes:
    - Synchronous: All agent actions collected before processing
    - Asynchronous: Actions processed as they arrive
    """
    
    def __init__(self, execution_mode: str = "synchronous"):
        """
        Initialize execution engine.
        
        Args:
            execution_mode: "synchronous" or "asynchronous"
        """
        self.execution_mode = execution_mode
        self.action_queue = Queue()
        self.message_queue = Queue()
        self.state_log = StateLogger()
        self.current_timestep = 0
    
    async def process_timestep(
        self,
        environment: Environment,
        agents: List[Agent],
        network: AgentNetwork
    ) -> TimeStepResult:
        """
        Process one complete timestep of simulation.
        
        Args:
            environment: Environment instance
            agents: List of agents
            network: Network topology
            
        Returns:
            TimeStepResult with all timestep data
        """
        if self.execution_mode == "synchronous":
            return await self._process_synchronous(environment, agents, network)
        else:
            return await self._process_asynchronous(environment, agents, network)
    
    async def _process_synchronous(
        self,
        environment: Environment,
        agents: List[Agent],
        network: AgentNetwork
    ) -> TimeStepResult:
        """
        Collect all agent decisions before processing.
        
        Flow:
        1. Generate stimuli for all agents
        2. Collect all agent decisions
        3. Process through environment
        4. Route messages through network
        5. Update agent conditions
        6. Deliver messages to agents
        """
        # 1. Generate stimuli for all agents
        stimuli = environment.generate_stimuli(agents)
        
        # 2. Collect all agent decisions
        # Agents receive stimulus and decide actions
        agent_actions = await asyncio.gather(*[
            self._agent_decide_actions(agent, stimuli.get(agent.agent_id))
            for agent in agents
            if agent.is_alive()
        ])
        
        # Flatten list (agents may return multiple actions)
        all_actions = []
        for actions in agent_actions:
            if isinstance(actions, list):
                all_actions.extend(actions)
            elif actions:
                all_actions.append(actions)
        
        # 3. Process through environment (reality function)
        new_stimuli = environment.process_interactions(all_actions)
        
        # 4. Route messages through network
        all_messages = []
        for action in all_actions:
            all_messages.extend(action.messages)
        
        routed_messages = network.route_messages(all_messages)
        
        # 5. Update agent conditions from environment results
        agent_conditions = {}
        for action in all_actions:
            action_results = environment.get_action_results(action)
            agent = next((a for a in agents if a.agent_id == action.agent_id), None)
            if agent:
                agent.conditions.update(
                    action_results=action_results,
                    resource_transfers=action.resource_transfers
                )
                agent_conditions[action.agent_id] = agent.conditions
        
        # 6. Deliver messages to agents and update stimuli
        for agent_id, messages in routed_messages.items():
            agent = next((a for a in agents if a.agent_id == agent_id), None)
            if agent:
                agent.receive_messages(messages)
                # Add messages to stimulus
                if agent_id in new_stimuli:
                    new_stimuli[agent_id].messages.extend(messages)
        
        # Update timestep
        self.current_timestep += 1
        
        # Log state
        self.state_log.log_state(
            self.current_timestep,
            environment.get_state()
        )
        
        return TimeStepResult(
            timestep=self.current_timestep,
            environment_state=environment.get_state(),
            agent_stimuli=new_stimuli,
            routed_messages=routed_messages,
            agent_conditions=agent_conditions
        )
    
    async def _process_asynchronous(
        self,
        environment: Environment,
        agents: List[Agent],
        network: AgentNetwork
    ) -> TimeStepResult:
        """
        Process agent actions as they arrive.
        
        TODO: Implement asynchronous processing
        For now, falls back to synchronous
        """
        # For now, use synchronous processing
        return await self._process_synchronous(environment, agents, network)
    
    async def _agent_decide_actions(
        self,
        agent: Agent,
        stimulus
    ) -> List[AgentAction]:
        """
        Helper to get agent actions with stimulus.
        
        Args:
            agent: Agent instance
            stimulus: AgentStimulus or None
            
        Returns:
            List of actions
        """
        if stimulus:
            agent.receive_stimulus(stimulus)
        
        # Get agent decisions (decide_actions is async)
        actions = await agent.decide_actions()
        
        # Ensure we return a list
        if not isinstance(actions, list):
            actions = [actions] if actions else []
        
        return actions

