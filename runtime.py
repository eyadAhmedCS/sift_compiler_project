# ---------------------------------------------------------------
# Phase 3 - helpers that the generated Python code calls: pd.read_csv, show, plot
# They only collect the results in a list, so the window decides how to draw them.
# ---------------------------------------------------------------
import io
import os

import pandas as pd
from matplotlib.figure import Figure


class SiftError(Exception):
    pass


class SiftPandas:
    """The only part of pandas that Sift programs need: read_csv, reading the uploaded files."""

    def __init__(self, files):
        self.files = {name.lower(): data for name, data in files.items()}

    def read_csv(self, name, usecols):
        data = self.files.get(name.lower())
        if data is None and os.path.exists(name):          # running locally: also look in the folder
            with open(name, "rb") as f:
                data = f.read()
        if data is None:
            raise SiftError(f"{name} was not uploaded. Upload it with the file uploader.")
        try:
            header = pd.read_csv(io.BytesIO(data), nrows=0).columns
        except Exception:
            raise SiftError(f"{name} could not be read as a CSV file.")
        actual = {c.strip().lower(): c for c in header}      # Sift names are lowercase
        for col in usecols:
            if col not in actual:
                raise SiftError(f"{name} has no column called {col}.")
        df = pd.read_csv(io.BytesIO(data), usecols=[actual[c] for c in usecols])
        df.columns = [c.strip().lower() for c in df.columns]
        return df[usecols]                                    # same order as in with (...)


def make_runtime(files):
    out = []                                                  # ("text", str) / ("table", df) / ("plot", fig)

    def show(value):
        if isinstance(value, pd.DataFrame):
            out.append(("table", value.head(10)))             # first 10 rows of a table
        else:
            out.append(("text", str(value)))

    def plot(kind, df, y, x):
        fig = Figure(figsize=(7, 4))
        ax = fig.subplots()
        labels = df[x].astype(str)
        if kind == "bar":
            ax.bar(labels, df[y])
        else:
            ax.plot(labels, df[y], marker="o")
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_title(f"{y} by {x}")
        fig.autofmt_xdate()
        fig.tight_layout()
        out.append(("plot", fig))

    return {"pd": SiftPandas(files), "show": show, "plot": plot}, out


def run_python(code, files):
    """Runs the generated code. Returns (results, error message or None)."""
    namespace, out = make_runtime(files)
    try:
        exec(code, namespace)
    except SiftError as e:
        return out, str(e)
    except Exception as e:
        return out, f"The program stopped while running: {e}"
    return out, None
