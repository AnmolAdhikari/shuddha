import importlib.util

collect_ignore = [] if importlib.util.find_spec("pandas") else ["src/shuddha/_accessor.py"]
