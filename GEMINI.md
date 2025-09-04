# Gemini Code Assistant Context

## Project Overview

This project is a bridge between the Super Productivity application and Claude Desktop, enabling users to manage their tasks and projects in Super Productivity through natural language commands in Claude. It utilizes the Model Context Protocol (MCP) for this integration.

The architecture consists of two main components:

1.  **Python MCP Server:** A Python backend that acts as an MCP server. It receives commands from Claude Desktop and communicates with the Super Productivity plugin. Two versions are provided:
    *   `mcp_server.py`: A standard server using stdin/stdout communication.
    *   `sp_mcp_server.py`: An HTTP-based server using FastAPI, suitable for containerized deployments and potentially other integrations (like n8n).

2.  **Super Productivity Plugin:** A JavaScript plugin (`plugin.js`) that runs within Super Productivity. It polls for commands from the MCP server, executes them within the application, and sends back responses.

Communication between the Python server and the JavaScript plugin is handled through a file-based system, where JSON command and response files are exchanged in a designated directory (`super-productivity-mcp` in the user's application data folder).

The project also includes Docker support for running the HTTP-based server in a containerized environment.

## Building and Running

### Local Development

**Prerequisites:**

*   Python 3.8+
*   pip

**Setup:**

The project includes setup scripts for easy installation:

*   **Windows:** Run `setup.bat`
*   **Linux/macOS:** Run `chmod +x setup.sh && ./setup.sh`

These scripts will:
1.  Install the required Python dependencies from `requirements.txt`.
2.  Create the necessary communication directories.
3.  Copy the `mcp_server.py` to the appropriate location.
4.  Attempt to automatically configure Claude Desktop by modifying its configuration file.

**Running the Server:**

After running the setup script, a `start_mcp_server` script (or similar) will be created in the data directory. Run this script to start the local MCP server.

### Docker

**Prerequisites:**

*   Docker
*   Docker Compose

**Running the Server:**

To run the HTTP-based server in a Docker container, use the following command:

```bash
docker-compose up -d
```

This will build the Docker image using the `Dockerfile` and start the service defined in `docker-compose.yml`. The server will be available on the port specified in the `.env` file (defaulting to 8080).

### Building and Pushing to a Private Registry

To build the Docker image for a private registry, use the `docker build` command. The image should be tagged with the registry's address, the image name (`sp-mcp`), and the `latest` tag.

```bash
docker build -t registry.heirloomforge.com/sp-mcp:latest .
```

After building the image, push it to the private registry using the `docker push` command.

```bash
docker push registry.heirloomforge.com/sp-mcp:latest
```

**Note:** Before pushing for the first time, you may need to manually create the `sp-mcp` repository in your private registry. Ensure you are authenticated with your registry.

### Super Productivity Plugin Installation

The plugin must be installed manually in Super Productivity:

1.  Go to **Settings > Plugins**.
2.  Click **Upload Plugin**.
3.  Select the `plugin.zip` file.

## Development Conventions

*   **Communication Protocol:** The core of the integration is the file-based communication between the Python server and the JavaScript plugin. This is orchestrated through JSON files in the `plugin_commands` and `plugin_responses` directories.
*   **Tool Definitions:** The available commands for Claude are defined as "tools" in `mcp_server.py` and `sp_mcp_server.py`. When adding new functionality, a new tool with a clearly defined input schema must be created.
*   **Configuration:** The `plugin.js` file contains a configuration section at the top. It also loads and saves a `mcp_bridge_config.json` file for persistent settings.
*   **Dependencies:** Python dependencies are managed in `requirements.txt` (for the local server) and `requirements-http.txt` (for the Dockerized HTTP server).
*   **Logging:** The Python servers are configured to log information to both the console and a `mcp_server.log` file in the data directory.
