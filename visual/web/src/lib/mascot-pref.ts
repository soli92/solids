/**
 * Whether the mascot is shown. A choice of the person, kept in this browser under the same key as the previous
 * console: it needs nothing from the server. Switching it off loses no information (the sentence is always written).
 */
const KEY = "plancia.mascotte";
const listeners = new Set<() => void>();

/** Last choice when the browser blocks storage: it lasts until reload. */
let memory: boolean | null = null;

export function readMascotShown(): boolean {
  try {
    return window.localStorage.getItem(KEY) !== "off";
  } catch {
    return true; // storage blocked: shown, the default
  }
}

/** Returns false when the browser would not remember the choice. */
export function writeMascotShown(shown: boolean): boolean {
  let remembered = true;
  try {
    window.localStorage.setItem(KEY, shown ? "on" : "off");
    memory = null;
  } catch {
    remembered = false;
    memory = shown;
  }
  listeners.forEach((listener) => listener());
  return remembered;
}

export const mascotPref = {
  subscribe(listener: () => void): () => void {
    listeners.add(listener);
    const onStorage = (event: StorageEvent) => {
      if (event.key === KEY || event.key === null) listener();
    };
    window.addEventListener("storage", onStorage);
    return () => {
      listeners.delete(listener);
      window.removeEventListener("storage", onStorage);
    };
  },
  getSnapshot: (): boolean => (memory !== null ? memory : readMascotShown()),
};
