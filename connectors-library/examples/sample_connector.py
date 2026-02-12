import logging
import sys

# Ensure src is in path if running directly from examples/
sys.path.append("../src")

from connectors_library import StdoutConnector, HttpPostConnector, ConnectorError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    # 1. Stdout Connector
    logger.info("Testing StdoutConnector...")
    try:
        StdoutConnector().send({"event": "hello", "source": "example"})
    except ConnectorError as e:
        logger.error("Stdout failed: %s", e)

    # 2. HTTP Post Connector
    logger.info("Testing HttpPostConnector...")
    connector = HttpPostConnector(
        url="https://httpbin.org/post",
        headers={"Authorization": "Bearer secret-token"},
        timeout=5.0
    )

    try:
        connector.send({"event": "webhook-test", "data": [1, 2, 3]})
        logger.info("HTTP send successful!")
    except ConnectorError as e:
        # Expected if internet is down or httpbin is unreachable
        logger.error("HTTP failed: %s", e)


if __name__ == "__main__":
    main()
