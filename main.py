"""
API Proxy Server - Main entry point
Reads YAML configuration and spawns threaded proxy servers
"""
import asyncio
import logging
import sys
import threading
from typing import Dict, List, Any
import yaml
from fastapi import FastAPI, Request
import uvicorn
from proxy_handler import ProxyHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file

    Args:
        config_path: Path to configuration file

    Returns:
        Configuration dictionary
    """
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Loaded configuration from {config_path}")
        return config
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {config_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML configuration: {e}")
        sys.exit(1)


def create_proxy_app(proxy_config: Dict[str, Any], global_settings: Dict[str, Any]) -> FastAPI:
    """
    Create FastAPI application for a proxy endpoint

    Args:
        proxy_config: Proxy configuration
        global_settings: Global settings from config

    Returns:
        FastAPI application instance
    """
    app = FastAPI(
        title=proxy_config.get('name', 'API Proxy'),
        description=proxy_config.get('description', 'API Proxy Server')
    )

    # Initialize proxy handler
    timeout = global_settings.get('request_timeout', 30)
    proxy_handler = ProxyHandler(
        target_url=proxy_config['target_url'],
        timeout=timeout
    )

    # Create routes based on configuration
    routes = proxy_config.get('routes', [])

    for route_config in routes:
        path = route_config['path']
        methods = route_config.get('methods', ['GET'])

        # Convert wildcard path to FastAPI path parameter
        # Example: /api/v1/* -> /api/v1/{path:path}
        if path.endswith('/*'):
            fastapi_path = path[:-1] + '{path:path}'
        else:
            fastapi_path = path

        async def proxy_request(request: Request, path: str = ""):
            """Handle proxy request"""
            # Reconstruct the original path
            request_path = str(request.url.path)
            return await proxy_handler.forward_request(request, request_path)

        # Register route for each HTTP method
        for method in methods:
            app.add_api_route(
                fastapi_path,
                proxy_request,
                methods=[method],
                tags=[proxy_config['name']]
            )

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "proxy": proxy_config['name'],
            "target": proxy_config['target_url']
        }

    # Shutdown handler
    @app.on_event("shutdown")
    async def shutdown_event():
        await proxy_handler.close()

    return app


def run_proxy_server(proxy_config: Dict[str, Any], global_settings: Dict[str, Any]):
    """
    Run proxy server in a thread

    Args:
        proxy_config: Proxy configuration
        global_settings: Global settings
    """
    app = create_proxy_app(proxy_config, global_settings)
    port = proxy_config['listen_port']
    name = proxy_config['name']

    logger.info(f"Starting proxy server '{name}' on port {port}")
    logger.info(f"Forwarding to: {proxy_config['target_url']}")

    # Run uvicorn server
    config = uvicorn.Config(
        app=app,
        host="0.0.0.0",
        port=port,
        log_level=global_settings.get('log_level', 'info').lower()
    )
    server = uvicorn.Server(config)
    server.run()


def main():
    """Main entry point"""
    # Load configuration
    config = load_config()

    # Get global settings
    global_settings = config.get('settings', {})

    # Set log level
    log_level = global_settings.get('log_level', 'INFO')
    logging.getLogger().setLevel(getattr(logging, log_level))

    # Get proxy configurations
    proxies = config.get('proxies', [])

    if not proxies:
        logger.error("No proxy configurations found in config.yaml")
        sys.exit(1)

    logger.info(f"Starting {len(proxies)} proxy server(s)")

    # Create and start threads for each proxy
    threads = []
    for proxy_config in proxies:
        thread = threading.Thread(
            target=run_proxy_server,
            args=(proxy_config, global_settings),
            daemon=True,
            name=proxy_config['name']
        )
        thread.start()
        threads.append(thread)

    # Keep main thread alive
    try:
        for thread in threads:
            thread.join()
    except KeyboardInterrupt:
        logger.info("Shutting down proxy servers...")
        sys.exit(0)


if __name__ == "__main__":
    main()
