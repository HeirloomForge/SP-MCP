# SP-MCP HTTP Server for n8n Integration

This is an HTTP-enabled version of the SP-MCP server that allows n8n (and other HTTP clients) to interact with Super Productivity while maintaining compatibility with the original file-based plugin system.

## Architecture

```
n8n (Docker) → HTTP API → SP-MCP Server → File System → SP Plugin → Super Productivity
```

The server operates in two modes:
- **MCP Mode** (default): Standard MCP protocol for Claude Desktop
- **HTTP Mode**: REST API for n8n and other HTTP clients

Both modes use the same file-based communication with the Super Productivity plugin.

## Setup Instructions

### 1. Prerequisites

- Super Productivity running on Windows with the SP-MCP plugin installed
- Docker Desktop for Windows
- The plugin must be running and watching for files

### 2. Configuration

Clone the repository and set up configuration:
```bash
git clone https://github.com/organicmoron/SP-MCP.git
cd SP-MCP
git checkout n8n-http-integration

# Copy and edit environment configuration
cp .env.example .env
# Edit .env with your settings:
# - SP_DATA_PATH: Your Windows AppData path
# - DOCKER_IMAGE: Your Docker image (default: sp-mcp:latest)
# - DOCKER_NETWORK: Your Docker network (default: bridge)
# - SP_MCP_AUTH_TOKEN: Optional Bearer token for authentication
```

### 3. Running the Server

```bash
# Build and start the HTTP server
docker-compose up -d

# Check logs
docker-compose logs -f sp-mcp-http

# Test the server
curl http://localhost:8080/health
```

### 4. n8n Configuration

In n8n, you can use the HTTP Request node to interact with the API:

#### Example: Create a Task
- **Method**: POST
- **URL**: `http://your-server:8080/tasks`
- **Body**:
```json
{
  "title": "Review quarterly report #work",
  "notes": "Check financial data",
  "time_estimate": 3600000
}
```

#### Example: Get All Tasks
- **Method**: GET
- **URL**: `http://your-server:8080/tasks`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/tasks` | Create a new task |
| GET | `/tasks` | Get all tasks |
| PUT | `/tasks` | Update a task |
| POST | `/tasks/{id}/complete` | Complete a task |
| GET | `/projects` | Get all projects |
| POST | `/projects` | Create a project |
| GET | `/tags` | Get all tags |
| POST | `/tags` | Create a tag |
| POST | `/notifications` | Show notification |
| GET | `/debug` | Debug information |

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SP_MCP_MODE` | Server mode: `mcp` or `http` | `mcp` |
| `SP_MCP_DATA_DIR` | Data directory path | Platform default |
| `SP_MCP_HTTP_HOST` | HTTP server host | `0.0.0.0` |
| `SP_MCP_HTTP_PORT` | HTTP server port | `8080` |

## n8n Workflow Example

Here's a simple n8n workflow JSON that creates a task:

```json
{
  "nodes": [
    {
      "parameters": {
        "method": "POST",
        "url": "http://sp-mcp-http:8080/tasks",
        "sendBody": true,
        "bodyParameters": {
          "parameters": [
            {
              "name": "title",
              "value": "=Task from n8n: {{$json.title}}"
            },
            {
              "name": "notes",
              "value": "=Created at {{$now}}"
            }
          ]
        }
      },
      "name": "Create SP Task",
      "type": "n8n-nodes-base.httpRequest",
      "position": [450, 300]
    }
  ]
}
```

## Using with n8n MCP Client Node

If you want to use n8n's MCP Client node instead of HTTP:

1. Keep the server in MCP mode (`SP_MCP_MODE=mcp`)
2. Configure the MCP Client node in n8n to connect to the server
3. The server will handle standard MCP protocol

## Troubleshooting

### Server can't find files
- Ensure Super Productivity is running with the plugin active
- Check volume mount path is correct
- Verify permissions on the AppData directory

### Tasks not appearing
- Check Super Productivity plugin dashboard for errors
- Look at server logs: `docker-compose logs sp-mcp-http`
- Verify the plugin is polling (default 2 seconds)

### Connection refused from n8n
- Ensure containers are on the same network
- Check firewall rules
- Verify the server is running: `docker ps`

## Security Considerations

- The HTTP API has no authentication by default
- Consider adding API key authentication for production
- Use network isolation in Docker
- Don't expose port 8080 publicly without authentication

## Development

To run in development mode without Docker:

```bash
# Install dependencies
pip install -r requirements-http.txt

# Run in HTTP mode
export SP_MCP_MODE=http
python mcp_server_http.py

# Or run in MCP mode for Claude
export SP_MCP_MODE=mcp
python mcp_server_http.py
```