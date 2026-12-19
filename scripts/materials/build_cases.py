"""Build seeded, named cases with a hidden key or a blind rubric. Copied graders need no builder."""
import argparse, hashlib, json, shlex, shutil, sys
from pathlib import Path

def options(kinds, *, required=False, repeat=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["make"])
    parser.add_argument("--seed",type=int,required=True)
    for name in kinds:
        parser.add_argument("--"+name,type=int,required=required,default=0,choices=(1,) if required else None if repeat else (0,1))
    for name in ("out","keys"):
        parser.add_argument("--"+name,type=Path,required=True)
    return parser.parse_args()

def arguments(kinds, *, single=False):
    args = options(kinds,repeat=not single)
    return args.seed,*(getattr(args,k) for k in kinds),args.out,args.keys

def build(bank, source, family, seed, out, keys, counts, generate, validate, title):
    out,keys,script,digest = bank["prepare"](source,out,keys,*counts.values())
    shutil.copyfile(__file__,keys/Path(__file__).name)
    listed = []
    for kind,count in counts.items():
        for index in range(count):
            name = "t"+hashlib.sha256(f"{family}:{seed}:{kind}:{index}".encode()).hexdigest()[:12]
            files,answer,metadata = generate(kind,seed,index)
            repo,key = out/name,keys/name/("key.json" if validate else "rubric.json")
            commit = bank["starter"](repo,files,title)
            key.parent.mkdir()
            command = [str(Path(sys._base_executable).resolve()),"-I",str(script),"check"]
            if validate:
                key.write_text(json.dumps(answer))
                validate(key,repo,kind)
                command.extend(["--key",str(key)])
                metadata.update(type="code",evaluation="check")
            else:
                key.write_text(json.dumps(answer,indent=2)+"\n")
                metadata.update(type="research",evaluation="human",rubric=str(key))
            task = dict(format=1,id=name,set=family,stratum=kind,repo=str(repo),commit=commit,facts=[],check=shlex.join(command),
                        generator_sha256=digest,checker_sha256=digest,checker_dependencies_sha256=bank["dependencies"](script),**metadata)
            (key.parent/"task.json").write_text(json.dumps(task,indent=2)+"\n")
            listed.append(f"{name}/task.json")
    (keys/"tasks.txt").write_text("".join(n+"\n" for n in listed))
    return [keys/n for n in listed]
