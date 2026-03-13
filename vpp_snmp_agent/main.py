#!/usr/bin/env python3
#
# Copyright (C) 2024 VyOS maintainers and contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License version 3
# as published by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

import logging
import signal
import sys
import time
import threading
from typing import Optional

from .config import Config
from .vpp_client import VPPClient
from .agentx_handler import VPPAgentXHandler
from .vyos_client import VyOSClient

logger = logging.getLogger(__name__)


class VPPSNMPDaemon:
    def __init__(self, config: Config):
        self.config = config
        self.vpp_client: Optional[VPPClient] = None
        self.vyos_client: Optional[VyOSClient] = None
        self.snmp_agent: Optional[VPPAgentXHandler] = None
        self.running = False
        self._stopped = False

    def setup_logging(self):
        log_format = '%(asctime)s - %(name)s - %(levelname)s - '
        log_format += '%(message)s'

        handlers = []

        if self.config.log_file:
            handlers.append(logging.FileHandler(self.config.log_file))
        else:
            handlers.append(logging.StreamHandler(sys.stdout))

        logging.basicConfig(
            level=getattr(logging, self.config.log_level.upper()),
            format=log_format,
            handlers=handlers
        )

    def start(self):
        self.setup_logging()

        logger.info("Starting VPP SNMP Agent")
        logger.info(
            f"VPP API socket: {self.config.vpp_api_socket}"
        )
        logger.info(
            f"VPP stats socket: {self.config.vpp_stats_socket}"
        )
        logger.info(
            f"AgentX socket: {self.config.agentx_socket}"
        )
        logger.info(
            f"Stats interval: {self.config.stats_interval}s"
        )

        self.vpp_client = VPPClient(
            api_socket=self.config.vpp_api_socket,
            stats_socket=self.config.vpp_stats_socket
        )

        retry_delay = 5
        attempt = 0
        while True:
            attempt += 1
            if self.vpp_client.connect():
                logger.info(
                    f"Connected to VPP successfully "
                    f"(attempt {attempt})"
                )
                break
            logger.warning(
                f"Failed to connect to VPP (attempt {attempt}), "
                f"retrying in {retry_delay}s..."
            )
            time.sleep(retry_delay)

        logger.info("Discovering VPP interfaces...")
        interfaces = self.vpp_client.discover_interfaces()
        logger.info(f"Found {len(interfaces)} interfaces:")
        for iface in interfaces.values():
            logger.info(
                f"  - {iface.name} "
                f"(sw_if_index={iface.sw_if_index}, "
                f"tag='{iface.tag}')"
            )

        self.vyos_client = VyOSClient()
        if self.vyos_client.connect():
            logger.info(
                "Loading interface descriptions from VyOS..."
            )
            descriptions = (
                self.vyos_client.get_interface_descriptions()
            )
            self.vpp_client.update_interface_descriptions(
                descriptions
            )
            logger.info(
                f"Updated {len(descriptions)} interface "
                f"descriptions from VyOS"
            )
            for iface in interfaces.values():
                if iface.description:
                    logger.info(
                        f"  - {iface.name}: '{iface.description}'"
                    )
        else:
            logger.warning(
                "VyOS config not available - interface aliases "
                "will use VPP tags or interface names"
            )

        try:
            logger.info("Starting SNMP AgentX...")
            self.snmp_agent = VPPAgentXHandler(
                vpp_client=self.vpp_client
            )
            agentx_thread = threading.Thread(
                target=self.snmp_agent.start,
                daemon=True
            )
            agentx_thread.start()
            logger.info("SNMP AgentX started successfully")
        except Exception as e:
            logger.error(f"Failed to start SNMP agent: {e}")
            self.vpp_client.disconnect()
            sys.exit(1)

        self.running = True

        logger.info("VPP SNMP Agent started successfully")

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self._stats_update_loop()

        self.stop()

    def _stats_update_loop(self):
        logger.info(
            f"Starting stats update loop "
            f"(interval: {self.config.stats_interval}s)"
        )
        refresh_counter = 0

        while self.running:
            if not self.vpp_client.is_connected():
                logger.warning(
                    "VPP connection lost, attempting to reconnect..."
                )
                self.vpp_client.disconnect()

                retry_delay = 5
                while self.running:
                    if self.vpp_client.connect():
                        logger.info(
                            "Reconnected to VPP, waiting for "
                            "interfaces to initialize..."
                        )
                        time.sleep(10)

                        interfaces = self.vpp_client.discover_interfaces()
                        logger.info(
                            f"Rediscovered {len(interfaces)} interfaces"
                        )

                        if self.vyos_client:
                            try:
                                descriptions = (
                                    self.vyos_client.get_interface_descriptions()
                                )
                                self.vpp_client.update_interface_descriptions(
                                    descriptions
                                )
                                logger.info(
                                    f"Updated {len(descriptions)} interface "
                                    f"descriptions from VyOS"
                                )
                            except Exception as e:
                                logger.error(
                                    f"Error updating descriptions: {e}"
                                )
                        break
                    logger.warning(
                        f"Reconnection failed, retrying in {retry_delay}s..."
                    )
                    time.sleep(retry_delay)

                refresh_counter = 0
                continue

            self.vpp_client.refresh_interfaces()
            refresh_counter += 1

            if refresh_counter >= 6 and self.vyos_client:
                try:
                    descriptions = self.vyos_client.refresh()
                    self.vpp_client.update_interface_descriptions(
                        descriptions
                    )
                    logger.info(
                        f"Refreshed {len(descriptions)} interface "
                        f"descriptions from VyOS"
                    )
                except Exception as e:
                    logger.error(
                        f"Error refreshing VyOS descriptions: {e}"
                    )
                refresh_counter = 0

            time.sleep(self.config.stats_interval)

    def _signal_handler(self, signum, frame):
        logger.info(
            f"Received signal {signum}, shutting down..."
        )
        self.running = False

    def stop(self):
        if self._stopped:
            return
        self._stopped = True

        logger.info("Stopping VPP SNMP Agent")
        self.running = False

        if self.snmp_agent:
            self.snmp_agent.stop()

        if self.vpp_client:
            self.vpp_client.disconnect()

        logger.info("VPP SNMP Agent stopped")


def main():
    parser = Config.create_parser()
    args = parser.parse_args()

    config = Config()

    config.load_from_file(args.config)

    config.load_from_env()

    config.load_from_args(args)

    daemon = VPPSNMPDaemon(config)

    try:
        daemon.start()
    except KeyboardInterrupt:
        daemon.stop()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    sys.exit(0)


if __name__ == '__main__':
    main()
