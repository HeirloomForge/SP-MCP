FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements-http.txt .
RUN pip install --no-cache-dir -r requirements-http.txt

# Copy the server
COPY mcp_server_streamable.py .

# Create data directory (will be overridden by volume mount)
RUN mkdir -p /data/super-productivity-mcp/plugin_commands /data/super-productivity-mcp/plugin_responses

# Environment variables
ENV SP_MCP_DATA_DIR=/data
ENV SP_MCP_HOST=0.0.0.0
ENV SP_MCP_PORT=8080

# Expose port
EXPOSE 8080

# Run the server
CMD ["python", "mcp_server_streamable.py"]