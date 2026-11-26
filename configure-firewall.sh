#!/usr/bin/env bash
set -euo pipefail

# Network firewall for the dedicated Lab 10 VM. Vagrant SSH stays reachable
# only from its NAT gateway; the catalog is reachable only from the host.
if [[ "${EUID}" -ne 0 ]]; then
  echo "Run as root." >&2
  exit 2
fi

export DEBIAN_FRONTEND=noninteractive
apt-get install -y ufw

ssh_gateway="$(ip -4 route show default | awk 'NR == 1 {print $3}')"
if [[ -z "$ssh_gateway" ]]; then
  echo "Could not identify Vagrant's SSH gateway; firewall left unchanged." >&2
  exit 1
fi

ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow from "$ssh_gateway" to any port 22 proto tcp comment 'Vagrant SSH only'
ufw allow from 192.168.56.1 to any port 8080 proto tcp comment 'Study Catalog from host only'
ufw logging on
ufw --force enable
ufw status verbose
