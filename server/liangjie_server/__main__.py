"""Run the server: python -m liangjie_server"""

import uvicorn

from .config import get_settings
from .main import create_app


def main() -> None:
    settings = get_settings()
    # In the cloud the host's proxy ends HTTPS and passes the real address on.
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port,
                proxy_headers=settings.cloud, forwarded_allow_ips="*" if settings.cloud else None)


if __name__ == "__main__":
    main()
