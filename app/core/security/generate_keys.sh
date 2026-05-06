#!/usr/bin/env bash

# generate_keys.sh
# This script generates cryptographic key pairs for the security module.
# It creates:
#   - RSA 4096-bit private key and public key
#   - ECDSA (secp384r1) private key and public key
#   - Ed25519 key pair
# Keys are stored in the 'keys' subdirectory.

set -e

# Directory to store keys
KEY_DIR="$(dirname "$0")/keys"
mkdir -p "$KEY_DIR"

# Function to generate RSA keys
generate_rsa() {
  echo "Generating RSA 4096-bit key..."
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out "$KEY_DIR/rsa_private.pem"
  openssl rsa -pubout -in "$KEY_DIR/rsa_private.pem" -out "$KEY_DIR/rsa_public.pem"
  echo "RSA keys saved to $KEY_DIR"
}

# Function to generate ECDSA keys (secp384r1)
generate_ecdsa() {
  echo "Generating ECDSA (secp384r1) key..."
  openssl ecparam -name secp384r1 -genkey -noout -out "$KEY_DIR/ecdsa_private.pem"
  openssl ec -in "$KEY_DIR/ecdsa_private.pem" -pubout -out "$KEY_DIR/ecdsa_public.pem"
  echo "ECDSA keys saved to $KEY_DIR"
}

# Function to generate Ed25519 keys
generate_ed25519() {
  echo "Generating Ed25519 key..."
  openssl genpkey -algorithm Ed25519 -out "$KEY_DIR/ed25519_private.pem"
  openssl pkey -in "$KEY_DIR/ed25519_private.pem" -pubout -out "$KEY_DIR/ed25519_public.pem"
  echo "Ed25519 keys saved to $KEY_DIR"
}

# Run generators
generate_rsa
generate_ecdsa
generate_ed25519

echo "All keys generated successfully."
