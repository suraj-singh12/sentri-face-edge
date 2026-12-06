// Each signed-in controller owns its own pool. Only simultaneous, identical,
// revision-bound World GETs can share work. Settled results are never cached.
export function createWorldReader(apiGet) {
  const pending = new Map();
  return (path, options = {}) => {
    if (!path.startsWith("/api/world-graph?") || !options.signal || !options.silent || options.headers) {
      return apiGet(path, options);
    }
    const query = new URLSearchParams(path.slice(path.indexOf("?") + 1));
    if (!query.get("revision") || !query.get("as_of")) return apiGet(path, options);
    const { signal } = options;
    if (signal.aborted) return Promise.reject(signal.reason);
    const key = JSON.stringify([path, options.timeoutMs]);
    let entry = pending.get(key);
    if (!entry) {
      const controller = new AbortController();
      entry = { controller, users: 0 };
      pending.set(key, entry);
      entry.promise = apiGet(path, { ...options, signal: controller.signal }).finally(() => {
        if (pending.get(key) === entry) pending.delete(key);
      });
    }
    entry.users += 1;
    return new Promise((resolve, reject) => {
      const release = () => {
        signal.removeEventListener("abort", cancel);
        if (--entry.users === 0 && pending.get(key) === entry) {
          pending.delete(key);
          entry.controller.abort();
        }
      };
      const cancel = () => { release(); reject(signal.reason); };
      signal.addEventListener("abort", cancel, { once: true });
      entry.promise.then(value => {
        if (!signal.aborted) { release(); resolve(value); }
      }, error => {
        if (!signal.aborted) { release(); reject(error); }
      });
    });
  };
}
