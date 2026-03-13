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
import threading
from typing import Dict, List, Optional
from vpp_papi import VPPApiClient
from vpp_papi.vpp_stats import VPPStats

logger = logging.getLogger(__name__)


class VPPInterface:
    def __init__(self, sw_if_index: int, name: str,
                 mac: str = "", mtu: int = 0):
        self.sw_if_index = sw_if_index
        self.name = name
        self.mac = mac
        self.mtu = mtu
        self.admin_up = False
        self.link_up = False
        self.tag = ""
        self.description = ""
        self.speed = 0
        self.duplex = 0

    def __repr__(self):
        return (
            f"VPPInterface(sw_if_index={self.sw_if_index}, "
            f"name={self.name}, description={self.description})"
        )


class VPPClient:
    def __init__(self,
                 api_socket: str = "/run/vpp/api.sock",
                 stats_socket: str = "/run/vpp/stats.sock"):
        self.api_socket = api_socket
        self.stats_socket = stats_socket
        self.vpp_api = None
        self.vpp_stats = None
        self.interfaces: Dict[int, VPPInterface] = {}
        self._lock = threading.Lock()
        self._punt_keys: List[str] = []
        self._punt_keys_discovered = False

    def connect(self) -> bool:
        try:
            logger.info(
                f"Connecting to VPP API at {self.api_socket}"
            )
            self.vpp_api = VPPApiClient(
                apidir='/usr/share/vpp/api',
                server_address=self.api_socket
            )
            ret = self.vpp_api.connect(
                "vpp-snmp-agent",
                chroot_prefix=None,
                do_async=False
            )
            if ret != 0:
                logger.error(
                    f"VPP API connect returned error code: {ret}"
                )
                return False

            logger.info(
                f"Connecting to VPP stats at {self.stats_socket}"
            )
            self.vpp_stats = VPPStats(self.stats_socket)

            logger.info("Successfully connected to VPP")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to VPP: {e}")
            return False

    def disconnect(self):
        try:
            if self.vpp_api:
                self.vpp_api.disconnect()
                self.vpp_api = None
                logger.info("Disconnected from VPP API")
        except Exception as e:
            logger.error(f"Error disconnecting from VPP: {e}")

        try:
            if self.vpp_stats:
                self.vpp_stats.disconnect()
                self.vpp_stats = None
                logger.info("Disconnected from VPP stats")
        except Exception as e:
            logger.debug(f"Error disconnecting VPP stats: {e}")

        self._punt_keys = []
        self._punt_keys_discovered = False

    def is_connected(self) -> bool:
        if not self.vpp_api or not self.vpp_stats:
            return False
        try:
            self.vpp_api.api.show_version()
            return True
        except Exception as e:
            logger.debug(f"VPP connection check failed: {e}")
            return False

    def discover_interfaces(self) -> Dict[int, VPPInterface]:
        if not self.vpp_api:
            logger.error("VPP API not connected")
            return {}

        try:
            interfaces = {}

            dump = self.vpp_api.api.sw_interface_dump(
                sw_if_index=0xFFFFFFFF,
                name_filter_valid=False,
                name_filter=""
            )

            for iface in dump:
                sw_if_index = iface.sw_if_index
                name = iface.interface_name

                try:
                    mac = str(iface.l2_address)
                except Exception:
                    mac = ""

                vpp_iface = VPPInterface(
                    sw_if_index=sw_if_index,
                    name=name,
                    mac=mac,
                    mtu=iface.mtu[0] if iface.mtu else 0
                )

                vpp_iface.admin_up = bool(iface.flags & 1)
                vpp_iface.link_up = bool(iface.flags & 2)
                vpp_iface.speed = getattr(iface, 'link_speed', 0) * 1000
                vpp_iface.duplex = getattr(iface, 'link_duplex', 0)

                interfaces[sw_if_index] = vpp_iface

            try:
                if hasattr(self.vpp_api.api, 'sw_interface_tag_dump'):
                    tag_dump = self.vpp_api.api.sw_interface_tag_dump()
                    for tag_entry in tag_dump:
                        sw_if_index = tag_entry.sw_if_index
                        if sw_if_index in interfaces:
                            interfaces[sw_if_index].tag = tag_entry.tag
            except Exception as e:
                logger.debug(f"Could not retrieve interface tags: {e}")

            with self._lock:
                self.interfaces = interfaces
            logger.info(f"Discovered {len(interfaces)} VPP interfaces")

            return interfaces

        except Exception as e:
            logger.error(f"Failed to discover interfaces: {e}")
            return {}

    def refresh_interfaces(self):
        """Re-poll VPP for current interface list and flags."""
        if not self.vpp_api:
            return

        try:
            dump = self.vpp_api.api.sw_interface_dump(
                sw_if_index=0xFFFFFFFF,
                name_filter_valid=False,
                name_filter=""
            )

            with self._lock:
                current = {}
                for iface in dump:
                    sw_if_index = iface.sw_if_index
                    name = iface.interface_name

                    if sw_if_index in self.interfaces:
                        existing = self.interfaces[sw_if_index]
                        existing.admin_up = bool(iface.flags & 1)
                        existing.link_up = bool(iface.flags & 2)
                        existing.mtu = iface.mtu[0] if iface.mtu else existing.mtu
                        existing.speed = getattr(iface, 'link_speed', 0) * 1000
                        existing.duplex = getattr(iface, 'link_duplex', 0)
                        current[sw_if_index] = existing
                    else:
                        try:
                            mac = str(iface.l2_address)
                        except Exception:
                            mac = ""
                        new_iface = VPPInterface(
                            sw_if_index=sw_if_index,
                            name=name,
                            mac=mac,
                            mtu=iface.mtu[0] if iface.mtu else 0
                        )
                        new_iface.admin_up = bool(iface.flags & 1)
                        new_iface.link_up = bool(iface.flags & 2)
                        new_iface.speed = getattr(iface, 'link_speed', 0) * 1000
                        new_iface.duplex = getattr(iface, 'link_duplex', 0)
                        current[sw_if_index] = new_iface
                        logger.info(
                            f"New interface discovered: {name} "
                            f"(sw_if_index={sw_if_index})"
                        )

                removed = set(self.interfaces.keys()) - set(current.keys())
                for idx in removed:
                    logger.info(
                        f"Interface removed: "
                        f"{self.interfaces[idx].name} "
                        f"(sw_if_index={idx})"
                    )

                self.interfaces = current

        except Exception as e:
            logger.debug(f"Error refreshing interfaces: {e}")

    def get_interface_stats(self) -> Dict[int, Dict[str, int]]:
        if not self.vpp_stats:
            logger.error("VPP stats not connected")
            return {}

        try:
            stats = {}

            if_names = self.vpp_stats['/if/names']
            rx_data = self.vpp_stats['/if/rx']
            tx_data = self.vpp_stats['/if/tx']

            try:
                punt_data = self.vpp_stats['/if/punt']
            except KeyError:
                punt_data = None

            with self._lock:
                name_to_index = {
                    iface.name: iface_idx
                    for iface_idx, iface in self.interfaces.items()
                }

            for idx, name in enumerate(if_names):
                if not name:
                    continue

                sw_if_index = name_to_index.get(name)

                if sw_if_index is None:
                    continue

                iface_stats = {
                    'rx_packets': 0,
                    'rx_bytes': 0,
                    'rx_errors': 0,
                    'rx_drops': 0,
                    'tx_packets': 0,
                    'tx_bytes': 0,
                    'tx_errors': 0,
                    'tx_drops': 0,
                    'punt_packets': 0,
                }

                try:
                    rx = rx_data[:, idx]
                    iface_stats['rx_packets'] = rx.sum_packets()
                    iface_stats['rx_bytes'] = rx.sum_octets()
                except (IndexError, AttributeError):
                    pass

                try:
                    tx = tx_data[:, idx]
                    iface_stats['tx_packets'] = tx.sum_packets()
                    iface_stats['tx_bytes'] = tx.sum_octets()
                except (IndexError, AttributeError):
                    pass

                if punt_data is not None:
                    try:
                        punt = punt_data[:, idx]
                        iface_stats['punt_packets'] = punt.sum()
                    except (IndexError, AttributeError):
                        pass

                stats[sw_if_index] = iface_stats

            return stats

        except Exception as e:
            logger.error(f"Failed to get interface stats: {e}")
            return {}

    _PUNT_NODE_PREFIXES = (
        '/err/arp-reply',
        '/err/arp-input',
        '/err/ip4-local',
        '/err/ip6-local',
        '/err/punt-dispatch',
    )

    def _discover_punt_keys(self):
        """Discover punt-related /err/ stat paths (cached)."""
        try:
            all_keys = self.vpp_stats.ls('')
            self._punt_keys = [
                k for k in all_keys
                if k.startswith('/err/') and (
                    'punt' in k.lower()
                    or any(
                        k.startswith(p) for p in self._PUNT_NODE_PREFIXES
                    )
                )
            ]
            self._punt_keys_discovered = True
            logger.info(
                f"Discovered {len(self._punt_keys)} punt error paths"
            )
        except Exception as e:
            logger.debug(f"Error discovering punt keys: {e}")
            self._punt_keys = []

    def get_punt_reasons(self) -> Dict[str, int]:
        """Get global punt counters from /err/ paths containing 'punt'."""
        if not self.vpp_stats:
            return {}

        if not self._punt_keys_discovered:
            self._discover_punt_keys()

        if not self._punt_keys:
            return {}

        try:
            result = {}
            data = self.vpp_stats.dump(self._punt_keys)
            for path, values in data.items():
                try:
                    total = sum(values)
                    parts = path.split('/')
                    node = parts[2]
                    reason = parts[3] if len(parts) > 3 else 'unknown'
                    label = f"{node}/{reason}"
                    result[label] = total
                except (TypeError, IndexError):
                    pass

            return result
        except Exception as e:
            logger.debug(f"Error getting punt reasons: {e}")
            return {}

    def get_interface_by_index(
            self, sw_if_index: int) -> Optional[VPPInterface]:
        with self._lock:
            return self.interfaces.get(sw_if_index)

    def get_all_interfaces(self) -> List[VPPInterface]:
        with self._lock:
            return list(self.interfaces.values())

    def update_interface_descriptions(
            self, descriptions: Dict[str, str]):
        updated_count = 0
        with self._lock:
            for sw_if_index, iface in self.interfaces.items():
                if iface.name in descriptions:
                    old_desc = iface.description
                    iface.description = descriptions[iface.name]
                    if old_desc != iface.description:
                        logger.info(
                            f"Updated description for {iface.name}: "
                            f"'{old_desc}' -> '{iface.description}'"
                        )
                        updated_count += 1
                else:
                    iface.description = (
                        iface.tag if iface.tag else ""
                    )
        if updated_count > 0:
            logger.info(
                f"Updated {updated_count} interface descriptions"
            )
