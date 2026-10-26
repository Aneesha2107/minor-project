import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Script from "next/script";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { ExtensionAttributeSanitizer } from "@/components/extension-attribute-sanitizer";
import { EXTENSION_INJECTED_ATTRIBUTES } from "@/lib/extension-attributes";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

// Runs before React hydrates and removes attributes that browser extensions
// inject into the DOM (e.g. McAfee WebAdvisor's `fdprocessedid`). React 19
// reports such attributes as hydration mismatches. See lib/extension-attributes.ts.
const STRIP_EXTENSION_ATTRIBUTES_SCRIPT = `(function () {
  var names = ${JSON.stringify([...EXTENSION_INJECTED_ATTRIBUTES])};
  function strip(root) {
    if (!root || !root.querySelectorAll) return;
    var selector = names.map(function (n) { return "[" + n + "]"; }).join(",");
    var nodes = root.querySelectorAll(selector);
    for (var i = 0; i < nodes.length; i++) {
      for (var j = 0; j < names.length; j++) {
        nodes[i].removeAttribute(names[j]);
      }
    }
  }
  strip(document);
  try {
    new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i++) {
        var m = mutations[i];
        if (m.type !== "attributes" || !m.target || !m.target.hasAttribute) continue;
        for (var j = 0; j < names.length; j++) {
          if (m.target.hasAttribute(names[j])) m.target.removeAttribute(names[j]);
        }
      }
    }).observe(document.documentElement, {
      attributes: true,
      attributeFilter: names,
      subtree: true
    });
  } catch (e) {}
})();`;

export const metadata: Metadata = {
  title: "SkillTwin AI — Evidence-based career intelligence",
  description:
    "Measure demonstrated ability, not arbitrary scores. SkillTwin AI turns your resume, projects and practical assessments into a transparent, evidence-based skill profile.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen font-sans antialiased">
        <Script
          id="strip-extension-attributes"
          strategy="beforeInteractive"
          dangerouslySetInnerHTML={{ __html: STRIP_EXTENSION_ATTRIBUTES_SCRIPT }}
        />
        <AuthProvider>{children}</AuthProvider>
        <ExtensionAttributeSanitizer />
      </body>
    </html>
  );
}
