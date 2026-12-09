export function routeAriaCurrent(activePath: string, routePath: string): 'page' | undefined {
  return activePath === routePath ? 'page' : undefined;
}
