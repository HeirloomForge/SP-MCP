# Docker Container Networking Troubleshooting Guide

This guide will help you diagnose and resolve networking issues between your `n8n` and `sp-mcp` Docker containers. The most common cause for a "timeout" or "connection refused" error between containers is that they are not running on the same Docker network.

Follow these steps in PowerShell on your server to identify and fix the problem.

---

### Step 1: Verify Both Containers Are Running

First, ensure that both your `n8n` and `sp-mcp` containers are currently running.

Run the following command:
```powershell
docker ps
```

Look at the output and verify that you see both containers listed with a status of "Up". If one of them is not running, you'll need to start it or check its logs for errors (`docker logs <container_name>`).

---

### Step 2: Identify the Networks for Each Container

Next, let's find out which network(s) each container is connected to.

**A. Check the `sp-mcp` container's networks:**
```powershell
docker inspect sp-mcp --format '{{json .NetworkSettings.Networks}}'
```
*(Replace `sp-mcp` if your container has a different name)*

**B. Check the `n8n` container's networks:**
```powershell
docker inspect <n8n_container_name> --format '{{json .NetworkSettings.Networks}}'
```
*(Replace `<n8n_container_name>` with the actual name of your n8n container from the `docker ps` command)*

**What to look for:**
Compare the output of these two commands. For the containers to communicate using their names (`http://sp-mcp:8080`), they **must** share at least one network.

---

### Step 3: Inspect the Shared Network

If you found a common network in the previous step, inspect it to confirm both containers are listed as members.

Run this command, replacing `<shared_network_name>` with the actual network name:
```powershell
docker network inspect <shared_network_name>
```

In the JSON output, look for the `"Containers"` section. It should list both your `sp-mcp` and `n8n` containers. If it doesn't, they are not on the same network.

---

### Step 4: Test Connectivity with `ping`

If the containers appear to be on the same network, you can test the direct connection from the `n8n` container to the `sp-mcp` container.

Execute a `ping` command inside the `n8n` container:
```powershell
docker exec <n8n_container_name> ping sp-mcp
```
*(Replace `<n8n_container_name>` with your n8n container's name)*

*   **Successful Ping:** If you see replies (e.g., `64 bytes from sp-mcp...`), the networking is likely correct, and the issue might be with a firewall or the application inside the `sp-mcp` container.
*   **Unsuccessful Ping:** If you see an error like `ping: bad address 'sp-mcp'`, the containers cannot resolve each other's names, which confirms they are not on a shared network.

---

## How to Fix the Issue

The best way to fix this is by ensuring both services are part of the same `docker-compose.yml` or that they are configured to use a shared, external network.

### Recommended Solution: Use a Shared Docker Network

You mentioned you have a network named `n8n-supabase-network`. You should ensure both your `n8n` service and your `sp-mcp` service are attached to this network.

Your `docker-compose.yml` for the `sp-mcp` service already includes a network configuration.

```yaml
services:
  sp-mcp:
    # ... (other service config)
    networks:
      - n8n-supabase-network

networks:
  n8n-supabase-network:
    external: true
```

Ensure your `n8n` service's `docker-compose.yml` also has a similar network configuration.

If you need to connect a running container to a network manually, you can use this command:
```powershell
docker network connect <network_name> <container_name>
```

However, the recommended approach is to define the shared network in your `docker-compose.yml` files for a persistent configuration.
