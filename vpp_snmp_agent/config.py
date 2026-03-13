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

import os
import yaml
import argparse
from typing import Dict, Any


class Config:
    def __init__(self):
        self.vpp_api_socket = "/run/vpp/api.sock"
        self.vpp_stats_socket = "/run/vpp/stats.sock"
        self.agentx_socket = "/var/agentx/master"
        self.stats_interval = 10
        self.log_level = "INFO"
        self.log_file = None

    def load_from_file(self, config_file: str):
        if not os.path.exists(config_file):
            return

        try:
            with open(config_file, 'r') as f:
                config_data = yaml.safe_load(f)

            if not config_data:
                return

            if 'vpp' in config_data:
                vpp_config = config_data['vpp']
                self.vpp_api_socket = vpp_config.get(
                    'api_socket', self.vpp_api_socket
                )
                self.vpp_stats_socket = vpp_config.get(
                    'stats_socket', self.vpp_stats_socket
                )

            if 'agentx' in config_data:
                agentx_config = config_data['agentx']
                self.agentx_socket = agentx_config.get(
                    'socket', self.agentx_socket
                )

            if 'polling' in config_data:
                polling_config = config_data['polling']
                self.stats_interval = polling_config.get(
                    'stats_interval', self.stats_interval
                )

            if 'logging' in config_data:
                logging_config = config_data['logging']
                self.log_level = logging_config.get(
                    'level', self.log_level
                )
                self.log_file = logging_config.get(
                    'file', self.log_file
                )

        except Exception as e:
            msg = f"Warning: Failed to load config file "
            msg += f"{config_file}: {e}"
            print(msg)

    def load_from_env(self):
        self.vpp_api_socket = os.getenv(
            'VPP_API_SOCKET', self.vpp_api_socket
        )
        self.vpp_stats_socket = os.getenv(
            'VPP_STATS_SOCKET', self.vpp_stats_socket
        )
        self.agentx_socket = os.getenv(
            'AGENTX_SOCKET', self.agentx_socket
        )

        if os.getenv('STATS_INTERVAL'):
            try:
                self.stats_interval = int(os.getenv('STATS_INTERVAL'))
            except ValueError:
                pass

        self.log_level = os.getenv('LOG_LEVEL', self.log_level)
        self.log_file = os.getenv('LOG_FILE', self.log_file)

    def load_from_args(self, args: argparse.Namespace):
        if args.vpp_api:
            self.vpp_api_socket = args.vpp_api
        if args.vpp_stats:
            self.vpp_stats_socket = args.vpp_stats
        if args.agentx_socket:
            self.agentx_socket = args.agentx_socket
        if args.stats_interval:
            self.stats_interval = args.stats_interval
        if args.debug:
            self.log_level = "DEBUG"
        if args.log_file:
            self.log_file = args.log_file

    @staticmethod
    def create_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            description='VPP SNMP AgentX for VyOS',
            formatter_class=argparse.RawDescriptionHelpFormatter
        )

        parser.add_argument(
            '--config', '-c',
            type=str,
            default='/etc/vpp-snmp-agent/config.yaml',
            help='Configuration file path '
                 '(default: /etc/vpp-snmp-agent/config.yaml)'
        )

        parser.add_argument(
            '--vpp-api',
            type=str,
            help='VPP API socket path '
                 '(default: /run/vpp/api.sock)'
        )

        parser.add_argument(
            '--vpp-stats',
            type=str,
            help='VPP stats socket path '
                 '(default: /run/vpp/stats.sock)'
        )

        parser.add_argument(
            '--agentx-socket',
            type=str,
            help='AgentX socket path '
                 '(default: /var/agentx/master)'
        )

        parser.add_argument(
            '--stats-interval',
            type=int,
            help='Stats polling interval in seconds '
                 '(default: 10)'
        )

        parser.add_argument(
            '--debug',
            action='store_true',
            help='Enable debug logging'
        )

        parser.add_argument(
            '--log-file',
            type=str,
            help='Log file path (default: stdout)'
        )

        return parser
