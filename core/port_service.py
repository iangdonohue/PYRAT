from pyrat.core.config import get_env_load_status
from pyrat.core.port_orchestrator import orchestrate_port_lookup, orchestrate_port_recon
from pyrat.core.anomaly_orchestrator import orchestrate_port_anomaly


def _debug_env_status() -> None:
    env_status = get_env_load_status()
    if env_status.get("loaded"):
        print("[config] loaded .env")
    else:
        print(f"[config] .env {env_status.get('reason', 'not_loaded')}")


def run_port_lookup(case_manager, port_name: str, debug: bool = False) -> dict:
    if debug:
        _debug_env_status()
    return orchestrate_port_lookup(case_manager, port_name, debug=debug)


def run_port_recon(case_manager, port_name: str, debug: bool = False) -> dict:
    if debug:
        _debug_env_status()
    return orchestrate_port_recon(case_manager, port_name, debug=debug)


def run_port_anomaly(case_manager, target: str, debug: bool = False) -> dict:
    if debug:
        _debug_env_status()
    return orchestrate_port_anomaly(case_manager, target, debug=debug)
