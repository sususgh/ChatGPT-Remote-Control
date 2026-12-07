"""Run the loopback-only Windows control agent."""
import os

import uvicorn


def main() -> None:
    host = os.environ.get("CHATGPT_RC_HOST", "127.0.0.1")
    port = int(os.environ.get("CHATGPT_RC_PORT", "8765"))
    uvicorn.run(
        "chatgpt_remote_control.agent:app",
        host=host,
        port=port,
        reload=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()
