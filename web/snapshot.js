// Pyodide started from a picture of its memory just after it came up, kept in the browser's
// cache, rather than brought up from nothing: that takes it most of a second, starting from the
// picture a few hundredths. The page and its workers all start this way. The first visit has no
// picture yet, so the page makes one once its menu is up (keepSnapshot), in a worker of its own
// (snapshot_worker.js), whose Python is never used for anything else: making one changes how the
// Python making it reaches the page. A picture that no longer fits Pyodide, as after it is
// updated, is thrown away and a new one made. Pyodide calls these snapshots and marks the options
// that make and load them as its own, so anything going wrong falls back to starting as before.
const CACHE = "railhub-pyodide-snapshot";
const KEY = "snapshot";

async function cached() {
    try {
        const response = await (await caches.open(CACHE)).match(KEY);
        return response ? new Uint8Array(await response.arrayBuffer()) : null;
    } catch {
        return null;
    }
}

async function forget() {
    try {
        await (await caches.open(CACHE)).delete(KEY);
    } catch {}
}

// Pyodide, from the kept picture of its memory if there is one that fits, else as it starts.
export async function startPyodide(loadPyodide, indexURL) {
    const snapshot = await cached();
    if (snapshot) {
        try {
            return await loadPyodide({ indexURL, _loadSnapshot: snapshot });
        } catch (error) {
            console.warn("Pyodide's kept snapshot did not fit; starting without it:", error);
            await forget();
        }
    }
    return await loadPyodide({ indexURL });
}

// Makes and keeps the picture of Pyodide's memory the next visit starts from, unless one is kept.
export async function keepSnapshot(workerUrl) {
    if (!globalThis.caches || (await cached())) return;
    const worker = new Worker(workerUrl, { type: "module" });
    try {
        const snapshot = await new Promise((resolve, reject) => {
            worker.onmessage = event => resolve(event.data);
            worker.onerror = event => reject(new Error(event.message));
        });
        if (snapshot) await (await caches.open(CACHE)).put(KEY, new Response(snapshot));
    } catch (error) {
        console.warn("Pyodide's snapshot could not be kept:", error);
    } finally {
        worker.terminate();
    }
}
