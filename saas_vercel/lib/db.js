import { neon } from '@neondatabase/serverless';

export function getSql() {
  const url = process.env.POSTGRES_URL || process.env.DATABASE_URL;
  if (!url) {
    throw new Error('POSTGRES_URL nao configurada no ambiente Vercel');
  }
  return neon(url);
}

export const sql = (...args) => getSql()(...args);
