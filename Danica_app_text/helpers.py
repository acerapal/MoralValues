import json
import re
import time

# -- Timing helper ------------------------------------------------------------

def stamp(player, label: str):
    """Append {'label': <string>, 'ts': <float>} to player's JSON log."""
    try:
        arr = json.loads(player.page_timings_json or '[]')
        if not isinstance(arr, list):
            arr = []
    except Exception:
        arr = []
    arr.append({'label': str(label), 'ts': time.time()})
    player.page_timings_json = json.dumps(arr)


