import subprocess, json, sys, os, threading, time
from typing import Optional, Any

class MCPBridge:
    """Bridge between LocalRabbit and the interactive-mcp MCP server."""
    
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_config.json")
        with open(config_path) as f:
            self.config = json.load(f)
        self.server_path = self.config["localrabbit"]["mcp_server_path"]
        self.process = None
        self._request_id = 0
        self._lock = threading.Lock()
        self._responses = {}
        self._reader_thread = None
        self._running = False
        self._initialized = False

    def _next_id(self):
        with self._lock:
            self._request_id += 1
            return self._request_id

    def start(self):
        try:
            self.process = subprocess.Popen(
                ["node", self.server_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )
            self._running = True
            self._reader_thread = threading.Thread(target=self._read_responses, daemon=True)
            self._reader_thread.start()
            self._initialize()
            print(f"[MCPBridge] Server started (PID: {self.process.pid})")
            return True
        except Exception as e:
            print(f"[MCPBridge] ERROR: {e}")
            return False

    def _initialize(self):
        response = self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {"roots": {"listChanged": True}},
            "clientInfo": {"name": "LocalRabbit", "version": "1.0.0"}
        })
        if response and "result" in response:
            self._initialized = True
            self._send_notification("notifications/initialized", {})
            print(f"[MCPBridge] Initialized: {response['result'].get('serverInfo', {})}")
        return response

    def _read_responses(self):
        buffer = b""
        while self._running and self.process and self.process.poll() is None:
            try:
                chunk = self.process.stdout.read(1)
                if not chunk:
                    break
                buffer += chunk
                if chunk == b"\n":
                    line = buffer.strip()
                    buffer = b""
                    if line:
                        try:
                            message = json.loads(line.decode("utf-8"))
                            msg_id = message.get("id")
                            if msg_id is not None:
                                self._responses[msg_id] = message
                        except json.JSONDecodeError:
                            pass
            except Exception:
                break

    def _send_request(self, method, params, timeout=30.0):
        if not self.process or self.process.poll() is not None:
            return None
        req_id = self._next_id()
        request = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
        try:
            message = json.dumps(request) + "\n"
            self.process.stdin.write(message.encode("utf-8"))
            self.process.stdin.flush()
        except Exception as e:
            print(f"[MCPBridge] Send error: {e}")
            return None
        start_time = time.time()
        while time.time() - start_time < timeout:
            if req_id in self._responses:
                return self._responses.pop(req_id)
            time.sleep(0.05)
        return None

    def _send_notification(self, method, params):
        if not self.process or self.process.poll() is not None:
            return
        notification = {"jsonrpc": "2.0", "method": method, "params": params}
        try:
            message = json.dumps(notification) + "\n"
            self.process.stdin.write(message.encode("utf-8"))
            self.process.stdin.flush()
        except Exception:
            pass

    def call_tool(self, tool_name, arguments, timeout=120.0):
        if not self._initialized:
            print("[MCPBridge] Not initialized.")
            return None
        response = self._send_request("tools/call", {"name": tool_name, "arguments": arguments}, timeout=timeout)
        if response and "result" in response:
            return response["result"]
        return None

    def list_tools(self):
        response = self._send_request("tools/list", {})
        if response and "result" in response:
            return response["result"].get("tools", [])
        return []

    def request_user_input(self, question, options=None, timeout=120.0):
        args = {"question": question}
        if options:
            args["options"] = options
        result = self.call_tool("request_user_input", args, timeout=timeout)
        if result and "content" in result:
            for item in result["content"]:
                if item.get("type") == "text":
                    return item.get("text")
        return None

    def send_notification(self, message, title="LocalRabbit"):
        result = self.call_tool("message_complete_notification", {"message": message, "title": title})
        return result is not None

    def start_intensive_chat(self, session_name="LocalRabbit Session"):
        result = self.call_tool("start_intensive_chat", {"sessionName": session_name})
        return result is not None

    def ask_intensive_chat(self, question, timeout=120.0):
        result = self.call_tool("ask_intensive_chat", {"question": question}, timeout=timeout)
        if result and "content" in result:
            for item in result["content"]:
                if item.get("type") == "text":
                    return item.get("text")
        return None

    def stop_intensive_chat(self):
        result = self.call_tool("stop_intensive_chat", {})
        return result is not None

    def stop(self):
        self._running = False
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except:
                self.process.kill()
            self.process = None
        self._initialized = False
        print("[MCPBridge] Server stopped.")

    def is_running(self):
        return self.process is not None and self.process.poll() is None

    def get_status(self):
        return {
            "running": self.is_running(),
            "initialized": self._initialized,
            "pid": self.process.pid if self.process else None,
            "server_path": self.server_path
        }

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.stop()
