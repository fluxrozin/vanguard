interface CacheEntry {
  data: unknown;
  expiresAt: number;
}

const cache = new Map<string, CacheEntry>();
const inflight = new Map<string, Promise<unknown>>();

export interface ReadCacheOptions {
  ttlMs?: number;
  /** true のときキャッシュを読まずネットワーク取得する */
  bypass?: boolean;
}

const DEFAULT_TTL_MS = 30_000;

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

  if (!bypass) {
    const hit = cache.get(key);
    if (hit != null && hit.expiresAt > now) {
      return Promise.resolve(hit.data as T);
    }
  }

  const pending = inflight.get(key);
  if (pending != null) {
    return pending as Promise<T>;
  }

  const promise = fetcher()
    .then((data) => {
      cache.set(key, { data, expiresAt: Date.now() + ttlMs });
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
  if (cache.has(keyOrPrefix)) {
    cache.delete(keyOrPrefix);
    return;
  }
  for (const key of cache.keys()) {
    if (key.startsWith(keyOrPrefix)) {
      cache.delete(key);
    }
  }
}
