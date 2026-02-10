"""
Legacy Agent adapter(s).

Deep-cleanup: keep legacy-compatibility code out of `cosm.core.agent.Agent`.
This module provides a minimal wrapper so COSM agents can be used with the
pre-migration legacy `agents.*` stack (choose_action, memory expectations, etc).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


def create_legacy_agent_adapter(cosm_agent: Any) -> Any:
    """
    Create an object that looks like the legacy `agents.base.Agent` enough for:
    - `choose_action(...)`
    - UnifiedReasoningEngine prompt helpers
    - memory logging hooks
    """

    class LegacyAgentAdapter:
        def __init__(self, agent_ref: Any):
            self._cosm_agent = agent_ref
            self.name = agent_ref.name
            self.agent_id = agent_ref.agent_id
            self.personality = agent_ref.personality

            # Combat stats adapter (legacy expects combat_stats.hp/ep/etc.)
            self.combat_stats = self._create_combat_stats_adapter()

            # Memory adapter (legacy expects AgentMemory-ish interface)
            self.memory = self._create_memory_adapter()
            if hasattr(agent_ref, "memory_semantic"):
                self.memory_semantic = agent_ref.memory_semantic

            # Reasoning engine (may be None)
            self.reasoning_engine = getattr(agent_ref, "reasoning_engine", None)

            # Convictions + personality position
            self.conviction_spectrums = getattr(agent_ref, "conviction_spectrums", {})
            self.personality_position = getattr(agent_ref, "personality_position", {})
            self.current_position = getattr(agent_ref, "current_position", {})

            if isinstance(agent_ref.personality, dict):
                self.strong_convictions = agent_ref.personality.get("strong_convictions", [])
                self.weak_convictions = agent_ref.personality.get("weak_convictions", [])
                self.easily_influenced_by = agent_ref.personality.get("easily_influenced_by", set())
                self.easily_dismisses = agent_ref.personality.get("easily_dismisses", set())
            else:
                self.strong_convictions = []
                self.weak_convictions = []
                self.easily_influenced_by = set()
                self.easily_dismisses = set()

            # Tree-of-Thought hook (some legacy code calls this)
            import types

            async def explore_action_paths(
                self_adapter,
                problem,
                agents,
                objective_progress,
                iteration,
                num_paths=3,
                pruning_threshold=0.6,
            ):
                return {"best_path": None, "paths": [], "error": None}

            self.explore_action_paths = types.MethodType(explore_action_paths, self)

            def get_system_prompt(self_adapter):
                p = self_adapter.personality
                p_type = p.get("type", "Unknown") if isinstance(p, dict) else str(p)
                return f"You are {self_adapter.name} ({p_type})."

            def _format_action_success_rates(self_adapter):
                if not getattr(self_adapter.memory, "action_success_rates", None):
                    return "No action history yet."
                formatted = []
                for action_type, rates in self_adapter.memory.action_success_rates.items():
                    total = rates.get("total", 0)
                    success = rates.get("success", 0)
                    if total > 0:
                        formatted.append(f"{action_type}: {success/total:.1%} ({success}/{total})")
                return "\n".join(formatted) if formatted else "No action history yet."

            self.get_system_prompt = types.MethodType(get_system_prompt, self)
            self._format_action_success_rates = types.MethodType(_format_action_success_rates, self)

        def _create_combat_stats_adapter(self):
            agent_ref = self._cosm_agent
            conditions = agent_ref.conditions

            class CombatStatsAdapter:
                def __init__(self, cond):
                    self._conditions = cond
                    gp = cond.game_properties
                    # Common legacy fields
                    self.hp = gp.get("hp", 100.0)
                    self.max_hp = gp.get("max_hp", 100.0)
                    self.ep = gp.get("ep", 3.0)
                    self.max_ep = gp.get("max_ep", 3.0)
                    self.influence = gp.get("influence", 0.0)
                    self.silenced = gp.get("silenced", False)
                    self._game_props = gp
                    self.initiative = gp.get("initiative", 0.0)

                def calculate_derived_stats(self):
                    if "initiative" not in self._game_props:
                        self._game_props["initiative"] = 0.0
                    self.initiative = self._game_props.get("initiative", 0.0)

                def regen_ep(self):
                    return None

                def tick_status_effects(self):
                    return None

                @property
                def status_effects(self):
                    # Legacy expects list of objects with `.name`
                    status_list = self._game_props.get("status_effects", [])

                    @dataclass
                    class StatusEffect:
                        name: str

                    result = []
                    for status in status_list:
                        if isinstance(status, dict):
                            result.append(StatusEffect(status.get("name", "unknown")))
                        elif isinstance(status, str):
                            result.append(StatusEffect(status))
                        else:
                            result.append(status)
                    return result

            return CombatStatsAdapter(conditions)

        def _create_memory_adapter(self):
            from datetime import datetime

            class MemoryAdapter:
                def __init__(self, agent_ref: Any):
                    self._cosm_agent = agent_ref

                    # Common legacy AgentMemory attributes
                    self.round_logs = []
                    self.conviction_changes = []
                    self.action_history = []
                    self.influence_received = []
                    self.solutions_proposed = []
                    self.personality_vector_history = []
                    self.successful_strategies = []
                    self.problem_type_expertise = {}
                    self.action_success_rates = {}
                    self.stat_growth_history = []
                    self.xp_history = []
                    self.collaboration_history = []
                    self.deep_debate_history = []
                    self.probed_opponents = {}
                    self.meta_learning_params = {}
                    self.intelligence_test_history = []
                    self.reasoning_chains = []

                def log_round(self, round_num, thoughts, action_choice, result):
                    self.round_logs.append(
                        {"round": round_num, "thoughts": thoughts, "action_choice": action_choice, "result": result}
                    )

                def log_solution(self, round_num, solution, reasoning, problem=None, problem_type=None, agent=None):
                    self.solutions_proposed.append(
                        {
                            "round": round_num,
                            "solution": solution,
                            "reasoning": reasoning,
                            "problem": problem,
                            "problem_type": problem_type,
                        }
                    )

                def update_action_success(self, action_type, success):
                    if action_type not in self.action_success_rates:
                        self.action_success_rates[action_type] = {"success": 0, "total": 0}
                    self.action_success_rates[action_type]["total"] += 1
                    if success:
                        self.action_success_rates[action_type]["success"] += 1

                def log_problem_analysis(self, problem, components, key_issues, analysis, problem_type):
                    if problem_type not in self.problem_type_expertise:
                        self.problem_type_expertise[problem_type] = 0.0
                    self.problem_type_expertise[problem_type] += 0.1

                def retrieve_memories_for_decision(self, context):
                    retriever = getattr(self._cosm_agent, "memory_retriever", None)
                    if retriever:
                        try:
                            return retriever.retrieve_for_decision(context)
                        except Exception:
                            pass
                    return {"episodes": [], "knowledge": [], "retrieved_count": 0}

                def log_reasoning_chain(
                    self,
                    round_num: int,
                    problem: str,
                    reasoning_steps: List[str],
                    timestamp: Optional[str] = None,
                    context: Optional[Dict] = None,
                    **_ignored: Any,
                ):
                    entry = {
                        "round_num": round_num,
                        "timestamp": timestamp if timestamp else datetime.now().isoformat(),
                        "problem": problem,
                        "reasoning_steps": reasoning_steps,
                        "context": context or {},
                    }
                    self.reasoning_chains.append(entry)
                    if len(self.reasoning_chains) > 50:
                        self.reasoning_chains = self.reasoning_chains[-50:]

                def log_pre_action_reasoning(
                    self,
                    round_num: int,
                    problem: str,
                    think_phase: str,
                    plan_phase: str,
                    expected_outcome: str,
                    chosen_action: str,
                    chosen_target: str,
                    context: Optional[Dict] = None,
                ):
                    if not hasattr(self, "_pre_action_reasoning"):
                        self._pre_action_reasoning = []
                    self._pre_action_reasoning.append(
                        {
                            "round_num": round_num,
                            "timestamp": datetime.now().isoformat(),
                            "problem": problem,
                            "think_phase": think_phase,
                            "plan_phase": plan_phase,
                            "expected_outcome": expected_outcome,
                            "chosen_action": chosen_action,
                            "chosen_target": chosen_target,
                            "context": context or {},
                        }
                    )
                    if len(self._pre_action_reasoning) > 50:
                        self._pre_action_reasoning = self._pre_action_reasoning[-50:]

                @property
                def pre_action_reasoning(self):
                    if not hasattr(self, "_pre_action_reasoning"):
                        self._pre_action_reasoning = []
                    return self._pre_action_reasoning

            return MemoryAdapter(self._cosm_agent)

    return LegacyAgentAdapter(cosm_agent)


