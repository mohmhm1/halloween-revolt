"""Talk to the open Unreal editor.  mcp.py list | mcp.py describe TOOLSET | mcp.py py FILE | mcp.py shot X Y Z PITCH YAW OUT.png | mcp.py call TOOLSET TOOL ['{json args}']"""
import base64, json, os, sys, tempfile, urllib.error, urllib.request
URL = os.environ.get("UNREAL_MCP", "http://127.0.0.1:8011/mcp")

def post(body, session=None):
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        head["Mcp-Session-Id"] = session
        head["MCP-Protocol-Version"] = VERSION
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), head), timeout=110) as r:
            text, session = r.read().decode(), r.headers.get("Mcp-Session-Id")
    except urllib.error.HTTPError as e:
        sys.exit("editor refused: %s %s" % (e.code, e.read().decode()[:500]))
    except (urllib.error.URLError, OSError) as e:
        sys.exit("editor not reachable at %s: %s" % (URL, e))
    if text.lstrip().startswith(("event:", "data:", "id:")):
        text = [l[5:] for l in text.splitlines() if l.startswith("data:")][-1]
    return (json.loads(text) if text.strip() else {}), session

VERSION = "2025-06-18"
first, sid = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": VERSION, "capabilities": {}, "clientInfo": {"name": "tools", "version": "1"}}})
VERSION = first.get("result", {}).get("protocolVersion", VERSION)
post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
verb, rest = sys.argv[1], sys.argv[2:]
if verb == "list":
    name, args = "list_toolsets", {}
elif verb == "describe":
    name, args = "describe_toolsets", {"toolset_names": [rest[0]], "include_schemas": len(rest) > 1}
elif verb == "py":
    name, args = "call_tool", {"toolset_name": "editor_toolset.toolsets.python_scripting.PythonScriptingTools", "tool_name": "execute_python",
                               "arguments": {"script": {"content": open(rest[0]).read(), "language": "Python"}}}
elif verb == "shot":
    x, y, z, pitch, yaw = map(float, rest[:5])
    name, args = "call_tool", {"toolset_name": "SceneCaptureToolset.SceneCaptureToolset", "tool_name": "CaptureEditorViewport",
                               "arguments": {"captureTransform": {"translation": {"x": x, "y": y, "z": z}, "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
                                                                  "scale3D": {"x": 1, "y": 1, "z": 1}}}}
else:
    name, args = "call_tool", {"toolset_name": rest[0], "tool_name": rest[1], "arguments": json.loads(rest[2]) if len(rest) > 2 else {}}
reply, _ = post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": args}}, sid)
for part in reply.get("result", {}).get("content", []) or [{"text": json.dumps(reply)}]:
    if part.get("type") == "image":
        path = rest[5] if verb == "shot" and len(rest) > 5 else os.path.join(tempfile.gettempdir(), "unreal_shot.png")
        open(path, "wb").write(base64.b64decode(part["data"]))
        print("image:", path)
    else:
        print(part.get("text", part))
