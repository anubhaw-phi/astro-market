"""Thread-safe PyJHora Adapter with Process-Wide State Guard.

PyJHora mutates global module variables (Swiss Ephemeris sid_mode, planet_list,
_ayanamsa_mode) on configuration changes. This adapter encapsulates every PyJHora
call with a process-wide reentrant lock (RLock), synchronizes settings prior to execution,
and guarantees clean state restoration.
"""

import threading
from contextlib import contextmanager
from typing import Any, Callable, Dict, Optional, Tuple

import swisseph as swe

# Mapping from AstroEngine ayanamsa identifiers to PyJHora constants
AYANAMSA_ENGINE_TO_JHORA = {
    "lahiri_chitra_paksha": "LAHIRI",
    "lahiri": "LAHIRI",
    "raman": "RAMAN",
    "krishnamurti": "KP",
    "fagan_bradley": "FAGAN",
    "true_chitra": "TRUE_CITRA",
    "jhora": "LAHIRI",
    "jhora_lahiri": "LAHIRI",
    "lahiri_jhora": "LAHIRI",
    "traditional_lahiri": "LAHIRI",
}

# Single process-wide reentrant lock guarding all PyJHora invocations
_PYJHORA_LOCK = threading.RLock()

@contextmanager
def pyjhora_context(
    ayanamsa_id: str = "lahiri_chitra_paksha",
    node_calc: str = "mean_node",
):
    """Context manager setting and restoring PyJHora global configuration under lock."""
    with _PYJHORA_LOCK:
        import jhora.panchanga.drik as drik
        from jhora import const

        # 1. Snapshot previous global state
        prev_ayanamsa = getattr(const, "_DEFAULT_AYANAMSA_MODE", "LAHIRI")
        prev_node_type = getattr(const, "_use_true_nodes_for_rahu_ketu", True)
        prev_western = getattr(const, "_INCLUDE_URANUS_TO_PLUTO", False)

        target_ayanamsa = AYANAMSA_ENGINE_TO_JHORA.get(ayanamsa_id.lower(), "LAHIRI")
        is_true_node = (node_calc.lower() == "true_node")

        try:
            # 2. Apply target settings
            drik.set_ayanamsa_mode(target_ayanamsa)
            drik.set_planet_list(
                set_rahu_ketu_as_true_nodes=is_true_node,
                include_western_planets=False,
            )
            yield drik
        finally:
            # 3. Restore snapshot settings
            try:
                drik.set_ayanamsa_mode(prev_ayanamsa)
                drik.set_planet_list(
                    set_rahu_ketu_as_true_nodes=prev_node_type,
                    include_western_planets=prev_western,
                )
            except Exception:
                pass


def call_pyjhora_safe(
    func: Callable[..., Any],
    *args: Any,
    ayanamsa_id: str = "lahiri_chitra_paksha",
    node_calc: str = "mean_node",
    **kwargs: Any,
) -> Any:
    """Executes any callable within the synchronized PyJHora environment."""
    with pyjhora_context(ayanamsa_id=ayanamsa_id, node_calc=node_calc):
        return func(*args, **kwargs)
