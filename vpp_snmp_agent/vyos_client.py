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
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class VyOSClient:
    def __init__(self):
        self.interface_descriptions: Dict[str, str] = {}
        self.config = None

    def connect(self) -> bool:
        try:
            from vyos.config import Config
            self.config = Config()
            logger.info("Pulled VyOS configuration")
            return True
        except ImportError:
            logger.warning(
                "VyOS config module not available - "
                "running outside VyOS environment"
            )
            return False
        except Exception as e:
            logger.error(f"Failed to fetch VyOS config: {e}")
            return False

    def get_interface_descriptions(self) -> Dict[str, str]:
        if not self.config:
            logger.debug(
                "VyOS config not available, "
                "returning empty descriptions"
            )
            return {}

        try:
            descriptions = {}

            if self.config.exists(['interfaces']):
                for if_type in self.config.list_nodes(['interfaces']):
                    if self.config.exists(['interfaces', if_type]):
                        for if_name in self.config.list_nodes(
                                ['interfaces', if_type]):
                            desc_path = [
                                'interfaces', if_type,
                                if_name, 'description'
                            ]
                            if self.config.exists(desc_path):
                                description = (
                                    self.config.return_value(desc_path)
                                )
                                if description:
                                    descriptions[if_name] = description
                                    logger.debug(
                                        f"Found description for "
                                        f"{if_name}: {description}"
                                    )

            self.interface_descriptions = descriptions
            logger.info(
                f"Retrieved descriptions for {len(descriptions)} "
                f"interfaces from VyOS"
            )
            return descriptions

        except Exception as e:
            logger.error(
                f"Failed to get interface descriptions "
                f"from VyOS: {e}"
            )
            return {}

    def get_interface_description(
            self, interface_name: str) -> Optional[str]:
        return self.interface_descriptions.get(
            interface_name
        )

    def refresh(self) -> Dict[str, str]:
        if self.config:
            try:
                from vyos.config import Config
                self.config = Config()
                return self.get_interface_descriptions()
            except Exception as e:
                logger.error(f"Failed to refresh VyOS config: {e}")
        return {}
