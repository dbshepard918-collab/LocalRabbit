import subprocess, json, sys, os, threading, time

def test_mcp_server():
    server_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "interactive-mcp", "dist", "index.js")
    print(f"Testing MCP server at: {server_path}")
    print(f"File exists: {os.path.exists(server_path)}")
    if not os.path.exists(server_path):
        print("ERROR: Server file not found!")
        return False
    print("\nStarting MCP server process...")
    try:
        process = subprocess.Popen(
            ["node", server_path],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
    except FileNotFoundError:
        print("ERROR: Node.js not found!")
        return False
    print(f"Server started with PID: {process.pid}")
    initialize_request = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {"roots": {"listChanged": True}}, "clientInfo": {"name": "LocalRabbit-Test", "version": "1.0.0"}}}
    print("\nSending initialize request...")
    message = json.dumps(initialize_request) + "\n"
    try:
        process.stdin.write(message.encode("utf-8"))
        process.stdin.flush()
    except Exception as e:
        print(f"ERROR writing to stdin: {e}")
        process.terminate()
        return False
    print("Waiting for response...")
    result = [None]
    def read_line():
        try:
            result[0] = process.stdout.readline()
        except:
            pass
    reader = threading.Thread(target=read_line, daemon=True)
    reader.start()
    reader.join(timeout=10)
    if result[0]:
        try:
            response = json.loads(result[0].decode("utf-8").strip())
            print(f"\n{'='*50}")
            print("SUCCESS! MCP Server responded:")
            print(f"{'='*50}")
            print(json.dumps(response, indent=2))
            if "result" in response:
                server_info = response["result"].get("serverInfo", {})
                capabilities = response["result"].get("capabilities", {})
                print(f"\nServer Name: {server_info.get('name', 'unknown')}")
                print(f"Server Version: {server_info.get('version', 'unknown')}")
                print(f"Protocol Version: {response['result'].get('protocolVersion', 'unknown')}")
                initialized_notif = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
                process.stdin.write((json.dumps(initialized_notif) + "\n").encode("utf-8"))
                process.stdin.flush()
                print("\nSent initialized notification.")
                list_tools_request = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
                process.stdin.write((json.dumps(list_tools_request) + "\n").encode("utf-8"))
                process.stdin.flush()
                print("Requesting tools list...")
                tools_result = [None]
                def read_tools():
                    try:
                        tools_result[0] = process.stdout.readline()
                    except:
                        pass
                tools_reader = threading.Thread(target=read_tools, daemon=True)
                tools_reader.start()
                tools_reader.join(timeout=10)
                if tools_result[0]:
                    tools_response = json.loads(tools_result[0].decode("utf-8").strip())
                    if "result" in tools_response:
                        tools = tools_response["result"].get("tools", [])
                        print(f"\nTools available ({len(tools)}):")
                        for tool in tools:
                            print(f"  - {tool.get('name')}: {tool.get('description', '')[:60]}")
                print(f"\n{'='*50}")
                print("MCP SERVER INTEGRATION TEST: PASSED")
                print(f"{'='*50}")
                process.terminate()
                return True
        except json.JSONDecodeError as e:
            print(f"ERROR parsing response: {e}")
            process.terminate()
            return False
    else:
        print("ERROR: No response within timeout!")
        stderr_out = b""
        try:
            process.stderr.close()
        except:
            pass
        process.terminate()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("LocalRabbit + interactive-mcp Integration Test")
    print("=" * 60)
    success = test_mcp_server()
    if success:
        print("\n[RESULT] All tests PASSED!")
    else:
        print("\n[RESULT] Tests FAILED.")
        sys.exit(1)
