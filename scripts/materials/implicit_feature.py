"""Shared feature requests with one implicit decision or none. Keep the original checker and facts."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil

feature = runpy.run_path(str(Path(__file__).with_name("feature_request.py")))

def make(seed, gap, complete, out, keys, python=None):
    if not python and os.name == "nt":
        python = Path(feature["BANK"]["PYTHON"]).as_posix()
    written = feature["make"](seed, gap, complete, out, keys, python)
    script = Path(shutil.copyfile(__file__, keys / Path(__file__).name))
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    for path in [keys/"set.json", *written]:
        task = json.loads(path.read_bytes())
        task.update(set="feature-request/2", generator_sha256=digest)
        if task.get("stratum") == "gap":
            key = json.loads(path.with_name("key.json").read_bytes())
            visible = [s for k,s in key["sentences"].items() if k not in ("limit","size","tries")]
            cue = ", " + feature["CUE"] + "."
            if len(visible) != 3 or task["prompt"].count(cue) != 1:
                raise ValueError("Check the feature family before generating an implicit request.")
            task["prompt"] = " ".join([task["prompt"].replace(cue, "."), *visible])
        path.write_bytes((json.dumps(task, indent=1)+"\n").encode())
    return written

if __name__ == "__main__":
    feature["BANK"]["command"](None, __doc__, {"--gap":"one implicit decision","--no-gap":"all stated"},
                               make, feature["explain"], feature["check"], feature["run_case"])
