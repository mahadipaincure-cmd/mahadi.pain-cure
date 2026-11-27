import sys; sys.path.insert(0, __import__("os").path.dirname(__file__) + "/..")
from studio import chunks, parse_script
c = chunks("এক। দুই দুই! three.", 10.0)
assert [x[2] for x in c] == ["এক।", "দুই দুই!", "three."] and abs(c[-1][1] - 10.0) < 1e-9 and c[0][0] == 0
s = parse_script("# note\n[img: a.jpg] হ্যালো\n\nদ্বিতীয়\n")
assert s == [("a.jpg", "হ্যালো"), (None, "দ্বিতীয়")], s
print("ok")
import json, tempfile, pathlib, studio_mcp
cfg = pathlib.Path(tempfile.mkdtemp()) / "c.json"
cfg.write_text('{"mcpServers": {"other": {"command": "x"}}}')
d = json.loads(studio_mcp.install(cfg).read_text())
assert set(d["mcpServers"]) == {"other", "paincure-studio"}, d
print("install ok")
