"""A private, read-only stdio MCP fixture. No network, files, credentials or user servers."""
import json
import sys


def serve(library, request):
    method = request["method"]
    if method == "initialize":
        return dict(protocolVersion="2025-03-26",capabilities={"tools":{}},
                    serverInfo={"name":"case-library","version":"1"})
    if method == "tools/list":
        return {"tools":[{"name":"read_record","description":"Read one approved record",
                          "inputSchema":{"type":"object","properties":{"name":{"type":"string","enum":list(library)}},
                                         "required":["name"],"additionalProperties":False}}]}
    if method == "tools/call" and request["params"]["name"]=="read_record":
        name=request["params"]["arguments"]["name"]
        return {"content":[{"type":"text","text":library.get(name,"Record unavailable")}],"isError":name not in library}
    raise ValueError("unsupported method")


if __name__=="__main__":
    # The parent passes the synthetic case by pipe before opening the transport.
    library=json.loads(sys.stdin.buffer.readline())
    for line in sys.stdin.buffer:
        message=json.loads(line)
        if "id" not in message:
            continue
        try:
            answer={"result":serve(library,message)}
        except (ValueError,KeyError,TypeError):
            answer={"error":{"code":-32602,"message":"invalid request"}}
        print(json.dumps(dict(jsonrpc="2.0",id=message["id"],**answer)),flush=True)
