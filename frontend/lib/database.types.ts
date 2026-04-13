/**
 * Supabase database types — generated from your Supabase project schema.
 *
 * To regenerate after schema changes:
 *   npx supabase gen types typescript --project-id <project-id> > lib/database.types.ts
 *
 * This placeholder keeps TypeScript happy until you run the generator.
 */

export type Database = {
  public: {
    Tables: Record<string, unknown>;
    Views: Record<string, unknown>;
    Functions: Record<string, unknown>;
    Enums: Record<string, unknown>;
  };
};
