const TTL_MS = 24 * 60 * 60 * 1000; // 24 hours
const PREFIX = "mango_snapshot_";

interface SnapshotEntry<T = unknown> {
  data: T;
  timestamp: number;
}

/**
 * Store a data snapshot with the current timestamp in localStorage.
 * Key is prefixed with `mango_snapshot_` to namespace entries.
 */
export function saveSnapshot(key: string, data: unknown): void {
  try {
    const entry: SnapshotEntry = { data, timestamp: Date.now() };
    localStorage.setItem(`${PREFIX}${key}`, JSON.stringify(entry));
  } catch {
    // localStorage may be full or unavailable — silently ignore
  }
}

/**
 * Load a snapshot from localStorage if it exists and is younger than 24 hours.
 * Returns null and removes the entry if expired or missing.
 */
export function loadSnapshot<T>(key: string): T | null {
  try {
    const raw = localStorage.getItem(`${PREFIX}${key}`);
    if (!raw) return null;

    const entry: SnapshotEntry<T> = JSON.parse(raw);
    if (Date.now() - entry.timestamp < TTL_MS) {
      return entry.data;
    }

    // Expired — clean up
    localStorage.removeItem(`${PREFIX}${key}`);
    return null;
  } catch {
    return null;
  }
}

/**
 * Iterate all `mango_snapshot_*` keys in localStorage and remove expired ones.
 */
export function clearExpiredSnapshots(): void {
  try {
    const keysToRemove: string[] = [];
    for (let i = 0; i < localStorage.length; i++) {
      const storageKey = localStorage.key(i);
      if (!storageKey || !storageKey.startsWith(PREFIX)) continue;

      try {
        const raw = localStorage.getItem(storageKey);
        if (!raw) continue;
        const entry: SnapshotEntry = JSON.parse(raw);
        if (Date.now() - entry.timestamp >= TTL_MS) {
          keysToRemove.push(storageKey);
        }
      } catch {
        // Malformed entry — remove it
        keysToRemove.push(storageKey);
      }
    }

    for (const k of keysToRemove) {
      localStorage.removeItem(k);
    }
  } catch {
    // localStorage unavailable — silently ignore
  }
}
