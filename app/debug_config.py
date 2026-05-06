import sys
import os
import redis

print(f"Redis-py version: {redis.__version__}")

try:
    # Try connecting without password
    print("Attempting connection without password...")
    r_no_pass = redis.Redis(host='localhost', port=6379)
    try:
        print(f"Ping (no pass): {r_no_pass.ping()}")
    except Exception as e:
        print(f"Ping (no pass) failed: {e}")

    # Try connecting with password
    print("\nAttempting connection with password...")
    r_pass = redis.Redis(host='localhost', port=6379, password='R3d123SUPER')
    try:
        print(f"Ping (pass): {r_pass.ping()}")
    except Exception as e:
        print(f"Ping (pass) failed: {e}")

    # Try connecting with user 'default'
    print("\nAttempting connection with user 'default'...")
    r_user = redis.Redis(host='localhost', port=6379, username='default', password='R3d123SUPER')
    try:
        print(f"Ping (user default): {r_user.ping()}")
    except Exception as e:
        print(f"Ping (user default) failed: {e}")

except Exception as e:
    print(f"Global Error: {e}")
