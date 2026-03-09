"""
KiCad 9 IPC entry point
~~~~~~~~~~~~~~~~~~~~~~~~
KiCad 9 launches IPC plugins as external processes.  The ``plugin.json``
action entrypoint is ``{"type": "python", "module": "kipilot"}``,
which causes Python to run this file via ``python -m kipilot``.
"""

from kipilot.ipc_runner import run

if __name__ == "__main__":
    run()
