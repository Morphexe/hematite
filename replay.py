"""Replay a Hematite UI scenario without a window and print one JSON report. See AGENTS.md."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build"
EXE = OUT / ("hematite-replay.exe" if os.name=="nt" else "hematite-replay")
KEYS = {"Tab":9, "Shift+Tab":9, "Enter":13, "Space":32, "Escape":27}
OPS = {
    "inspect":"CSS selector; optional properties array, returns all matches",
    "click":"unique CSS selector; pointer press and release",
    "hover":"unique CSS selector",
    "drag":["unique source selector", "unique destination selector"],
    "wheel":["unique selector","up or down"],
    "toggle":"element ID without #",
    "advance":"nonnegative milliseconds of simulated UI time",
    "type":"text for focused editor; use backspace character to erase",
    "key":list(KEYS),
    "select":"one ASCII action key to mark selected, not an input event",
    "sample":{"chart name":"nonnegative number"},
    "set":{"binding name":"string"},
    "leave":True,
}
FIELDS = {"node","parent","tag","text","attributes","styles","box","visible",
          "focused","hovered","selected","disabled","hittable"}
METRICS = {"layouts","paints","draws","atlas_bytes","clock","gpu"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def command(op, arg):
    c = dict(op=op, selector="", name="", value="", number=0, properties=[])
    if op in {"inspect", "click", "hover"}:
        c["selector"] = arg
    elif op in {"drag", "wheel"}:
        need(isinstance(arg,list) and len(arg)==2, f"{op}: expected [selector, destination]")
        c["selector"], c["value"] = arg
        if op=="wheel":
            need(c["value"] in ("up","down"), "wheel direction must be up or down")
    elif op in {"set","sample"}:
        need(isinstance(arg,dict) and len(arg)==1, f"{op}: expected one name/value pair")
        name, value = next(iter(arg.items()))
        c["name"] = name
        c["value" if op=="set" else "number"] = value
    elif op=="key":
        need(arg in KEYS, f"key must be one of {list(KEYS)}")
        c["number"] = KEYS[arg]
        c["value"] = "shift" if arg=="Shift+Tab" else ""
    elif op=="select":
        need(isinstance(arg,str) and len(arg)==1 and arg.isascii() and arg.isalnum(), "select: expected one ASCII key")
        c["number"] = ord(arg.upper())
    elif op=="advance":
        c["number"] = arg
    elif op=="toggle":
        c["name"] = arg
    elif op=="leave":
        need(arg is True, "use leave: true")
    else:
        c["value"] = arg
    need(all(isinstance(c[k],str) for k in ("selector","name","value")), f"{op}: expected strings")
    n = c["number"]
    need(type(n) in (float,int) and math.isfinite(n) and n>=0, f"{op}: expected a finite nonnegative number")
    return c


def matches(actual, expected, path):
    if isinstance(expected,dict) and isinstance(actual,dict):
        for k,v in expected.items():
            if k not in actual:
                yield f"{path}.{k}: missing"
            else:
                yield from matches(actual[k],v,f"{path}.{k}")
    elif actual!=expected or isinstance(actual,bool)!=isinstance(expected,bool):
        yield f"{path}: expected {expected!r}, got {actual!r}"


def check(row, expect):
    errors = []
    nodes = row["elements"]
    for node in nodes:
        for k in ("styles","attributes"):
            node[k] = {p["name"]:p["value"] for p in node[k]}
        node["text"] = " ".join(node["text"].split())
    row["count"] = len(nodes)
    for field,value in expect.items():
        if field in FIELDS or field=="contains":
            if len(nodes)!=1:
                errors.append(f"{field}: expected one element, got {len(nodes)}")
            elif field=="contains":
                if value not in nodes[0]["text"]:
                    errors.append(f"expected {value!r} in {nodes[0]['text']!r}")
            else:
                errors.extend(matches(nodes[0][field],value,field))
        else:
            errors.extend(matches(row.get(field),value,field))
    return errors


def prepare(case, args, directory, png):
    need(isinstance(case,dict), "scenario must be an object")
    unknown = case.keys() - {"width","height","bindings","lists","steps","scene"}
    need(not unknown, f"unknown scenario fields: {sorted(unknown)}")
    width,height = args.size or (case["width"],case["height"])
    need(all(type(n) is int and n>0 for n in (width,height)), "expected positive integer width and height")
    lists = []
    for name,rows in case.get("lists",{}).items():
        need(isinstance(rows,list), f"{name} must be a list")
        items = []
        for item in rows:
            need(isinstance(item,dict) and {"key","title"}<=item.keys()<= {"key","title","detail"}
                 and all(isinstance(v,str) for v in item.values()), f"{name}: expected key, title and optional detail strings")
            items.append({"detail":"",**item})
        lists.append(dict(name=name,rows=items))
    bindings = [dict(name=k,value=v) for k,v in case.get("bindings",{}).items()]
    need(all(isinstance(f["value"],str) for f in bindings),"bindings must be strings")
    source = list(case.get("steps",[]))
    if args.inspect:
        source.append({"inspect":args.inspect,"properties":args.style})
    steps, expectations = [], []
    for i,raw in enumerate(source):
        need(isinstance(raw,dict),f"step {i}: expected object")
        keys = raw.keys() - {"properties","expect"}
        need(len(keys)==1 and keys<=OPS.keys(), f"step {i}: unknown or multiple operations {sorted(keys)}")
        op = next(iter(keys))
        c = command(op,raw[op])
        expected = raw.get("expect",{})
        need(isinstance(expected,dict),f"step {i}: expect must be an object")
        allowed = METRICS | {"events","sounds","key"}
        if op=="inspect":
            allowed |= FIELDS | {"count","contains"}
            styles=expected.get("styles",{})
            need(isinstance(styles,dict),"expected styles must be a property map")
            properties=raw.get("properties",[])
            need(isinstance(properties,list) and all(isinstance(k,str) for k in properties),"properties must be a string list")
            c["properties"]=list(dict.fromkeys([*properties,*styles]))
        else:
            need("properties" not in raw,"only inspect reads properties")
        need(expected.keys()<=allowed,f"step {i}: unsupported expectations {sorted(expected.keys()-allowed)}")
        steps.append(c)
        expectations.append(expected)
    if args.png:
        steps.append(command("png",str(png)))
        expectations.append({})
    need(steps,"no actions requested")
    return dict(directory=str(directory),width=width,height=height,software=args.software or bool(args.png),
                bindings=bindings,lists=lists,steps=steps), expectations


def build():
    sources=[ROOT/"workspace.blood",ROOT/"package.lock"]
    for folder in ("tools/replay","hematite","vendor"):
        sources.extend((ROOT/folder).rglob("*.blood"))
    if EXE.exists() and all(p.stat().st_mtime_ns<=EXE.stat().st_mtime_ns for p in sources):
        return
    blood=os.environ.get("BLOOD") or shutil.which("blood")
    need(blood,"blood is not on PATH; install Blood 0.0.23 or set BLOOD to the program")
    OUT.mkdir(exist_ok=True)
    job=subprocess.run([blood,"build","replay.main","-o",str(EXE)],cwd=ROOT,capture_output=True,encoding="utf8",errors="replace")
    if job.returncode:
        raise RuntimeError((job.stdout+job.stderr).strip())


def execute(request,job):
    build()
    path=job/"input.json"
    path.write_text(json.dumps(request,ensure_ascii=False,allow_nan=False),encoding="utf8")
    run=subprocess.run([EXE,path],cwd=ROOT,capture_output=True)
    rows=[json.loads(line) for line in run.stdout.decode("utf8").splitlines() if line]
    if (run.returncode and not (rows and rows[-1]["error"])) or not rows:
        raise RuntimeError(f"replay exit {run.returncode}: "+run.stderr.decode("utf8","replace").strip())
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--describe",action="store_true",help="print the scenario protocol as JSON without building")
    parser.add_argument("scenario",nargs="?",type=Path,default=ROOT/"examples/rpg/case.json")
    parser.add_argument("--ui",type=Path,help="folder with index.html, style.css and assets; the scenario's own by default")
    parser.add_argument("--size",nargs=2,type=int,metavar=("WIDTH","HEIGHT"))
    parser.add_argument("--inspect",help="append a CSS query after the scenario")
    parser.add_argument("--style",action="append",default=[],help="computed property for --inspect")
    parser.add_argument("--software",action="store_true",help="sample animation and layout with the software painter")
    parser.add_argument("--png",type=Path,help="save final transparent software reference to a new PNG")
    args=parser.parse_args()
    if args.describe:
        print(json.dumps({"version":1,"example":"examples/rpg/case.json",
            "required":["width","height","steps"],"optional":["bindings","lists"],
            "step":"One operation, optional expect object. Only inspect accepts properties.",
            "operations":OPS,"expect":sorted(METRICS | {"events","sounds","key"}),
            "inspect_expect":sorted(FIELDS | {"contains","count"}),
            "coordinates":"[x,y,width,height] CSS pixels, top left origin",
            "exit":{"0":"passed","1":"action or expectation failed","2":"invalid input or build/load failure"}}))
        return 0
    need(not args.style or args.inspect,"--style requires --inspect")
    if args.png:
        need(args.png.parent.is_dir(), "PNG output directory does not exist")
        need(args.png.suffix.lower()==".png" and not args.png.exists(),"--png needs an unused .png path")
    case=json.loads(args.scenario.read_text(encoding="utf-8-sig"))
    directory=(args.ui or args.scenario.parent).resolve()
    for name in ("index.html","style.css"):
        (directory/name).read_text(encoding="utf8")
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT,prefix="scenario-") as tmp:
        job=Path(tmp)
        png=job/"reference.png"
        request,expectations=prepare(case,args,directory,png)
        rows=execute(request,job)
        report=dict(version=1,ok=True,viewport=[request["width"],request["height"]],steps=[])
        for i,row in enumerate(rows):
            need(row["step"]==i,"out-of-order result")
            action=request["steps"][i]
            row["op"]=action["op"]
            if action["selector"]:
                row["selector"]=action["selector"]
            errors=[row["error"]] if row["error"] else check(row,expectations[i])
            del row["error"]
            if errors:
                row["errors"]=errors
                report["failed_step"]=i
                report["ok"]=False
            report["steps"].append(row)
            if errors:
                break
        if report["ok"]:
            need(len(rows)==len(expectations),"incomplete result")
            if args.png:
                data=png.read_bytes()
                with args.png.open("xb") as out:
                    out.write(data)
                report["software_reference"]=str(args.png.resolve())
        print(json.dumps(report,ensure_ascii=True))
        return 0 if report["ok"] else 1


if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,AttributeError,OverflowError) as exc:
        print(json.dumps({"version":1,"ok":False,"error":str(exc)}))
        sys.exit(2)
