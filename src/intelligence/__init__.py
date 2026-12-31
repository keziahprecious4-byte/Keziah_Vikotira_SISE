class ModelUnavailable(Exception):
    """Raised when a model cannot give an answer (not trained, not enough data, too slow)."""