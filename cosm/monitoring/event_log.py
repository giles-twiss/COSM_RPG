"""
Event Log System: Log and analyze significant events in COSM.

Phase 17.4: Implements event logging, pattern recognition, and event querying.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set
from collections import defaultdict, deque

from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.monitoring.event_log")


@dataclass
class Event:
    """A significant event in the COSM system."""
    event_type: str  # e.g., "convergence", "alert", "phase_transition", "emergence"
    timestep: int
    timestamp: datetime
    severity: str  # "info", "warning", "error", "critical"
    data: Dict[str, Any] = field(default_factory=dict)
    agent_id: Optional[str] = None
    description: Optional[str] = None
    tags: Set[str] = field(default_factory=set)


class EventLog:
    """
    Event log system for tracking and analyzing significant events.
    
    Provides event logging, pattern recognition, and querying capabilities.
    """
    
    def __init__(self, max_events: int = 10000):
        """
        Initialize event log.
        
        Args:
            max_events: Maximum number of events to keep in memory
        """
        self.max_events = max_events
        self.events: deque = deque(maxlen=max_events)
        self.event_patterns: Dict[str, List[Event]] = defaultdict(list)
        self._pattern_cache: Dict[str, Any] = {}
    
    def log_event(
        self,
        event_type: str,
        timestep: int,
        severity: str = "info",
        data: Optional[Dict[str, Any]] = None,
        agent_id: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[Set[str]] = None
    ) -> Event:
        """
        Log a significant event.
        
        Args:
            event_type: Type of event
            timestep: Timestep when event occurred
            severity: Severity level
            data: Additional event data
            agent_id: Optional agent ID if event is agent-specific
            description: Human-readable description
            tags: Optional tags for categorization
            
        Returns:
            Created Event object
        """
        event = Event(
            event_type=event_type,
            timestep=timestep,
            timestamp=datetime.now(),
            severity=severity,
            data=data or {},
            agent_id=agent_id,
            description=description,
            tags=tags or set()
        )
        
        self.events.append(event)
        
        # Update pattern tracking
        self._update_patterns(event)
        
        logger.debug(
            "Event logged: type=%s, timestep=%d, severity=%s",
            event_type, timestep, severity
        )
        
        return event
    
    def query_events(
        self,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        agent_id: Optional[str] = None,
        tags: Optional[Set[str]] = None,
        timestep_range: Optional[tuple] = None,
        custom_filter: Optional[Callable[[Event], bool]] = None
    ) -> List[Event]:
        """
        Query events matching criteria.
        
        Args:
            event_type: Filter by event type
            severity: Filter by severity
            agent_id: Filter by agent ID
            tags: Filter by tags (must have all)
            timestep_range: (start, end) timestep range
            custom_filter: Custom filter function
            
        Returns:
            List of matching events
        """
        results = []
        
        for event in self.events:
            # Apply filters
            if event_type and event.event_type != event_type:
                continue
            if severity and event.severity != severity:
                continue
            if agent_id and event.agent_id != agent_id:
                continue
            if tags and not tags.issubset(event.tags):
                continue
            if timestep_range:
                start, end = timestep_range
                if not (start <= event.timestep <= end):
                    continue
            if custom_filter and not custom_filter(event):
                continue
            
            results.append(event)
        
        return results
    
    def get_recent_events(self, count: int = 10) -> List[Event]:
        """Get most recent events."""
        return list(self.events)[-count:]
    
    def get_events_by_type(self, event_type: str) -> List[Event]:
        """Get all events of a specific type."""
        return [e for e in self.events if e.event_type == event_type]
    
    def get_events_by_severity(self, severity: str) -> List[Event]:
        """Get all events of a specific severity."""
        return [e for e in self.events if e.severity == severity]
    
    def detect_patterns(self, pattern_type: str = "sequence") -> List[Dict[str, Any]]:
        """
        Detect patterns in event sequences.
        
        Args:
            pattern_type: Type of pattern to detect ("sequence", "frequency", "correlation")
            
        Returns:
            List of detected patterns
        """
        if pattern_type == "sequence":
            return self._detect_sequences()
        elif pattern_type == "frequency":
            return self._detect_frequency_patterns()
        elif pattern_type == "correlation":
            return self._detect_correlations()
        else:
            return []
    
    def _update_patterns(self, event: Event) -> None:
        """Update pattern tracking for new event."""
        # Track events by type
        self.event_patterns[event.event_type].append(event)
        
        # Keep only recent events for pattern detection
        if len(self.event_patterns[event.event_type]) > 1000:
            self.event_patterns[event.event_type] = self.event_patterns[event.event_type][-1000:]
    
    def _detect_sequences(self) -> List[Dict[str, Any]]:
        """Detect recurring event sequences."""
        patterns = []
        
        # Look for common sequences (e.g., alert -> convergence -> emergence)
        if len(self.events) < 3:
            return patterns
        
        # Simple sequence detection: look for common 3-event sequences
        sequences: Dict[tuple, int] = defaultdict(int)
        
        for i in range(len(self.events) - 2):
            seq = (
                self.events[i].event_type,
                self.events[i + 1].event_type,
                self.events[i + 2].event_type
            )
            sequences[seq] += 1
        
        # Find sequences that occur multiple times
        for seq, count in sequences.items():
            if count >= 2:
                patterns.append({
                    "type": "sequence",
                    "pattern": seq,
                    "frequency": count,
                    "description": f"Sequence {seq} occurs {count} times"
                })
        
        return patterns
    
    def _detect_frequency_patterns(self) -> List[Dict[str, Any]]:
        """Detect frequency-based patterns."""
        patterns = []
        
        # Count events by type
        event_counts: Dict[str, int] = defaultdict(int)
        for event in self.events:
            event_counts[event.event_type] += 1
        
        # Find high-frequency events
        total_events = len(self.events)
        if total_events > 0:
            for event_type, count in event_counts.items():
                frequency = count / total_events
                if frequency > 0.1:  # More than 10% of events
                    patterns.append({
                        "type": "frequency",
                        "event_type": event_type,
                        "count": count,
                        "frequency": frequency,
                        "description": f"{event_type} occurs {count} times ({frequency:.1%})"
                    })
        
        return patterns
    
    def _detect_correlations(self) -> List[Dict[str, Any]]:
        """Detect correlations between event types."""
        patterns = []
        
        # Simple correlation: events that occur close together
        if len(self.events) < 2:
            return patterns
        
        # Group events by timestep
        events_by_timestep: Dict[int, List[str]] = defaultdict(list)
        for event in self.events:
            events_by_timestep[event.timestep].append(event.event_type)
        
        # Find timesteps with multiple event types
        for timestep, event_types in events_by_timestep.items():
            if len(event_types) >= 2:
                unique_types = set(event_types)
                if len(unique_types) >= 2:
                    patterns.append({
                        "type": "correlation",
                        "timestep": timestep,
                        "event_types": list(unique_types),
                        "description": f"Multiple events at timestep {timestep}: {unique_types}"
                    })
        
        return patterns
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get event log statistics."""
        if not self.events:
            return {
                "total_events": 0,
                "events_by_type": {},
                "events_by_severity": {},
                "event_rate": 0.0
            }
        
        events_by_type: Dict[str, int] = defaultdict(int)
        events_by_severity: Dict[str, int] = defaultdict(int)
        
        for event in self.events:
            events_by_type[event.event_type] += 1
            events_by_severity[event.severity] += 1
        
        # Calculate event rate (events per timestep)
        if len(self.events) > 1:
            timestep_span = self.events[-1].timestep - self.events[0].timestep
            event_rate = len(self.events) / max(timestep_span, 1)
        else:
            event_rate = 0.0
        
        return {
            "total_events": len(self.events),
            "events_by_type": dict(events_by_type),
            "events_by_severity": dict(events_by_severity),
            "event_rate": event_rate,
            "oldest_timestep": self.events[0].timestep if self.events else None,
            "newest_timestep": self.events[-1].timestep if self.events else None
        }
    
    def clear(self) -> None:
        """Clear all events."""
        self.events.clear()
        self.event_patterns.clear()
        self._pattern_cache.clear()


__all__ = ['EventLog', 'Event']
