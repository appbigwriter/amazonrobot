export function routeAriaCurrent(activePath: string, routePath: string): 'page' | undefined {
  return activePath === routePath ? 'page' : undefined;
}

export function parseAppLocation(value: string): { path: string; search: string } {
  const parsed = new URL(value, 'http://localhost');
  return { path: parsed.pathname, search: parsed.search };
}

export function parseDeepLink(pathname: string): { basePath: string; itemId?: string } {
  const clean = pathname.replace(/\/+$/, '') || '/visao-geral';
  const match = clean.match(/^(\/produtos|\/diagnosticos)\/([^/]+)$/);
  if (match) {
    return { basePath: match[1], itemId: decodeURIComponent(match[2]) };
  }
  return { basePath: clean };
}
