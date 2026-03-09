"""KiCad 9 IPC plugin entrypoint — launched by KiCad as a subprocess."""
import sys
import os

# Ensure the plugin directory is on sys.path so kipilot package is importable
plugin_dir = os.path.dirname(os.path.abspath(__file__))
if plugin_dir not in sys.path:
    sys.path.insert(0, plugin_dir)

from kipilot.ipc_runner import run

run()
