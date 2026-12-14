export type AppLaunchTarget = { id: string; label: string; packageName: string; fallback: string };

export function buildLaunchSequence(
  selectedIds: string[],
  availableApps: AppLaunchTarget[],
): AppLaunchTarget[] {
  const byId = new Map(availableApps.map((app) => [app.id, app]));
  const seen = new Set<string>();
  return selectedIds.flatMap((id) => {
    if (seen.has(id)) return [];
    seen.add(id);
    const app = byId.get(id);
    if (!app || !/^[a-zA-Z][a-zA-Z0-9_]*(\\.[a-zA-Z][a-zA-Z0-9_]*)+$/.test(app.packageName)) return [];
    return [app];
  });
}
