"use client";

import { useEffect } from "react";
import {
  EXTENSION_INJECTED_ATTRIBUTES,
  stripExtensionInjectedAttributes,
} from "@/lib/extension-attributes";

/**
 * Keeps known extension-injected attributes off the DOM.
 *
 * The root layout runs a blocking inline script that strips these attributes
 * before React hydrates (see `app/layout.tsx`). This component also watches the
 * DOM after hydration in case an extension re-adds one later. React only
 * compares attributes during hydration, so a late addition is harmless, but
 * removing it keeps the rendered markup clean.
 */
export function ExtensionAttributeSanitizer() {
  useEffect(() => {
    stripExtensionInjectedAttributes();

    const observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        if (mutation.type !== "attributes" || !(mutation.target instanceof Element)) continue;
        for (const name of EXTENSION_INJECTED_ATTRIBUTES) {
          if (mutation.target.hasAttribute(name)) mutation.target.removeAttribute(name);
        }
      }
    });

    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: [...EXTENSION_INJECTED_ATTRIBUTES],
      subtree: true,
    });

    return () => observer.disconnect();
  }, []);

  return null;
}
