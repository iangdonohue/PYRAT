def __getattr__(name):
    if name == "CaseManager":
        from .case_manager import CaseManager
        return CaseManager
    raise AttributeError(name)
