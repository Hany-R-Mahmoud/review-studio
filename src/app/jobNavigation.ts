import { normalizeRoute } from './routeMetadata';

const PACK_ROUTE = /^\/packs\/[^/]+$/;

export function jobParentRoute(route: string): string {
  const normalized = normalizeRoute(route);
  return PACK_ROUTE.test(normalized) || normalized === '/history'
    ? normalized
    : '/overview';
}
