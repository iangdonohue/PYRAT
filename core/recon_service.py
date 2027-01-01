from pyrat.core.config import get_env_load_status
from pyrat.core.recon_orchestrator import orchestrate_recon


def run_recon(case_manager, query: str, debug: bool = False) -> dict:
    if debug:
        env_status = get_env_load_status()
        if env_status.get("loaded"):
            status = "loaded .env"
        else:
            reason = str(env_status.get("reason", "not_loaded"))
            status = ".env " + reason
        print(f"[config] {status}")
    return orchestrate_recon(case_manager, query, debug=debug)
