"""Bounded synchronous MCP tools over newline-delimited UTF-8 JSON-RPC."""
import json
import math
import re

VERSION = "2025-06-18"
LIMIT = 8192


def encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def decode(data):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError
        return obj

    def finite(text):
        number = float(text)
        if not math.isfinite(number):
            raise ValueError
        return number

    if len(data) > LIMIT:
        raise ValueError
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=finite,
                      parse_float=finite)


def error(rid, code, message, data=None):
    detail = dict(code=code, message=message)
    if data is not None:
        detail["data"] = data
    return dict(jsonrpc="2.0", id=rid, error=detail)


def valid_id(rid):
    return (type(rid) is int and abs(rid) < 2**53 or
            type(rid) is str and re.fullmatch("[A-Za-z0-9_.-]{1,64}", rid))


class Session:
    def __init__(self, discover, call, invalid):
        self.discover, self.call, self.invalid = discover, call, invalid
        self.state = "new"

    def respond(self, request):
        if (type(request) is not dict or request.get("jsonrpc") != "2.0"
                or type(request.get("method")) is not str
                or set(request) - {"jsonrpc", "method", "params", "id"}):
            return error(None, -32600, "Invalid Request")
        method, params = request["method"], request.get("params", {})
        if "id" not in request:
            if (method == "notifications/initialized" and self.state == "waiting"
                    and type(params) is dict and set(params) <= {"_meta"}
                    and type(params.get("_meta", {})) is dict):
                self.state = "ready"
            return None
        rid = request["id"]
        if not valid_id(rid):
            return error(None, -32600, "Invalid Request")

        def ok(result):
            return dict(jsonrpc="2.0", id=rid, result=result)

        bad = error(rid, -32602, "Invalid params", self.invalid("INVALID_ARGUMENTS"))
        if type(params) is not dict or type(params.get("_meta", {})) is not dict:
            return bad
        params = {k: v for k, v in params.items() if k != "_meta"}
        if method == "ping":
            return bad if params else ok({})
        if method == "initialize":
            if self.state != "new":
                return error(rid, -32600, "Already initialized")
            client = params.get("clientInfo")
            if (set(params) != {"protocolVersion", "capabilities", "clientInfo"}
                    or type(params["protocolVersion"]) is not str or not params["protocolVersion"]
                    or type(params["capabilities"]) is not dict or type(client) is not dict
                    or not all(type(client.get(k)) is str and client[k] for k in ("name", "version"))):
                return bad
            self.state = "waiting"
            return ok(dict(protocolVersion=VERSION, capabilities={"tools": {"listChanged": False}},
                           serverInfo=dict(name="fictional-branch", version="1.0.0")))
        if self.state != "ready":
            return error(rid, -32002, "Not initialized")
        if method == "tools/list":
            return bad if params else ok(self.discover())
        if method != "tools/call":
            return error(rid, -32601, "Method not found")
        if set(params) - {"name", "arguments"} or type(params.get("name")) is not str:
            return bad
        report = self.call(params["name"], params.get("arguments", {}))
        if report["reason"] in ("UNKNOWN_TOOL", "INVALID_ARGUMENTS"):
            return error(rid, -32602, "Invalid params", report)
        return ok(dict(content=[dict(type="text", text=encode(report).decode("ascii"))],
                       structuredContent=report, isError=report["refused"]))


def serve(reader, writer, discover, call, invalid):
    session = Session(discover, call, invalid)
    while line := reader.readline(LIMIT + 1):
        if len(line) > LIMIT:
            while line and not line.endswith(b"\n"):
                line = reader.readline(LIMIT + 1)
            response = error(None, -32600, "Frame too large")
        else:
            try:
                request = decode(line)
            except (ValueError, RecursionError):
                response = error(None, -32700, "Parse error")
            else:
                response = session.respond(request)
        if response is not None:
            payload = encode(response)
            if len(payload) + 1 > LIMIT:
                payload = encode(error(response["id"], -32603, "Response too large"))
            writer.write(payload + b"\n")
            writer.flush()
    return 0
