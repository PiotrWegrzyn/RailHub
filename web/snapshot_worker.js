// Brings Pyodide up from nothing, takes a picture of its memory and sends it to the page to keep
// (snapshot.js), or null if it can't.
import { loadPyodide } from "./pyodide/pyodide.mjs";

try {
    const pyodide = await loadPyodide({
        indexURL: new URL("pyodide/", location.href).href,
        _makeSnapshot: true,
    });
    const snapshot = pyodide.makeMemorySnapshot();
    postMessage(snapshot, [snapshot.buffer]);
} catch (error) {
    console.warn("Pyodide's snapshot could not be made:", error);
    postMessage(null);
}
