export const BASE_PATH = '/warmdoor';

export function withBase(path: string): string {
  if (!path) return BASE_PATH;
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  const clean = path.startsWith('/') ? path : `/${path}`;
  if (clean === BASE_PATH || clean.startsWith(`${BASE_PATH}/`)) return clean;
  return `${BASE_PATH}${clean}`;
}

export function getPublicSiteBase(): string {
  const configured = (process.env.NEXT_PUBLIC_APP_URL || 'https://iyildiz.me/warmdoor').trim().replace(/\/+$/, '');
  return configured;
}
