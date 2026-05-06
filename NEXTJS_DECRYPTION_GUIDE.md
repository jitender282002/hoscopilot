# Next.js Decryption Guide

Complete guide for decrypting encrypted API responses in your Next.js application.

## 1. Installation

First, install the required dependencies:

```bash
npm install
# or
yarn add
# or
pnpm add
```

**Note:** The Web Crypto API is built into modern browsers and Node.js 15+, so no additional packages are needed!

---

## 2. Create the Decryption Service

Create a new file: `lib/decryptionService.ts`

```typescript
/**
 * Decryption Service for AES-256-GCM encrypted data from backend
 */

// IMPORTANT: Store this in your environment variables
const ENCRYPTION_KEY = process.env.NEXT_PUBLIC_ENCRYPTION_KEY || 'WruyN0CA/FFWWi2tHNDzqKcqXNkOdbN9Gq39nHebkcM=';

/**
 * Convert base64 string to Uint8Array
 */
function base64ToUint8Array(base64: string): Uint8Array {
  const binaryString = atob(base64);
  const bytes = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }
  return bytes;
}

/**
 * Convert Uint8Array to UTF-8 string
 */
function uint8ArrayToString(bytes: Uint8Array): string {
  return new TextDecoder().decode(bytes);
}

/**
 * Decrypt a single encrypted value using AES-256-GCM
 */
export async function decrypt(
  encryptedValue: string,
  keyBase64: string = ENCRYPTION_KEY
): Promise<string> {
  if (!encryptedValue) {
    return encryptedValue;
  }

  try {
    // Decode the encryption key from base64
    const keyBytes = base64ToUint8Array(keyBase64);

    // Import the key for AES-GCM
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      keyBytes,
      { name: 'AES-GCM' },
      false,
      ['decrypt']
    );

    // Decode the encrypted data from base64
    const encryptedBytes = base64ToUint8Array(encryptedValue);

    // Extract IV (first 12 bytes) and ciphertext (rest)
    const iv = encryptedBytes.slice(0, 12);
    const ciphertext = encryptedBytes.slice(12);

    // Decrypt using AES-GCM
    const decryptedBytes = await crypto.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: iv,
      },
      cryptoKey,
      ciphertext
    );

    // Convert decrypted bytes to string
    return uint8ArrayToString(new Uint8Array(decryptedBytes));
  } catch (error) {
    console.error('Decryption failed:', error);
    // Return original value if decryption fails
    return encryptedValue;
  }
}

/**
 * Fields that are encrypted by the backend
 */
const ENCRYPTED_FIELDS = new Set([
  'password', 'email', 'name', 'full_name',
  'phone', 'phone_number', 'ssn', 'credit_card',
  'token', 'secret', 'signature', 'credential',
  'last_login_at', 'deleted_at', 'restored_at'
]);

/**
 * Check if a field should be decrypted
 */
function shouldDecryptField(fieldName: string): boolean {
  const fieldLower = fieldName.toLowerCase();
  
  for (const encryptedField of ENCRYPTED_FIELDS) {
    if (fieldLower.includes(encryptedField)) {
      return true;
    }
  }
  
  return false;
}

/**
 * Recursively decrypt an object or array
 */
export async function decryptObject<T = any>(
  data: T,
  keyBase64: string = ENCRYPTION_KEY
): Promise<T> {
  if (data === null || data === undefined) {
    return data;
  }

  // Handle arrays
  if (Array.isArray(data)) {
    return Promise.all(
      data.map(item => decryptObject(item, keyBase64))
    ) as Promise<T>;
  }

  // Handle objects
  if (typeof data === 'object') {
    const decryptedObj: any = {};
    
    for (const [key, value] of Object.entries(data)) {
      if (value === null || value === undefined) {
        decryptedObj[key] = value;
      } else if (shouldDecryptField(key) && typeof value === 'string') {
        // Decrypt this field
        decryptedObj[key] = await decrypt(value, keyBase64);
      } else if (typeof value === 'object') {
        // Recursively decrypt nested objects/arrays
        decryptedObj[key] = await decryptObject(value, keyBase64);
      } else {
        // Keep as-is
        decryptedObj[key] = value;
      }
    }
    
    return decryptedObj as T;
  }

  // Return primitives as-is
  return data;
}
```

---

## 3. Add Environment Variable

Create or update `.env.local`:

```bash
NEXT_PUBLIC_ENCRYPTION_KEY=WruyN0CA/FFWWi2tHNDzqKcqXNkOdbN9Gq39nHebkcM=
```

**Important:** The `NEXT_PUBLIC_` prefix makes it available in the browser.

---

## 4. Usage Examples

### Example 1: Fetch and Decrypt in a Server Component

```typescript
// app/users/page.tsx
import { decryptObject } from '@/lib/decryptionService';

async function getUsers() {
  const response = await fetch('http://localhost:8002/bot/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: 'List Organization Users' }),
    cache: 'no-store'
  });
  
  const encryptedData = await response.json();
  const decryptedData = await decryptObject(encryptedData);
  
  return decryptedData;
}

export default async function UsersPage() {
  const data = await getUsers();
  
  return (
    <div>
      <h1>Users</h1>
      {data.results?.map((user: any) => (
        <div key={user.id}>
          <p>Name: {user.name}</p>
          <p>Email: {user.email}</p>
          <p>Role: {user.role}</p>
        </div>
      ))}
    </div>
  );
}
```

