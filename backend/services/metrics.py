from functools import lru_cache

try:
    import pynvml as nv
except ImportError:
    nv = None


@lru_cache(maxsize=1)
def device():
    nv.nvmlInit()
    return nv.nvmlDeviceGetHandleByIndex(0)


def sample():
    if nv is None:
        return {}
    try:
        d = device()
        m = nv.nvmlDeviceGetMemoryInfo(d)
        return {
            "name": nv.nvmlDeviceGetName(d),
            "gpu": nv.nvmlDeviceGetUtilizationRates(d).gpu,
            "used": round(m.used / 2**30, 2),
            "total": round(m.total / 2**30, 2),
        }
    except nv.NVMLError:
        return {}
