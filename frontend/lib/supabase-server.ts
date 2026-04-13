/**
 * Supabase server client — only import in Server Components and Route Handlers.
 * Never import this in Client Components ("use client" files).
 */

import { createServerClient as _createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import type { Database } from "./database.types";

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL!;
const SUPABASE_ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;

/** Use in Server Components and Route Handlers */
export async function createServerClient() {
  const cookieStore = await cookies();
  return _createServerClient<Database>(SUPABASE_URL, SUPABASE_ANON, {
    cookies: {
      getAll() { return cookieStore.getAll(); },
      setAll(cookiesToSet) {
        try {
          cookiesToSet.forEach(({ name, value, options }) =>
            cookieStore.set(name, value, options)
          );
        } catch {
          // Ignore — server component cannot set cookies
        }
      },
    },
  });
}
