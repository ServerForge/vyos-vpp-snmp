# VyOS VPP SNMP Agent

A Python-based SNMP AgentX implementation for VPP (Vector Packet Processing) on VyOS.

## Overview

This SNMP agent exposes VPP interface statistics via a custom **VPP-IF-MIB** under a private enterprise OID. It directly queries VPP's API and stats sockets to gather interface information and statistics and uses the VyOS configuration for interface descriptions.

## Features

- **Direct VPP Integration**: Uses VPP's Python API (vpp-papi) to query interface information
- **VyOS Configuration Integration**: Reads interface descriptions directly from VyOS configuration
- **VPP-IF-MIB**: Custom MIB (`1.3.6.1.4.1.65322.1.1`) exposing VPP-specific interface data:
  - `vppIfDescr` - Interface name (VPP interface name)
  - `vppIfAlias` - Interface alias (from VyOS interface descriptions)
  - `vppIfHCInOctets` / `vppIfHCOutOctets` - 64-bit byte counters
  - `vppIfHCInUcastPkts` / `vppIfHCOutUcastPkts` - 64-bit packet counters
  - `vppIfOperStatus` / `vppIfAdminStatus` - Interface states
  - `vppIfPuntPackets` - Per-interface punt counters
  - `vppPuntTable` - Global punt reason counters from VPP error nodes
- **Automatic Interface Discovery**: Dynamically discovers and refreshes VPP interfaces and their properties
- **Real-time Statistics**: Polls VPP stats at configurable intervals, summing across all worker threads
- **Dynamic Description Updates**: Automatically refreshes interface descriptions from VyOS configuration
- **VPP Reload Resilience**: Detects VPP restarts, reconnects, and rediscovers interfaces automatically

## Requirements

VyOS 1.5+ or 2026.02+

## Building

### From Source

```bash
# Clone the repository
git clone https://github.com/ServerForge/vyos-vpp-snmp
cd vyos-vpp-snmp

make pkg-deb
```

## MIB File

The package includes **VPP-IF-MIB** which provides VPP-specific interface statistics under enterprise OID `1.3.6.1.4.1.65322.1.1`. This allows you to query VPP statistics using friendly names like `vppIfHCInOctets` instead of numeric OIDs.

The MIB file is automatically installed to `/usr/share/snmp/mibs/VPP-IF-MIB.txt` when using the Debian package.

See `mibs/README.md` for complete MIB documentation.

## Usage

```bash
# Walk all VPP interface data (32-bit counters)
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfTable

# Walk extended table (64-bit counters)
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfXTable

# Query specific counters
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfHCInOctets
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfHCOutOctets
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfAlias
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfOperStatus

# Query punt statistics
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfPuntPackets
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppPuntTable
```

## Architecture

The agent consists of several key components:

1. **VPP Client** (`vpp_client.py`): Interfaces with VPP API and stats sockets to discover interfaces and collect statistics
2. **VyOS Client** (`vyos_client.py`): Reads interface descriptions from VyOS configuration system
3. **AgentX Handler** (`agentx_handler.py`): Implements AgentX protocol via pyagentx with VPP interface table Updaters
4. **Main Daemon** (`main.py`): Orchestrates all components and manages periodic updates

### How It Works

1. **Startup**: Connects to VPP API and stats sockets, discovers all VPP interfaces
2. **VyOS Integration**: Queries VyOS configuration for interface descriptions (e.g., "Switch 1")
3. **Mapping**: Maps VyOS descriptions to VPP interfaces by interface name (eth0, eth1, tap4096, etc.)
4. **SNMP Registration**: Registers VPP-IF-MIB handlers with snmpd via AgentX protocol
5. **Polling**: Periodically refreshes interface list, flags, statistics from VPP, and descriptions from VyOS
6. **SNMP Queries**: Responds to SNMP requests with current VPP statistics and VyOS descriptions

## Vendored Libraries

This package includes a vendored copy of PyAgentX3 to simplify
installation and ensure compatibility. PyAgentX3 is licensed under
the BSD 2-Clause License. See `vpp_snmp_agent/vendor/pyagentx/LICENSE.txt`
for details.

- **PyAgentX3**: https://github.com/rprinz08/PyAgentX3
- **License**: BSD 2-Clause
- **Version**: 0.1.4

## License

LGPL 3.0

## Related Links

- [VyOS Ticket T7478](https://vyos.dev/T7478)
- [VPP Documentation](https://fd.io/docs/vpp/)
- [Net-SNMP AgentX](http://www.net-snmp.org/docs/README.agentx.html)
