"""
Proxy handler for forwarding HTTP requests to backend APIs
"""
import logging
from typing import Dict, List, Optional
from fastapi import Request, Response, HTTPException
from fastapi.responses import StreamingResponse
import httpx

logger = logging.getLogger(__name__)


class ProxyHandler:
    """Handles proxying requests to backend API"""

    def __init__(self, target_url: str, timeout: int = 30):
        """
        Initialize proxy handler

        Args:
            target_url: Base URL of the target backend API
            timeout: Request timeout in seconds
        """
        self.target_url = target_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=True
        )

    async def forward_request(
        self,
        request: Request,
        path: str
    ) -> Response:
        """
        Forward incoming request to backend API

        Args:
            request: Incoming FastAPI request
            path: Request path to forward

        Returns:
            Response from backend API
        """
        # Build target URL
        target = f"{self.target_url}{path}"

        # Get query parameters
        query_params = dict(request.query_params)

        # Get headers (exclude host header)
        headers = dict(request.headers)
        headers.pop('host', None)

        # Get request body
        body = await request.body()

        logger.info(f"Proxying {request.method} {path} -> {target}")

        try:
            # Forward request to backend
            response = await self.client.request(
                method=request.method,
                url=target,
                params=query_params,
                headers=headers,
                content=body
            )

            # Prepare response headers
            response_headers = dict(response.headers)
            # Remove headers that shouldn't be forwarded
            for header in ['content-encoding', 'content-length', 'transfer-encoding', 'connection']:
                response_headers.pop(header, None)

            logger.info(f"Backend response: {response.status_code}")

            # Return response
            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=response_headers,
                media_type=response.headers.get('content-type')
            )

        except httpx.TimeoutException:
            logger.error(f"Timeout forwarding request to {target}")
            raise HTTPException(status_code=504, detail="Gateway timeout")
        except httpx.RequestError as e:
            logger.error(f"Error forwarding request to {target}: {str(e)}")
            raise HTTPException(status_code=502, detail="Bad gateway")
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            raise HTTPException(status_code=500, detail="Internal server error")

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
