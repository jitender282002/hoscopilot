#!/usr/bin/env python3
"""
Decryption Script for Testing Encrypted API Responses

This script allows you to decrypt encrypted API responses from the backend.
Useful for debugging and verifying that encryption is working correctly.

Usage:
    python decrypt_response.py <encrypted_value>
    python decrypt_response.py --file response.json
    python decrypt_response.py --interactive
"""

import os
import sys
import json
import argparse

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.bot.encryption_service import EncryptionService


def decrypt_value(encrypted_value: str, key: str = None) -> str:
    """Decrypt a single encrypted value."""
    if key:
        os.environ['ENCRYPTION_KEY'] = key
    
    try:
        decrypted = EncryptionService.decrypt(encrypted_value)
        return decrypted
    except Exception as e:
        return f"[DECRYPTION FAILED: {str(e)}]"


def decrypt_json_file(filepath: str, key: str = None) -> dict:
    """Decrypt all encrypted fields in a JSON file."""
    if key:
        os.environ['ENCRYPTION_KEY'] = key
    
    with open(filepath, 'r') as f:
        data = json.load(f)
    
    decrypted_data = EncryptionService.decrypt_data(data)
    return decrypted_data


def decrypt_json_string(json_str: str, key: str = None) -> dict:
    """Decrypt all encrypted fields in a JSON string."""
    if key:
        os.environ['ENCRYPTION_KEY'] = key
    
    data = json.loads(json_str)
    decrypted_data = EncryptionService.decrypt_data(data)
    return decrypted_data


def interactive_mode(key: str = None):
    """Interactive mode for decrypting values."""
    if key:
        os.environ['ENCRYPTION_KEY'] = key
    
    print("=" * 70)
    print("Interactive Decryption Mode")
    print("=" * 70)
    print("Enter encrypted values to decrypt them.")
    print("Type 'quit' or 'exit' to quit.")
    print("Type 'json' to enter JSON mode.")
    print("=" * 70)
    print()
    
    while True:
        try:
            user_input = input("Encrypted value: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if user_input.lower() == 'json':
                print("\nEnter JSON (press Ctrl+D when done):")
                json_lines = []
                try:
                    while True:
                        line = input()
                        json_lines.append(line)
                except EOFError:
                    pass
                
                json_str = '\n'.join(json_lines)
                try:
                    decrypted = decrypt_json_string(json_str, key)
                    print("\nDecrypted JSON:")
                    print(json.dumps(decrypted, indent=2))
                except Exception as e:
                    print(f"\nError: {e}")
                print()
                continue
            
            if not user_input:
                continue
            
            decrypted = decrypt_value(user_input, key)
            print(f"Decrypted: {decrypted}")
            print()
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            print()


def main():
    parser = argparse.ArgumentParser(
        description='Decrypt encrypted API responses',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Decrypt a single value
  python decrypt_response.py "uzqKW/m+1RusFVS1SwwXyUYrCq6mXCJYwmDZeoaKDkTR9JpTaEnQzpLPvbU="
  
  # Decrypt a JSON file
  python decrypt_response.py --file response.json
  
  # Interactive mode
  python decrypt_response.py --interactive
  
  # Use custom encryption key
  python decrypt_response.py --key "YOUR_KEY_HERE" "encrypted_value"
        """
    )
    
    parser.add_argument(
        'value',
        nargs='?',
        help='Encrypted value to decrypt'
    )
    parser.add_argument(
        '--file', '-f',
        help='Path to JSON file containing encrypted data'
    )
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Enter interactive mode'
    )
    parser.add_argument(
        '--key', '-k',
        help='Encryption key (base64-encoded). If not provided, uses ENCRYPTION_KEY from environment.'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output file for decrypted JSON (only with --file)'
    )
    
    args = parser.parse_args()
    
    # Set encryption key if provided
    if args.key:
        os.environ['ENCRYPTION_KEY'] = args.key
    
    # Check if ENCRYPTION_KEY is set
    if not os.getenv('ENCRYPTION_KEY'):
        print("ERROR: ENCRYPTION_KEY not set!")
        print("Either:")
        print("  1. Set ENCRYPTION_KEY in your .env file")
        print("  2. Export ENCRYPTION_KEY environment variable")
        print("  3. Use --key argument")
        sys.exit(1)
    
    # Interactive mode
    if args.interactive:
        interactive_mode(args.key)
        return
    
    # File mode
    if args.file:
        try:
            decrypted_data = decrypt_json_file(args.file, args.key)
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(decrypted_data, f, indent=2)
                print(f"Decrypted data written to: {args.output}")
            else:
                print(json.dumps(decrypted_data, indent=2))
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
        return
    
    # Single value mode
    if args.value:
        try:
            # Try as JSON first
            try:
                decrypted_data = decrypt_json_string(args.value, args.key)
                print(json.dumps(decrypted_data, indent=2))
            except json.JSONDecodeError:
                # Not JSON, treat as single value
                decrypted = decrypt_value(args.value, args.key)
                print(decrypted)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
        return
    
    # No arguments provided
    parser.print_help()


if __name__ == "__main__":
    main()
