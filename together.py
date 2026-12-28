"""Lets the two dashboards live in one program without a change to either.

Both have a module called desk. `import desk` means sales/desk.py, except in a file under equities/, where it means equities/dashboard/desk.py.

Saving: the sales dashboard's private vault is written for one live server. While the older app is still in use, this copy reads the vault (ratings, call log) and writes nothing to
GitHub. SALES_SAVES = "on" in Secrets switches writing on, once the older app is no longer used."""
import builtins
import importlib.machinery
import importlib.util
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
SALES, EQUITIES = str(HERE / "sales"), str(HERE / "equities")
DESKS = {"desk": HERE / "sales/desk.py", "equities_desk": HERE / "equities/dashboard/desk.py"}
ONLY_READS = "This copy only reads saved work for now. Save in the older app until the switch."


class Desks(importlib.machinery.PathFinder):
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        return importlib.util.spec_from_file_location(name, DESKS[name]) if name in DESKS else None


def _import(name, globals=None, locals=None, fromlist=(), level=0):
    if name == "desk" and not level and str((globals or {}).get("__file__", "")).startswith(EQUITIES):
        name = "equities_desk"
    return builtins._one_import(name, globals, locals, fromlist, level)


def join():
    """Once per server."""
    if hasattr(builtins, "_one_import"):
        return
    builtins._one_import = builtins.__import__
    sys.meta_path.insert(0, Desks)
    sys.path.insert(0, SALES)
    page = types.ModuleType("equities_page")                       # Streamlit asks which module declared the page's component; a page run by st.navigation is in none
    page.__file__ = str(HERE / "equities/streamlit_app.py")
    sys.modules["equities_page"] = page
    builtins.__import__ = _import


def only_read():
    import datastore as DS
    import vault as V
    if hasattr(V, "_writes"):
        return
    V._writes = V._put, V.start, DS.github_config, V.banner

    def put(*a, **k):
        raise V.NotKept(ONLY_READS)

    def start():
        if DS.LIVE and not V._S["restored"]:
            V.why_not()
        V._S["waiting"] = {}                                       # imports the older app has under way are its own to finish

    def banner():                                                  # the app's own one would say that the token is missing
        if DS.LIVE and not V._S["restored"]:
            import streamlit as st
            print("ratings not loaded:", V._S["why"], flush=True)
            st.warning("House ratings could not be loaded. The app tries again every minute.")
    V._put, V.start, DS.github_config, V.banner = put, start, lambda: None, banner


def saves(on):
    import datastore as DS
    import vault as V
    if not on:
        only_read()
    elif hasattr(V, "_writes"):
        V._put, V.start, DS.github_config, V.banner = V._writes
        del V._writes