### Example 2: Fetch and Decrypt in a Client Component

```typescript
'use client';

import { useState, useEffect } from 'react';
import { decryptObject } from '@/lib/decryptionService';

export default function UsersClient() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchUsers() {
      try {
        const response = await fetch('/api/users'); // Your API route
        const encryptedData = await response.json();
        const decryptedData = await decryptObject(encryptedData);
        
        setUsers(decryptedData.results || []);
      } catch (error) {
        console.error('Error fetching users:', error);
      } finally {
        setLoading(false);
      }
    }

    fetchUsers();
  }, []);

  if (loading) return <div>Loading...</div>;

  return (
    <div>
      {users.map((user) => (
        <div key={user.id}>
          <p>Name: {user.name}</p>
          <p>Email: {user.email}</p>
        </div>
      ))}
    </div>
  );
}
```

### Example 3: Create an API Route with Decryption

```typescript
// app/api/users/route.ts
import { NextResponse } from 'next/server';
import { decryptObject } from '@/lib/decryptionService';

export async function GET() {
  try {
    const response = await fetch('http://localhost:8002/bot/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: 'List Organization Users' })
    });

    const encryptedData = await response.json();
    const decryptedData = await decryptObject(encryptedData);

    return NextResponse.json(decryptedData);
  } catch (error) {
    return NextResponse.json(
      { error: 'Failed to fetch users' },
      { status: 500 }
    );
  }
}
```

### Example 4: Using with React Query / TanStack Query

```typescript
'use client';

import { useQuery } from '@tanstack/react-query';
import { decryptObject } from '@/lib/decryptionService';

async function fetchUsers() {
  const response = await fetch('/api/users');
  const encryptedData = await response.json();
  return decryptObject(encryptedData);
}

export default function UsersWithQuery() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['users'],
    queryFn: fetchUsers
  });

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error loading users</div>;

  return (
    <div>
      {data?.results?.map((user: any) => (
        <div key={user.id}>
          <p>{user.name} - {user.email}</p>
        </div>
      ))}
    </div>
  );
}
```

### Example 5: Decrypt Single Field

```typescript
import { decrypt } from '@/lib/decryptionService';

// Decrypt just one field
const encryptedEmail = "K2AG1FWkDUwBLQtSxnHNHEU3YOAUmxKLeH5ywqf29NLDLe+q/WHuWly4pOA=";
const decryptedEmail = await decrypt(encryptedEmail);
console.log(decryptedEmail); // "john@example.com"
```

---

## 5. TypeScript Types (Optional)

Create `types/user.ts` for better type safety:

```typescript
export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  organization_id: string;
  last_login_at: string;
  created_at: string;
  updated_at: string;
}

export interface ApiResponse<T> {
  query: string;
  generated_sql: string;
  results: T[];
  count: number;
  cached?: boolean;
}
```

Then use it:

```typescript
import { decryptObject } from '@/lib/decryptionService';
import type { ApiResponse, User } from '@/types/user';

const data = await decryptObject<ApiResponse<User>>(encryptedData);
// Now data.results is typed as User[]
```

---

## 6. Testing

Create a test page to verify decryption works:

```typescript
// app/test-decrypt/page.tsx
'use client';

import { useState } from 'react';
import { decrypt, decryptObject } from '@/lib/decryptionService';

export default function TestDecrypt() {
  const [result, setResult] = useState('');

  const testDecryption = async () => {
    // Test single value
    const encrypted = "uzqKW/m+1RusFVS1SwwXyUYrCq6mXCJYwmDZeoaKDkTR9JpTaEnQzpLPvbU=";
    const decrypted = await decrypt(encrypted);
    
    // Test object
    const testObj = {
      email: "K2AG1FWkDUwBLQtSxnHNHEU3YOAUmxKLeH5ywqf29NLDLe+q/WHuWly4pOA=",
      id: "123",
      role: "admin"
    };
    const decryptedObj = await decryptObject(testObj);
    
    setResult(JSON.stringify({ decrypted, decryptedObj }, null, 2));
  };

  return (
    <div className="p-8">
      <button 
        onClick={testDecryption}
        className="bg-blue-500 text-white px-4 py-2 rounded"
      >
        Test Decryption
      </button>
      <pre className="mt-4 bg-gray-100 p-4 rounded">{result}</pre>
    </div>
  );
}
```

---

## 7. Important Notes

⚠️ **Security Considerations:**
- The encryption key is in the frontend code (via `NEXT_PUBLIC_` env var)
- This protects data in transit, NOT from authenticated users
- Anyone with access to your frontend can extract the key
- This is suitable for protecting against network sniffing and logs

✅ **Best Practices:**
- Always use HTTPS in production
- Rotate encryption keys periodically
- Don't log decrypted values
- Consider server-side decryption for highly sensitive operations

---

## 8. Troubleshooting

**Issue: "crypto is not defined"**
- Solution: Make sure you're using Node.js 15+ or a modern browser

**Issue: Decryption fails silently**
- Check that `NEXT_PUBLIC_ENCRYPTION_KEY` matches the backend key
- Verify the encrypted value is a valid base64 string
- Check browser console for errors

**Issue: "atob is not defined" in Node.js**
- Solution: Use Node.js 16+ or add a polyfill

---

That's it! Your Next.js app can now decrypt encrypted API responses. 🎉
