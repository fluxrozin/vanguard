interface CacheEntry {
  data: unknown;
  expiresAt: number;
  generation: number;
}

const cache = new Map<string, CacheEntry>();
const inflight = new Map<string, Promise<unknown>>();
const generationByKey = new Map<string, number>();

export interface ReadCacheOptions {
  ttlMs?: number;
  /** true のときキャッシュを読まずネットワーク取得する */
  bypass?: boolean;
}

const DEFAULT_TTL_MS = 30_000;

function getGeneration(key: string): number {
  return generationByKey.get(key) ?? 0;
}

function bumpGeneration(key: string): void {
  generationByKey.set(key, getGeneration(key) + 1);
}

function collectMatchingKeys(keyOrPrefix: string): string[] {
  const keys = new Set<string>();
  if (cache.has(keyOrPrefix)) {
    keys.add(keyOrPrefix);
  }
  if (inflight.has(keyOrPrefix)) {
    keys.add(keyOrPrefix);
  }
  for (const key of new Set([...cache.keys(), ...inflight.keys()])) {
    if (key.startsWith(keyOrPrefix)) {
      keys.add(key);
    }
  }
  return [...keys];
}

/**
 * 短 TTL のインメモリ read cache。同一キーの inflight リクエストは dedupe する。
 */
export function fetchWithReadCache<T>(
  key: string,
  fetcher: () => Promise<T>,
  options: ReadCacheOptions = {},
): Promise<T> {
  const { ttlMs = DEFAULT_TTL_MS, bypass = false } = options;
  const now = Date.now();
  const requestGeneration = getGeneration(key);

  if (!bypass) {
    const hit = cache.get(key);
    if (
      hit != null &&
      hit.expiresAt > now &&
      hit.generation === requestGeneration
    ) {
      return Promise.resolve(hit.data as T);
    }
  }

  const pending = inflight.get(key);
  if (pending != null) {
    return pending as Promise<T>;
  }

  const promise = fetcher()
    .then((data) => {
      if (getGeneration(key) !== requestGeneration) {
        inflight.delete(key);
        return data;
      }
      cache.set(key, {
        data,
        expiresAt: Date.now() + ttlMs,
        generation: requestGeneration,
      });
      inflight.delete(key);
      return data;
    })
    .catch((error: unknown) => {
      inflight.delete(key);
      throw error;
    });

  inflight.set(key, promise);
  return promise;
}

/** 完全一致または prefix 一致のキャッシュエントリを削除する */
export function invalidateReadCache(keyOrPrefix: string): void {
  const matchingKeys = collectMatchingKeys(keyOrPrefix);
  for (const key of matchingKeys) {
    cache.delete(key);
    inflight.delete(key);
    bumpGeneration(key);
  }
}
