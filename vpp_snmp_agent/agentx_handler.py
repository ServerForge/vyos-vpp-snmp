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

"""AgentX handler for VPP interface statistics using pyagentx"""

import logging
from .vendor.pyagentx import Agent, Updater

from .vpp_client import VPPClient

logger = logging.getLogger(__name__)

VPP_BASE = "1.3.6.1.4.1.65322.1.1"
VPP_IF_TABLE = f"{VPP_BASE}.1"
VPP_IFX_TABLE = f"{VPP_BASE}.2"
VPP_PUNT_TABLE = f"{VPP_BASE}.3"


def get_stat(stat_dict, key, default=0):
    """Helper to extract int from StatsTuple"""
    val = stat_dict.get(key, default)
    if hasattr(val, '__getitem__') and not isinstance(
            val, (str, bytes)):
        try:
            return int(val[0]) if len(val) > 0 else default
        except (TypeError, ValueError, IndexError):
            return default
    return int(val) if val is not None else default


_vpp_client = None


class VPPInterfaceTableUpdater(Updater):
    """Updater for VPP interface table (vppIfTable)"""

    def update(self):
        """Update interface table OIDs"""
        interfaces = _vpp_client.get_all_interfaces()
        stats = _vpp_client.get_interface_stats()

        for iface in interfaces:
            idx = str(iface.sw_if_index)
            stat = stats.get(iface.sw_if_index, {})

            self.set_INTEGER(f"1.1.{idx}", iface.sw_if_index)
            self.set_OCTETSTRING(f"1.2.{idx}", iface.name)
            self.set_INTEGER(f"1.3.{idx}", 6)
            self.set_INTEGER(f"1.4.{idx}", iface.mtu)
            self.set_GAUGE32(f"1.5.{idx}", min(iface.speed, 4294967295) if iface.speed else 0)
            self.set_OCTETSTRING(f"1.6.{idx}", iface.mac)
            self.set_INTEGER(f"1.7.{idx}", 1 if iface.admin_up else 2)
            self.set_INTEGER(f"1.8.{idx}", 1 if iface.link_up else 2)
            self.set_TIMETICKS(f"1.9.{idx}", 0)

            rx_bytes = get_stat(stat, 'rx_bytes')
            rx_packets = get_stat(stat, 'rx_packets')
            rx_drops = get_stat(stat, 'rx_drops')
            rx_errors = get_stat(stat, 'rx_errors')
            tx_bytes = get_stat(stat, 'tx_bytes')
            tx_packets = get_stat(stat, 'tx_packets')
            tx_drops = get_stat(stat, 'tx_drops')
            tx_errors = get_stat(stat, 'tx_errors')

            self.set_COUNTER32(f"1.10.{idx}", rx_bytes & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.11.{idx}", rx_packets & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.13.{idx}", rx_drops & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.14.{idx}", rx_errors & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.16.{idx}", tx_bytes & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.17.{idx}", tx_packets & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.19.{idx}", tx_drops & 0xFFFFFFFF)
            self.set_COUNTER32(f"1.20.{idx}", tx_errors & 0xFFFFFFFF)

            punt_packets = get_stat(stat, 'punt_packets')
            self.set_COUNTER64(f"1.21.{idx}", punt_packets)


class VPPInterfaceXTableUpdater(Updater):
    """Updater for VPP extended interface table (vppIfXTable)"""

    def update(self):
        """Update extended interface table OIDs"""
        interfaces = _vpp_client.get_all_interfaces()
        stats = _vpp_client.get_interface_stats()

        for iface in interfaces:
            idx = str(iface.sw_if_index)
            stat = stats.get(iface.sw_if_index, {})

            self.set_OCTETSTRING(f"1.1.{idx}", iface.name)

            rx_bytes = get_stat(stat, 'rx_bytes')
            rx_packets = get_stat(stat, 'rx_packets')
            tx_bytes = get_stat(stat, 'tx_bytes')
            tx_packets = get_stat(stat, 'tx_packets')

            self.set_COUNTER64(f"1.6.{idx}", rx_bytes)
            self.set_COUNTER64(f"1.7.{idx}", rx_packets)
            self.set_COUNTER64(f"1.10.{idx}", tx_bytes)
            self.set_COUNTER64(f"1.11.{idx}", tx_packets)

            high_speed = iface.speed // 1000000 if iface.speed else 0
            self.set_GAUGE32(f"1.15.{idx}", high_speed)

            alias = iface.description if iface.description else iface.name
            self.set_OCTETSTRING(f"1.18.{idx}", alias)

            punt_packets = get_stat(stat, 'punt_packets')
            self.set_COUNTER64(f"1.19.{idx}", punt_packets)


class VPPPuntTableUpdater(Updater):
    """Updater for VPP punt reasons table (vppPuntTable)"""

    def update(self):
        """Update punt reason table OIDs"""
        punt_reasons = _vpp_client.get_punt_reasons()

        for i, (reason, count) in enumerate(
            sorted(punt_reasons.items()), start=1
        ):
            idx = str(i)
            self.set_INTEGER(f"1.1.{idx}", i)
            self.set_OCTETSTRING(f"1.2.{idx}", reason)
            self.set_COUNTER64(f"1.3.{idx}", count)


class VPPAgentXHandler(Agent):
    """AgentX handler that provides VPP interface statistics"""

    def __init__(self, vpp_client: VPPClient):
        super().__init__()
        global _vpp_client
        _vpp_client = vpp_client

    def setup(self):
        """Called by pyagentx to register OIDs"""
        self.register(
            VPP_IF_TABLE, VPPInterfaceTableUpdater
        )
        self.register(
            VPP_IFX_TABLE, VPPInterfaceXTableUpdater
        )
        self.register(
            VPP_PUNT_TABLE, VPPPuntTableUpdater
        )
