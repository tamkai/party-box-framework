"""
Game phase definitions.
"""

from enum import Enum


class Phase(str, Enum):
    """
    Standard game phases.

    Games can use these directly or define custom phases
    by creating their own Enum that inherits from str.
    """

    LOBBY = "LOBBY"              # Waiting for players
    INSTRUCTION = "INSTRUCTION"  # Showing rules/role info
    ANSWERING = "ANSWERING"      # Players are inputting/acting
    JUDGING = "JUDGING"          # Processing/voting phase
    RESULT = "RESULT"            # Showing results


# Common phase transitions
PHASE_ORDER = [
    Phase.LOBBY,
    Phase.INSTRUCTION,
    Phase.ANSWERING,
    Phase.JUDGING,
    Phase.RESULT,
]


def get_next_phase(current: Phase) -> Phase:
    """
    Get the next phase in the standard flow.

    Args:
        current: Current phase

    Returns:
        Next phase, or RESULT if at the end
    """
    try:
        idx = PHASE_ORDER.index(current)
        if idx < len(PHASE_ORDER) - 1:
            return PHASE_ORDER[idx + 1]
    except ValueError:
        pass
    return Phase.RESULT
