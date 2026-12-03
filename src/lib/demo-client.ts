import type { OutreachItem, PlanId, UserProfile } from './types';

const KEY = 'warmdoor_demo_workspace_v1';

export interface LocalDemoWorkspace {
  profile: UserProfile;
  items: OutreachItem[];
  updatedAt: number;
}

export function loadLocalDemo(): LocalDemoWorkspace | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as LocalDemoWorkspace;
    if (parsed?.profile && Array.isArray(parsed?.items)) return parsed;
  } catch {
    return null;
  }
  return null;
}

export function saveLocalDemo(profile: UserProfile, items: OutreachItem[]) {
  if (typeof window === 'undefined') return;
  try {
    const payload: LocalDemoWorkspace = { profile, items, updatedAt: Date.now() };
    window.localStorage.setItem(KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota errors
  }
}

export function patchLocalDemoPlan(plan: PlanId) {
  const existing = loadLocalDemo();
  if (!existing) return;
  saveLocalDemo({ ...existing.profile, plan }, existing.items);
}

export function clearLocalDemo() {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(KEY);
}
