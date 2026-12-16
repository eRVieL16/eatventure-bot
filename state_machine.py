import logging
import time
from collections import Counter, defaultdict
from enum import Enum, auto

logger = logging.getLogger(__name__)


class State(Enum):
    FIND_RED_ICONS = auto()
    CLICK_RED_ICON = auto()
    CHECK_UNLOCK = auto()
    SEARCH_UPGRADE_STATION = auto()
    HOLD_UPGRADE_STATION = auto()
    OPEN_BOXES = auto()
    UPGRADE_STATS = auto()
    SCROLL = auto()
    CHECK_NEW_LEVEL = auto()
    TRANSITION_LEVEL = auto()
    WAIT_FOR_UNLOCK = auto()


class StateMachine:
    def __init__(self, initial_state=State.FIND_RED_ICONS):
        self.current_state = initial_state
        self.previous_state = None
        self.state_handlers = {}
        self.time_in_state = defaultdict(float)   # detik di handler per state (untuk metrics)
        self.visits = Counter()
        logger.info(f"State machine initialized in state: {initial_state.name}")
    
    def register_handler(self, state, handler):
        self.state_handlers[state] = handler
        logger.debug(f"Registered handler for state: {state.name}")
    
    def transition(self, new_state):
        if new_state != self.current_state:
            logger.info(f"State transition: {self.current_state.name} -> {new_state.name}")
            self.previous_state = self.current_state
            self.current_state = new_state
    
    def update(self):
        if self.current_state in self.state_handlers:
            handler = self.state_handlers[self.current_state]
            state = self.current_state
            t0 = time.perf_counter()
            try:
                next_state = handler(self.current_state)
            except Exception as e:
                self._account(state, t0)
                logger.error(f"Error in state {self.current_state.name}: {e}", exc_info=True)
                self.transition(State.FIND_RED_ICONS)
                return False
            self._account(state, t0)
            
            if next_state is not None and isinstance(next_state, State):
                self.transition(next_state)
            
            return True
        else:
            logger.warning(f"No handler registered for state: {self.current_state.name}")
            return False
    
    def _account(self, state, t0):
        self.time_in_state[state.name] += time.perf_counter() - t0
        self.visits[state.name] += 1

    def take_stats(self):
        """Ambil lalu kosongkan statistik waktu per state: (time_in_state, visits)."""
        t, v = dict(self.time_in_state), dict(self.visits)
        self.time_in_state.clear()
        self.visits.clear()
        return t, v

    def get_state(self):
        return self.current_state
    
    def get_state_name(self):
        return self.current_state.name
