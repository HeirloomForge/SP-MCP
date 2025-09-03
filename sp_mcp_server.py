#!/usr/bin/env python3
"""
Super Productivity MCP Server with HTTP Streamable Transport
Following the pattern from the working Vikunja MCP implementation
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

from mcp.server import Server
from mcp.server.models import InitializationOptions
import mcp.types as types

# For HTTP transport
import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SuperProductivityBridge:
    """Handles file-based communication with Super Productivity plugin"""
    
    def __init__(self):
        self.setup_directories()
        
    def setup_directories(self):
        """Setup communication directories"""
        if sys.platform == 'win32':
            data_dir = os.environ.get('APPDATA', os.path.expanduser('~/AppData/Roaming'))
        else:
            data_dir = os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share'))
        
        # Allow Docker override
        if os.environ.get('SP_MCP_DATA_DIR'):
            data_dir = os.environ['SP_MCP_DATA_DIR']
            
        self.base_dir = Path(data_dir) / 'super-productivity-mcp'
        self.command_dir = self.base_dir / 'plugin_commands'
        self.response_dir = self.base_dir / 'plugin_responses'
        
        # Create directories
        self.command_dir.mkdir(parents=True, exist_ok=True)
        self.response_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Command dir: {self.command_dir}")
        logger.info(f"Response dir: {self.response_dir}")
    
    async def send_command(self, action: str, **kwargs) -> Dict[str, Any]:
        """Send command to Super Productivity and wait for response"""
        command_id = f"{action}_{asyncio.get_event_loop().time()}"
        command = {
            "action": action,
            "id": command_id,
            "timestamp": asyncio.get_event_loop().time(),
            **kwargs
        }
        
        # Write command file
        command_file = self.command_dir / f"{command_id}.json"
        with open(command_file, 'w') as f:
            json.dump(command, f, indent=2)
        
        logger.info(f"Sent command: {action}")
        
        # Wait for response
        response_file = self.response_dir / f"{command_id}_response.json"
        
        for _ in range(30):  # 30 second timeout
            if response_file.exists():
                try:
                    with open(response_file, 'r') as f:
                        response = json.load(f)
                    response_file.unlink()  # Clean up
                    logger.info(f"Got response for {action}")
                    return response
                except Exception as e:
                    logger.error(f"Error reading response: {e}")
                    return {"success": False, "error": str(e)}
            await asyncio.sleep(1)
        
        return {"success": False, "error": "Timeout waiting for response"}


# Initialize bridge
bridge = SuperProductivityBridge()

# Create FastAPI app
app = FastAPI()

# Add CORS for n8n
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["mcp-session-id"]
)

# Add logging middleware to see ALL requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"[REQUEST] {request.method} {request.url.path}")
    logger.info(f"[HEADERS] {dict(request.headers)}")
    
    # Log body for POST requests
    if request.method == "POST":
        body = await request.body()
        logger.info(f"[BODY] {body.decode('utf-8') if body else 'empty'}")
        # Need to create new request with body since we consumed it
        from starlette.datastructures import Headers
        from starlette.requests import Request as StarletteRequest
        
        async def receive():
            return {"type": "http.request", "body": body}
        
        request = StarletteRequest(request.scope, receive)
    
    response = await call_next(request)
    logger.info(f"[RESPONSE] Status: {response.status_code}")
    return response

# Create MCP server
mcp_server = Server("super-productivity-mcp")

# Session management
sessions = {}


@mcp_server.list_tools()
async def list_tools() -> List[types.Tool]:
    """List available tools"""
    return [
        types.Tool(
            name="create_task",
            description="Create a new task in Super Productivity",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Task title"},
                    "notes": {"type": "string", "description": "Task notes"},
                    "time_estimate": {"type": "number", "description": "Time estimate in ms"},
                    "project_id": {"type": "string", "description": "Project ID"},
                    "parent_id": {"type": "string", "description": "Parent task ID"}
                },
                "required": ["title"]
            }
        ),
        types.Tool(
            name="get_tasks",
            description="Get all tasks",
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="update_task",
            description="Update a task",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "title": {"type": "string"},
                    "notes": {"type": "string"},
                    "time_estimate": {"type": "number"},
                    "is_done": {"type": "boolean"}
                },
                "required": ["task_id"]
            }
        ),
        types.Tool(
            name="complete_task",
            description="Complete a task",
            inputSchema={
                "type": "object",
                "properties": {"task_id": {"type": "string"}},
                "required": ["task_id"]
            }
        ),
        types.Tool(
            name="get_projects",
            description="Get all projects",
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="create_project",
            description="Create a project",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"}
                },
                "required": ["title"]
            }
        ),
        types.Tool(
            name="get_tags",
            description="Get all tags",
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="create_tag",
            description="Create a tag",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "color": {"type": "string"}
                },
                "required": ["title"]
            }
        )
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> list:
    """Handle tool calls"""
    try:
        result = None
        
        if name == "create_task":
            task_data = {
                "title": arguments.get("title", ""),
                "notes": arguments.get("notes", ""),
                "timeEstimate": arguments.get("time_estimate", 0),
                "projectId": arguments.get("project_id"),
                "parentId": arguments.get("parent_id"),
                "tagIds": []
            }
            result = await bridge.send_command("addTask", data=task_data)
            
        elif name == "get_tasks":
            result = await bridge.send_command("getTasks")
            
        elif name == "update_task":
            task_id = arguments.get("task_id")
            if not task_id:
                result = {"success": False, "error": "task_id required"}
            else:
                updates = {}
                if "title" in arguments:
                    updates["title"] = arguments["title"]
                if "notes" in arguments:
                    updates["notes"] = arguments["notes"]
                if "time_estimate" in arguments:
                    updates["timeEstimate"] = arguments["time_estimate"]
                if "is_done" in arguments:
                    updates["isDone"] = arguments["is_done"]
                result = await bridge.send_command("updateTask", taskId=task_id, data=updates)
                
        elif name == "complete_task":
            task_id = arguments.get("task_id")
            if not task_id:
                result = {"success": False, "error": "task_id required"}
            else:
                result = await bridge.send_command("completeTask", taskId=task_id)
                
        elif name == "get_projects":
            result = await bridge.send_command("getProjects")
            
        elif name == "create_project":
            project_data = {
                "title": arguments.get("title", ""),
                "description": arguments.get("description", "")
            }
            result = await bridge.send_command("createProject", data=project_data)
            
        elif name == "get_tags":
            result = await bridge.send_command("getTags")
            
        elif name == "create_tag":
            tag_data = {
                "title": arguments.get("title", ""),
                "color": arguments.get("color")
            }
            result = await bridge.send_command("createTag", data=tag_data)
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]
        
    except Exception as e:
        logger.error(f"Error in {name}: {str(e)}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}, indent=2))]


# Health check endpoint
@app.get("/health")
async def health():
    return JSONResponse({
        "status": "healthy",
        "service": "super-productivity-mcp",
        "version": "1.0.0",
        "transport": "http-streamable",
        "tools": 8,
        "directories": {
            "commands": str(bridge.command_dir),
            "responses": str(bridge.response_dir)
        }
    })


# Direct invoke endpoint for testing
@app.post("/invoke")
async def invoke(request: Request):
    try:
        body = await request.json()
        action = body.get("action")
        params = body.get("params", {})
        
        if not action:
            return JSONResponse({"error": "Missing action"}, status_code=400)
        
        # Map action to tool name and call
        result = await call_tool(action, params)
        
        return JSONResponse({
            "success": True,
            "result": json.loads(result[0].text) if result else None
        })
        
    except Exception as e:
        logger.error(f"Invoke error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


# MCP endpoint - handles JSON-RPC
@app.post("/mcp")
async def handle_mcp(request: Request):
    try:
        body = await request.json()
        logger.info(f"MCP request: {body.get('method')}")
        
        # Handle JSON-RPC request
        method = body.get("method")
        params = body.get("params", {})
        request_id = body.get("id")
        
        result = None
        
        if method == "initialize":
            result = {
                "protocolVersion": "2025-03-26",
                "serverInfo": {
                    "name": "super-productivity-mcp",
                    "version": "1.0.0"
                },
                "capabilities": {
                    "tools": {"listChanged": False}
                }
            }
            
        elif method == "tools/list":
            tools = await list_tools()
            result = {
                "tools": [
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "inputSchema": tool.inputSchema
                    }
                    for tool in tools
                ]
            }
            
        elif method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            tool_result = await call_tool(tool_name, tool_args)
            result = {
                "content": [{"type": "text", "text": tool_result[0].text}]
            }
            
        else:
            return JSONResponse({
                "jsonrpc": "2.0",
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                },
                "id": request_id
            })
        
        return JSONResponse({
            "jsonrpc": "2.0",
            "result": result,
            "id": request_id
        })
        
    except Exception as e:
        logger.error(f"MCP error: {e}")
        return JSONResponse({
            "jsonrpc": "2.0",
            "error": {
                "code": -32603,
                "message": str(e)
            },
            "id": body.get("id") if "body" in locals() else None
        })


if __name__ == "__main__":
    port = int(os.environ.get("SP_MCP_PORT", 8080))
    host = os.environ.get("SP_MCP_HOST", "0.0.0.0")
    
    logger.info(f"Starting SP-MCP server on {host}:{port}")
    logger.info(f"Health: http://{host}:{port}/health")
    logger.info(f"MCP: http://{host}:{port}/mcp")
    
    uvicorn.run(app, host=host, port=port)