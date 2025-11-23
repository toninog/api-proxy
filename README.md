# API Proxy Server

A lightweight, configurable API proxy server built with Python FastAPI that forwards requests from one network to backend APIs in another network. Similar to AWS API Gateway proxy functionality.

## Features

- YAML-based configuration for multiple proxy endpoints
- Threaded architecture - each proxy runs in its own thread
- Docker containerized deployment
- Request/response forwarding with headers
- Health check endpoints for each proxy
- Configurable timeouts and logging
- Supports all HTTP methods (GET, POST, PUT, DELETE, PATCH, etc.)

## Project Structure

```
api_proxy/
├── config.yaml          # Proxy configuration file
├── main.py              # Main server entry point
├── proxy_handler.py     # Core proxy forwarding logic
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container image definition
├── docker-compose.yml   # Docker orchestration
└── README.md            # This file
```

## Configuration

Edit `config.yaml` to define your proxy endpoints:

```yaml
proxies:
  - name: "example-api"
    description: "Example API proxy"
    listen_port: 8001
    target_url: "https://api.example.com"
    routes:
      - path: "/api/v1/*"
        methods: ["GET", "POST", "PUT", "DELETE", "PATCH"]

  - name: "internal-service"
    description: "Internal service proxy"
    listen_port: 8002
    target_url: "http://internal-api.local:3000"
    routes:
      - path: "/data/*"
        methods: ["GET", "POST"]

settings:
  request_timeout: 30
  enable_logging: true
  log_level: "INFO"
```

### Configuration Options

**Proxy Configuration:**
- `name`: Identifier for the proxy (used in logs and health checks)
- `description`: Human-readable description
- `listen_port`: Port where this proxy will listen
- `target_url`: Backend API URL to forward requests to
- `routes`: List of path patterns and HTTP methods to proxy
  - `path`: URL path pattern (use `/*` for wildcard matching)
  - `methods`: List of HTTP methods to accept

**Global Settings:**
- `request_timeout`: Timeout for backend requests in seconds (default: 30)
- `enable_logging`: Enable request/response logging (default: true)
- `log_level`: Logging level - DEBUG, INFO, WARNING, ERROR (default: INFO)

## Docker Deployment

### Build and Run with Docker Compose

```bash
docker-compose build
```

```bash
docker-compose up -d
```

### View Logs

```bash
docker-compose logs -f
```

### Stop the Service

```bash
docker-compose down
```

### Restart After Config Changes

After modifying `config.yaml`, restart the container:

```bash
docker-compose restart
```

### Port Configuration

If you add more proxies, update the port mappings in `docker-compose.yml`:

```yaml
ports:
  - "8001:8001"
  - "8002:8002"
  - "8003:8003"
```

## Local Development

### Prerequisites

- Python 3.11+
- pip

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Locally

```bash
python main.py
```

## Usage

Once the proxy server is running, send requests to the configured ports:

```bash
# Example: Forward request through proxy on port 8001
curl http://localhost:8001/api/v1/users

# Check health status
curl http://localhost:8001/health
```

The proxy will forward the request to the configured `target_url` and return the response.

## Health Checks

Each proxy exposes a health check endpoint at `/health`:

```bash
curl http://localhost:8001/health
```

Response:
```json
{
  "status": "healthy",
  "proxy": "example-api",
  "target": "https://api.example.com"
}
```

## How It Works

1. The main server reads `config.yaml` on startup
2. For each proxy configuration, it creates a FastAPI application
3. Each FastAPI app runs in a separate thread on its configured port
4. Incoming requests are forwarded to the backend API using httpx
5. Responses from the backend are returned to the client
6. Headers, query parameters, and request bodies are preserved

## Troubleshooting

**Port already in use:**
- Change the `listen_port` in config.yaml
- Ensure no other services are using the configured ports

**Connection timeout:**
- Increase `request_timeout` in settings
- Verify backend API is accessible from the container

**Cannot reach backend API:**
- Check network connectivity
- Verify `target_url` is correct
- Ensure firewall rules allow outbound connections

## Security Considerations

- This proxy forwards all headers and request data
- Add authentication/authorization middleware if needed
- Use HTTPS for production deployments
- Restrict network access using firewall rules
- Monitor logs for suspicious activity

## License

MIT
