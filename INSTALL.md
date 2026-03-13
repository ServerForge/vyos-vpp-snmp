# Installation Guide

## Prerequisites

### System Requirements

- VyOS
- VPP (Vector Packet Processing) installed and running

## Installation Methods

### Method 1: From Debian Package (Recommended)

```bash
# Build the package
make pkg-deb

# Install the package
sudo dpkg -i ../vpp-snmp-agent_*.deb

```

### Method 2: From Source with pip

```bash
# Install system dependencies
sudo apt-get install python3-pip python3-vpp-api snmpd vpp

# Install the package (for development/testing only)
# For production, use the Debian package instead
sudo pip3 install -r requirements.txt
sudo python3 setup.py install

# If installing manually, copy systemd service
sudo mkdir -p /etc/vpp-snmp-agent
sudo cp systemd/vpp-snmp-agent.service /lib/systemd/system/
sudo cp systemd/vpp-snmp-agent.default /etc/default/
sudo cp config/config.yaml.example /etc/vpp-snmp-agent/config.yaml

# Create AgentX socket directory
sudo mkdir -p /var/agentx
sudo chmod 770 /var/agentx
sudo chown Debian-snmp:vpp /var/agentx

# Reload systemd
sudo systemctl daemon-reload
```

### Method 3: Development Installation

```bash
# Install in development mode
pip3 install -e .

# Run directly
sudo python3 -m vpp_snmp_agent.main
```

## Post-Installation

### Enable and Start Service

```bash
# Enable service to start on boot
sudo systemctl enable vpp-snmp-agent

# Start the service
sudo systemctl start vpp-snmp-agent

# Check status
sudo systemctl status vpp-snmp-agent
```

## Configuration

### Default Configuration File

Edit `/etc/vpp-snmp-agent/config.yaml`:

```yaml
vpp:
  api_socket: /run/vpp/api.sock
  stats_socket: /run/vpp/stats.sock

agentx:
  socket: /var/agentx/master

polling:
  stats_interval: 10

logging:
  level: INFO
  # Optional: log to file
  # file: /var/log/vpp-snmp-agent.log
```

### Environment Variables

You can also configure via `/etc/default/vpp-snmp-agent`:

```bash
VPP_SNMP_AGENT_ARGS="--vpp-api /run/vpp/api.sock --vpp-stats /run/vpp/stats.sock --stats-interval 10"
```

### Command-Line Options

```bash
vpp-snmp-agent --help

Options:
  --config CONFIG           Configuration file path
  --vpp-api PATH           VPP API socket path
  --vpp-stats PATH         VPP stats socket path
  --agentx-socket PATH     AgentX socket path
  --stats-interval SECONDS Stats polling interval
  --debug                  Enable debug logging
  --log-file PATH          Log file path
```

## Uninstallation

### Debian Package

```bash
# Stop and disable service
sudo systemctl stop vpp-snmp-agent
sudo systemctl disable vpp-snmp-agent

# Remove package
sudo apt-get remove vpp-snmp-agent

# Purge configuration
sudo apt-get purge vpp-snmp-agent
```

### Manual Installation

```bash
# Stop service
sudo systemctl stop vpp-snmp-agent
sudo systemctl disable vpp-snmp-agent

# Remove files
sudo rm /usr/local/bin/vpp-snmp-agent
sudo rm /lib/systemd/system/vpp-snmp-agent.service
sudo rm /etc/default/vpp-snmp-agent
sudo rm -rf /etc/vpp-snmp-agent

# Reload systemd
sudo systemctl daemon-reload
```

## Upgrading

### Debian Package

```bash
# Build new package
make pkg-deb

# Install upgrade
sudo dpkg -i ../vpp-snmp-agent_*.deb

# Restart service
sudo systemctl restart vpp-snmp-agent
```

### From Source

```bash
# Pull latest changes
git pull

# Reinstall
sudo python3 setup.py install

# Restart service
sudo systemctl restart vpp-snmp-agent
```
