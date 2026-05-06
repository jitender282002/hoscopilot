#!/bin/sh
set -e

# Ensure required directories exist with correct permissions
mkdir -p /var/tempo/wal /var/tempo/blocks
chown -R 10001:10001 /var/tempo
chmod -R 750 /var/tempo

# Wait for volume to be ready (useful for some storage backends)
if [ "$1" = "tempo" ]; then
    if [ ! -d "/var/tempo" ]; then
        echo "Error: /var/tempo directory not mounted"
        exit 1
    fi
fi

# Execute the Tempo command
exec "$@"
