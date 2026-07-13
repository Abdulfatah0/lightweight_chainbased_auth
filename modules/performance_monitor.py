try:
    import psutil
except ImportError:
    psutil = None


def get_cpu_usage():
    if not psutil:
        return None
    return psutil.cpu_percent(interval=0.05)


def get_memory_usage():
    if not psutil:
        return None
    return psutil.virtual_memory().percent


def get_disk_usage():
    if not psutil:
        return None
    return psutil.disk_usage('/').percent
