import pandas as pd


def safe_read_csv(path, **kwargs):
    """Read a CSV file with fallback encodings for files that are not UTF-8."""
    try:
        return pd.read_csv(path, encoding='utf-8', **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding='latin-1', **kwargs)
