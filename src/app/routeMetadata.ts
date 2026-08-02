import { PACKS } from './packCatalog';

export interface RouteMetadata {
  title: string;
  description: string;
}

const DASHBOARD_DESCRIPTION =
  'Private local repository review evidence, verification, and release readiness.';

const STATIC_ROUTES: Record<string, RouteMetadata> = {
  '/overview': { title: 'Overview', description: DASHBOARD_DESCRIPTION },
  '/history': { title: 'Job history', description: 'Local persisted Review Studio job history.' },
  '/help': { title: 'Help', description: 'Review Studio action capabilities and prerequisites.' },
  '/settings': { title: 'Settings', description: 'Local Review Studio runtime and AI provider settings.' },
};

export function normalizeRoute(pathname: string): string {
  if (pathname === '/' || pathname === '') return '/overview';
  return pathname.length > 1 && pathname.endsWith('/') ? pathname.slice(0, -1) : pathname;
}

export function routeMetadata(route: string): RouteMetadata {
  const normalized = normalizeRoute(route);
  const staticMetadata = STATIC_ROUTES[normalized];
  if (staticMetadata) return staticMetadata;

  const pack = PACKS.find((candidate) => candidate.route === normalized);
  if (pack) return { title: pack.name, description: pack.question };

  if (/^\/jobs\/[^/]+$/.test(normalized)) {
    return { title: 'Execution evidence', description: 'Local Review Studio job evidence and provenance.' };
  }

  return { title: 'Page not found', description: DASHBOARD_DESCRIPTION };
}
