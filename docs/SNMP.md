# VPP SNMP Integration

This package provides SNMP access to VPP dataplane interface statistics on VyOS.

## Overview

VPP interfaces are exposed via a custom enterprise OID under the VyOS enterprise number (65322). This allows VPP interface data to coexist with standard kernel interface data in IF-MIB.

## OID Structure

### VyOS Enterprise Base
- **Base OID**: `.1.3.6.1.4.1.65322`
- **VPP Subtree**: `.1.3.6.1.4.1.65322.1` (vpp)
- **VPP Interfaces**: `.1.3.6.1.4.1.65322.1.1` (vppInterfaces)

### VPP Interface Tables

The structure mirrors standard IF-MIB for compatibility:

#### vppIfTable (.1.3.6.1.4.1.65322.1.1.1)
Similar to IF-MIB ifTable:

| OID Suffix | Object | Type | Description |
|------------|--------|------|-------------|
| .1.{idx} | vppIfIndex | INTEGER | Interface index |
| .2.{idx} | vppIfDescr | STRING | Interface name (e.g., "eth0", "local0") |
| .3.{idx} | vppIfType | INTEGER | Interface type (6 = ethernetCsmacd) |
| .4.{idx} | vppIfMtu | INTEGER | MTU in bytes |
| .5.{idx} | vppIfSpeed | GAUGE | Interface speed in bits/sec |
| .6.{idx} | vppIfPhysAddress | STRING | MAC address |
| .7.{idx} | vppIfAdminStatus | INTEGER | Admin status (1=up, 2=down) |
| .8.{idx} | vppIfOperStatus | INTEGER | Operational status (1=up, 2=down) |
| .9.{idx} | vppIfLastChange | TIMETICKS | Time since last state change |
| .10.{idx} | vppIfInOctets | COUNTER32 | Received bytes (32-bit) |
| .11.{idx} | vppIfInUcastPkts | COUNTER32 | Received packets (32-bit) |
| .13.{idx} | vppIfInDiscards | COUNTER32 | Received packets dropped |
| .14.{idx} | vppIfInErrors | COUNTER32 | Received packets with errors |
| .16.{idx} | vppIfOutOctets | COUNTER32 | Transmitted bytes (32-bit) |
| .17.{idx} | vppIfOutUcastPkts | COUNTER32 | Transmitted packets (32-bit) |
| .19.{idx} | vppIfOutDiscards | COUNTER32 | Transmitted packets dropped |
| .20.{idx} | vppIfOutErrors | COUNTER32 | Transmitted packets with errors |

#### vppIfXTable (.1.3.6.1.4.1.65322.1.1.2)
Similar to IF-MIB ifXTable (high-capacity counters):

| OID Suffix | Object | Type | Description |
|------------|--------|------|-------------|
| .1.{idx} | vppIfName | STRING | Interface name |
| .6.{idx} | vppIfHCInOctets | COUNTER64 | Received bytes (64-bit) |
| .7.{idx} | vppIfHCInUcastPkts | COUNTER64 | Received packets (64-bit) |
| .10.{idx} | vppIfHCOutOctets | COUNTER64 | Transmitted bytes (64-bit) |
| .11.{idx} | vppIfHCOutUcastPkts | COUNTER64 | Transmitted packets (64-bit) |
| .18.{idx} | vppIfAlias | STRING | Interface description from VyOS config |

## SNMP Queries

### Query All VPP Interfaces
```bash
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1
```

### Query VPP Interface Names
```bash
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.1.2
```

### Query VPP Interface Aliases (VyOS Descriptions)
```bash
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.2.18
```

### Query VPP Interface Statistics (64-bit counters)
```bash
# Received bytes
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.2.6

# Transmitted bytes
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.2.10
```

### Query Specific Interface
```bash
# Get eth0 (interface index 1) received bytes
snmpget -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.2.6.1
```

## Comparison: Kernel vs VPP Interfaces

### Kernel Interfaces (Standard IF-MIB)
```bash
snmpwalk -v 2c -c public localhost ifDescr
# Shows: lo, eth2, management interfaces, etc.
```

### VPP Interfaces (Custom OID)
```bash
snmpwalk -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.1.2
# Shows: local0, eth0, eth1, tap4096, tap4097, etc.
```

## Integration with VyOS

Interface descriptions configured in VyOS are automatically exposed as `vppIfAlias`:

```vyos
set interfaces ethernet eth0 description 'Transit: ISP1'
```

This description appears in:
```bash
snmpget -v 2c -c public localhost .1.3.6.1.4.1.65322.1.1.2.18.1
# Returns: "Transit: ISP1"
```

## Monitoring Tools

### Cacti / LibreNMS
Add custom SNMP templates using the VPP enterprise OID to graph VPP interface statistics.

### Prometheus
Use SNMP exporter with custom OID mappings to expose VPP metrics.

### Example Grafana Query
```
snmp_vppIfHCInOctets{instance="router.example.com"}
```

## Troubleshooting

### Check if AgentX agent is running
```bash
systemctl status vpp-snmp-agent
```

### View agent logs
```bash
journalctl -u vpp-snmp-agent -f
```

### Restart the agent
```bash
systemctl restart vpp-snmp-agent
```

### Verify AgentX connection
```bash
# Check if AgentX socket exists
ls -la /var/agentx/master

# Check snmpd is listening for AgentX
netstat -an | grep agentx
```
