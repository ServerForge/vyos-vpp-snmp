# Vendored PyAgentX3

This directory contains a vendored copy of PyAgentX3 (version 0.1.4) to simplify
installation on VyOS systems where pyagentx3 is not available by default.

## Original Source

- **Project**: PyAgentX3
- **Repository**: https://github.com/rprinz08/PyAgentX3
- **License**: BSD 2-Clause License (see LICENSE.txt)
- **Authors**: 
  - Rayed A Alrashed (original pyagentx)
  - Richard Prinz (pyagentx3 port)

## Modifications

The following modifications were made to vendor this library:

1. Changed all `import pyagentx3` to relative imports (`from . import pyagentx3`)
2. Changed all `from pyagentx3.X` to relative imports (`from .X`)

## Why Vendored?

PyAgentX3 is not included with VyOS by default. By vendoring it, users only need
to install the vpp-snmp-agent package without additional dependencies, making
firmware upgrades simpler.
