# VPP-IF-MIB

This directory contains the SNMP MIB definition for the VPP SNMP Agent.

## MIB File

**VPP-IF-MIB.txt** - SNMP MIB module for VPP interface statistics

## Installation

To use the MIB file with SNMP tools, you need to install it in your MIB directory:

### On VyOS/Debian/Ubuntu:

```bash
sudo cp VPP-IF-MIB.txt /usr/share/snmp/mibs/
```

Or set the MIBS environment variable:

```bash
export MIBS=+VPP-IF-MIB
```

### Using with snmpwalk/snmpget

Once installed, you can reference OIDs by name:

```bash
# Walk the entire VPP interface table
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfTable

# Walk the VPP extended interface table (64-bit counters)
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfXTable

# Get specific interface statistics
snmpget -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfHCInOctets.1
snmpget -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfHCOutOctets.1

# Get interface description/alias
snmpget -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfAlias.1
```

## MIB Structure

The MIB mirrors the standard IF-MIB structure with VPP-specific naming:

### vppIfTable (OID: 1.3.6.1.4.1.65322.1.1.1)

32-bit counters and interface information:

- **vppIfIndex** - Interface index (sw_if_index)
- **vppIfDescr** - Interface name
- **vppIfType** - Interface type
- **vppIfMtu** - MTU size
- **vppIfSpeed** - Interface speed
- **vppIfPhysAddress** - MAC address
- **vppIfAdminStatus** - Administrative status (up/down)
- **vppIfOperStatus** - Operational status (up/down)
- **vppIfLastChange** - Last state change time
- **vppIfInOctets** - Received bytes (32-bit)
- **vppIfInUcastPkts** - Received packets (32-bit)
- **vppIfInDiscards** - Received drops (32-bit)
- **vppIfInErrors** - Receive errors (32-bit)
- **vppIfOutOctets** - Transmitted bytes (32-bit)
- **vppIfOutUcastPkts** - Transmitted packets (32-bit)
- **vppIfOutDiscards** - Transmit drops (32-bit)
- **vppIfOutErrors** - Transmit errors (32-bit)
- **vppIfPuntPackets** - Packets punted to slow-path (64-bit)

### vppIfXTable (OID: 1.3.6.1.4.1.65322.1.1.2)

64-bit high-capacity counters:

- **vppIfName** - Interface name
- **vppIfHCInOctets** - Received bytes (64-bit)
- **vppIfHCInUcastPkts** - Received packets (64-bit)
- **vppIfHCOutOctets** - Transmitted bytes (64-bit)
- **vppIfHCOutUcastPkts** - Transmitted packets (64-bit)
- **vppIfAlias** - Interface description from VyOS config
- **vppIfHCPuntPackets** - Packets punted to slow-path (64-bit)

### vppPuntTable (OID: 1.3.6.1.4.1.65322.1.1.3)

Global punt reason counters from VPP error nodes:

- **vppPuntIndex** - Unique index for each punt reason
- **vppPuntReason** - Punt reason string (e.g. `ip4-local/punt`, `arp-input/gratuitous ARP`)
- **vppPuntPackets** - Total packets for this reason across all worker threads

## OID Mapping

The VPP-IF-MIB uses enterprise OID **1.3.6.1.4.1.65322.1.1**:

- Standard IF-MIB: `1.3.6.1.2.1.2` and `1.3.6.1.2.1.31`
- VPP-IF-MIB: `1.3.6.1.4.1.65322.1.1`

This allows both MIBs to coexist without conflicts.

## Examples

### Compare standard IF-MIB vs VPP-IF-MIB

```bash
# Standard IF-MIB (from net-snmp)
snmpget -m +IF-MIB localhost IF-MIB::ifHCInOctets.1

# VPP-IF-MIB (from VPP agent)
snmpget -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfHCInOctets.1
```

### Monitor interface statistics

```bash
# Watch interface eth0 (sw_if_index=1) traffic
watch -n 1 'snmpget -m +VPP-IF-MIB localhost \
  VPP-IF-MIB::vppIfHCInOctets.1 \
  VPP-IF-MIB::vppIfHCOutOctets.1'
```

### Get all interface aliases

```bash
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfAlias
```

### Query punt statistics

```bash
# Per-interface punt packets
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppIfPuntPackets

# Global punt reasons
snmpwalk -m +VPP-IF-MIB localhost VPP-IF-MIB::vppPuntTable
```
