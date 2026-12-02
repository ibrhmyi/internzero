import { SignInGate } from '@/components/SignInGate';
import { WorkspaceApp } from '@/components/WorkspaceApp';
import { getActiveWorkspace } from '@/lib/store';

export const dynamic = 'force-dynamic';

export default async function DashboardPage() {
  const ws = await getActiveWorkspace();

  if (ws.mode === 'live' && !ws.authenticated) {
    return <SignInGate />;
  }

  return (
    <WorkspaceApp
      initialMode={ws.mode}
      initialProfile={ws.profile}
      initialItems={ws.items}
      availableStartupsCount={ws.availableStartupsCount}
    />
  );
}
