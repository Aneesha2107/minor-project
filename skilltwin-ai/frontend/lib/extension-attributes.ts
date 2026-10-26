/**
 * Browser extensions that run before React hydrates sometimes mutate the DOM.
 * The best known case is McAfee WebAdvisor, which adds a `fdprocessedid`
 * attribute to form controls; others add attributes such as ColorZilla's
 * `cz-shortcut-listen`. These attributes are never produced by this
 * application.
 *
 * React 19 treats an attribute that exists in the DOM but is absent from the
 * rendered props as a hydration mismatch and aborts hydration of that subtree.
 * That is why the register page showed a hydration error overlay until these
 * attributes were handled.
 *
 * The list is intentionally explicit: only known extension-injected attributes
 * are removed, so genuine hydration problems elsewhere are still reported by
 * React.
 */
export const EXTENSION_INJECTED_ATTRIBUTES = [
  "fdprocessedid",
  "cz-shortcut-listen",
  "data-ai-detector-processed",
] as const;

export type ExtensionInjectedAttribute = (typeof EXTENSION_INJECTED_ATTRIBUTES)[number];

const SELECTOR = EXTENSION_INJECTED_ATTRIBUTES.map((name) => `[${name}]`).join(",");

/**
 * Removes known extension-injected attributes from `root` (defaults to the
 * document). Safe to call on the server, where it is a no-op.
 */
export function stripExtensionInjectedAttributes(root?: ParentNode | null): void {
  const target = root ?? (typeof document === "undefined" ? null : document);
  if (!target || typeof target.querySelectorAll !== "function") return;

  for (const element of target.querySelectorAll(SELECTOR)) {
    for (const name of EXTENSION_INJECTED_ATTRIBUTES) {
      element.removeAttribute(name);
    }
  }
}
