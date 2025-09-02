#!/usr/bin/env python3
"""
HTTP-streamable MCP Server for Super Productivity
Compatible with n8n MCP Client Tool node
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import Tool, TextContent
from mcp.server.session import ServerSession
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import JSONResponse


class SuperProductivityMCPServer:
    def __init__(self):
        self.server = Server("super-productivity-mcp")
        self.base_dir = None
        self.command_dir = None
        self.response_dir = None
        self.setup_directories()
        self.setup_logging()
        self.setup_tools()
        
    def setup_directories(self):
        """Setup MCP communication directories"""
        # Get platform-specific data directory
        if sys.platform == 'win32':
            data_dir = os.environ.get('APPDATA', os.path.expanduser('~/AppData/Roaming'))
        else:
            data_dir = os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share'))
        
        # Allow override via environment variable (useful for Docker)
        if os.environ.get('SP_MCP_DATA_DIR'):
            data_dir = os.environ['SP_MCP_DATA_DIR']
            
        self.base_dir = Path(data_dir) / 'super-productivity-mcp'
        self.command_dir = self.base_dir / 'plugin_commands'
        self.response_dir = self.base_dir / 'plugin_responses'
        
        # Create directories if they don't exist
        self.command_dir.mkdir(parents=True, exist_ok=True)
        self.response_dir.mkdir(parents=True, exist_ok=True)
        
        logging.info(f"Base directory: {self.base_dir}")
        logging.info(f"Command directory: {self.command_dir}")
        logging.info(f"Response directory: {self.response_dir}")
        
    def setup_logging(self):
        """Setup logging configuration"""
        log_file = self.base_dir / 'mcp_server_streamable.log'
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        
    def setup_tools(self):
        """Setup MCP tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            return [
                Tool(
                    name="create_task",
                    description="Create a new task in Super Productivity",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Task title with SP syntax support (#tags, +projects, @scheduling)"},
                            "notes": {"type": "string", "description": "Task notes/description"},
                            "time_estimate": {"type": "number", "description": "Time estimate in milliseconds"},
                            "project_id": {"type": "string", "description": "Project ID to assign task to"},
                            "parent_id": {"type": "string", "description": "Parent task ID for subtasks"}
                        },
                        "required": ["title"]
                    }
                ),
                Tool(
                    name="get_tasks",
                    description="Get all tasks from Super Productivity",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="update_task",
                    description="Update an existing task",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "Task ID to update"},
                            "title": {"type": "string", "description": "New task title"},
                            "notes": {"type": "string", "description": "New task notes"},
                            "time_estimate": {"type": "number", "description": "New time estimate in milliseconds"},
                            "is_done": {"type": "boolean", "description": "Mark task as done"}
                        },
                        "required": ["task_id"]
                    }
                ),
                Tool(
                    name="complete_and_archive_task",
                    description="Mark a task as done and archive it",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "Task ID to complete"}
                        },
                        "required": ["task_id"]
                    }
                ),
                Tool(
                    name="get_projects",
                    description="Get all projects",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="create_project",
                    description="Create a new project",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Project title"},
                            "description": {"type": "string", "description": "Project description"}
                        },
                        "required": ["title"]
                    }
                ),
                Tool(
                    name="get_tags",
                    description="Get all tags",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="create_tag",
                    description="Create a new tag",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Tag title"},
                            "color": {"type": "string", "description": "Tag color (hex)"}
                        },
                        "required": ["title"]
                    }
                ),
                Tool(
                    name="show_notification",
                    description="Show a notification in Super Productivity",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Notification title"},
                            "body": {"type": "string", "description": "Notification body"},
                            "type": {"type": "string", "description": "Notification type (info, success, warning, error)"}
                        },
                        "required": ["title"]
                    }
                ),
                Tool(
                    name="debug_directories",
                    description="Debug MCP directories and file system",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
            ]
            
        @self.server.call_tool()
        async def handle_call_tool(
            name: str, arguments: dict
        ) -> list:
            try:
                if name == "create_task":
                    result = await self.create_task(arguments)
                elif name == "get_tasks":
                    result = await self.get_tasks(arguments)
                elif name == "update_task":
                    result = await self.update_task(arguments)
                elif name == "complete_and_archive_task":
                    result = await self.complete_and_archive_task(arguments)
                elif name == "get_projects":
                    result = await self.get_projects(arguments)
                elif name == "create_project":
                    result = await self.create_project(arguments)
                elif name == "get_tags":
                    result = await self.get_tags(arguments)
                elif name == "create_tag":
                    result = await self.create_tag(arguments)
                elif name == "show_notification":
                    result = await self.show_notification(arguments)
                elif name == "debug_directories":
                    result = await self.debug_directories(arguments)
                else:
                    return [TextContent(type="text", text=f"Unknown tool: {name}")]
                
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            except Exception as e:
                logging.error(f"Error in tool {name}: {str(e)}")
                return [TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def send_command(self, action: str, **kwargs) -> Dict[str, Any]:
        """Send a command to Super Productivity plugin"""
        command = {
            "action": action,
            "id": f"{action}_{asyncio.get_event_loop().time()}",
            "timestamp": asyncio.get_event_loop().time(),
            **kwargs
        }
        
        # Write command file
        command_file = self.command_dir / f"{command['id']}.json"
        with open(command_file, 'w') as f:
            json.dump(command, f, indent=2)
        
        logging.info(f"Sent command: {action} -> {command_file}")
        
        # Wait for response (with timeout)
        response_file = self.response_dir / f"{command['id']}_response.json"
        
        for _ in range(30):  # Wait up to 30 seconds
            if response_file.exists():
                try:
                    with open(response_file, 'r') as f:
                        response = json.load(f)
                    
                    # Clean up response file
                    response_file.unlink()
                    
                    logging.info(f"Received response for {action}: {response.get('success', 'unknown')}")
                    return response
                    
                except Exception as e:
                    logging.error(f"Error reading response file: {e}")
                    break
                    
            await asyncio.sleep(1)
        
        # Timeout
        logging.warning(f"Timeout waiting for response to {action}")
        return {"success": False, "error": "Timeout waiting for response"}
    
    async def create_task(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new task"""
        task_data = {
            "title": args.get("title", ""),
            "notes": args.get("notes", ""),
            "timeEstimate": args.get("time_estimate", 0),
            "projectId": args.get("project_id"),
            "parentId": args.get("parent_id"),
            "tagIds": []
        }
        
        return await self.send_command("addTask", data=task_data)
    
    async def get_tasks(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get all tasks"""
        return await self.send_command("getTasks")
    
    async def update_task(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Update a task"""
        task_id = args.get("task_id")
        if not task_id:
            return {"success": False, "error": "task_id is required"}
        
        updates = {}
        
        if "title" in args:
            updates["title"] = args["title"]
        
        if "notes" in args:
            updates["notes"] = args["notes"]
            
        if "time_estimate" in args:
            updates["timeEstimate"] = args["time_estimate"]
            
        if "is_done" in args:
            updates["isDone"] = args["is_done"]
        
        return await self.send_command("updateTask", taskId=task_id, data=updates)
    
    async def complete_and_archive_task(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Mark a task as done and archive it"""
        task_id = args.get("task_id")
        if not task_id:
            return {"success": False, "error": "task_id is required"}
        
        return await self.send_command("completeTask", taskId=task_id)
    
    async def get_projects(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get all projects"""
        return await self.send_command("getProjects")
    
    async def create_project(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new project"""
        project_data = {
            "title": args.get("title", ""),
            "description": args.get("description", "")
        }
        
        return await self.send_command("createProject", data=project_data)
    
    async def get_tags(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get all tags"""
        return await self.send_command("getTags")
    
    async def create_tag(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new tag"""
        tag_data = {
            "title": args.get("title", ""),
            "color": args.get("color")
        }
        
        return await self.send_command("createTag", data=tag_data)
    
    async def show_notification(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Show a notification"""
        return await self.send_command("showNotification", **args)
    
    async def debug_directories(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Debug directories"""
        return {
            "base_directory": str(self.base_dir),
            "command_directory": str(self.command_dir),
            "response_directory": str(self.response_dir),
            "exists": {
                "base": self.base_dir.exists(),
                "commands": self.command_dir.exists(),
                "responses": self.response_dir.exists()
            }
        }


# Create the MCP server instance
mcp_server = SuperProductivityMCPServer()

# Optional authentication check
def check_auth(request):
    """Check Bearer token authentication if configured"""
    auth_token = os.environ.get("SP_MCP_AUTH_TOKEN")
    
    # If no token is configured, allow all requests
    if not auth_token:
        return True
    
    # Check Authorization header
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        provided_token = auth_header[7:]  # Remove "Bearer " prefix
        return provided_token == auth_token
    
    return False


# Create the SSE handler endpoint
async def handle_sse(request):
    """Handle SSE requests for MCP protocol"""
    # Check authentication
    if not check_auth(request):
        logging.warning("Unauthorized access attempt")
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    
    logging.info("SSE connection established")
    
    # Create the SSE transport
    sse = SseServerTransport("/messages")
    
    # Create a session
    async with ServerSession(mcp_server.server, sse) as session:
        # Initialize the session
        await session.initialize(
            InitializationOptions(
                server_name="super-productivity-mcp",
                server_version="1.0.0",
                capabilities=mcp_server.server.get_capabilities()
            )
        )
        
        # Start handling messages
        async with sse:
            await session.send_messages()
    
    return sse.response


# Health check endpoint
async def handle_health(request):
    """Health check endpoint"""
    if not check_auth(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    
    return JSONResponse({"status": "healthy", "authenticated": bool(os.environ.get("SP_MCP_AUTH_TOKEN"))})


# Create the Starlette app
app = Starlette(
    routes=[
        Route("/sse", endpoint=handle_sse, methods=["GET"]),
        Route("/health", endpoint=handle_health, methods=["GET"])
    ]
)


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.environ.get("SP_MCP_PORT", 8080))
    host = os.environ.get("SP_MCP_HOST", "0.0.0.0")
    
    logging.info(f"Starting SP-MCP HTTP-streamable server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)