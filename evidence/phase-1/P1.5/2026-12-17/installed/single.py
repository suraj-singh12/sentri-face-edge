"""Diagnostic only. Limit native thread count after the fallback check."""
import qhnswlib

real_index = qhnswlib.Index


def ordered(*args, **kwargs):
    index = real_index(*args, **kwargs)
    index.set_num_threads(1)
    return index


qhnswlib.Index = ordered
