// Runnable check for queue.js — run: node test-queue.mjs
// Shims just enough IndexedDB for the queue's add/getAll/delete/count calls.
import { readFileSync } from "node:fs";
import vm from "node:vm";

const stores = new Map(); // store name -> Map(key -> record)

function makeReq(result) {
  const req = { result };
  setTimeout(() => req.onsuccess && req.onsuccess({ target: req }), 0);
  return req;
}

function makeStore(name) {
  if (!stores.has(name)) stores.set(name, new Map());
  const data = stores.get(name);
  return {
    add: (rec) => {
      if (data.has(rec.id)) throw new Error("duplicate key");
      data.set(rec.id, rec);
      return makeReq(rec.id);
    },
    getAll: () => makeReq([...data.values()]),
    delete: (id) => {
      data.delete(id);
      return makeReq(undefined);
    },
    count: () => makeReq(data.size),
  };
}

globalThis.indexedDB = {
  open() {
    const req = {
      result: null,
      onupgradeneeded: null,
    };
    setTimeout(() => {
      const db = {
        objectStoreNames: { contains: (n) => stores.has(n) },
        createObjectStore: (n) => void stores.set(n, new Map()),
        transaction: () => ({ objectStore: (n) => makeStore(n) }),
      };
      req.result = db;
      req.onupgradeneeded && req.onupgradeneeded({ target: req });
      req.onsuccess && req.onsuccess({ target: req });
    }, 0);
    return req;
  },
};

vm.runInThisContext(readFileSync(new URL("./queue.js", import.meta.url), "utf8"));

const assert = (cond, msg) => {
  if (!cond) throw new Error("FAIL: " + msg);
};

await enqueue({ id: "a1", title: "One", url: "u1", content: "hello", tags: ["x"] });
await enqueue({ id: "a2", title: "Two", url: "u2", content: "world", collection: "work" });

assert((await queueCount()) === 2, "count after enqueue");
const items = await listAll();
assert(items.length === 2, "listAll length");
assert(items.map((i) => i.id).sort().join(",") === "a1,a2", "ids preserved");
assert(items.find((i) => i.id === "a1").tags[0] === "x", "tags preserved");

await removeItem("a1");
assert((await queueCount()) === 1, "count after remove");
assert((await listAll())[0].id === "a2", "remaining item");

console.log("QUEUE CHECKS PASSED");
