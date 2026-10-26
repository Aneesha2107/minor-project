import {
  EXTENSION_INJECTED_ATTRIBUTES,
  stripExtensionInjectedAttributes,
} from "@/lib/extension-attributes";

describe("stripExtensionInjectedAttributes", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("removes known extension attributes but keeps application attributes", () => {
    document.body.innerHTML = `
      <input id="email" type="email" name="email" fdprocessedid="hqvg1" placeholder="you@example.com" />
      <input id="password" type="password" cz-shortcut-listen="true" />
      <input id="name" data-ai-detector-processed="true" data-custom="keep" />
    `;

    stripExtensionInjectedAttributes(document.body);

    const email = document.getElementById("email")!;
    expect(email.hasAttribute("fdprocessedid")).toBe(false);
    expect(email.getAttribute("type")).toBe("email");
    expect(email.getAttribute("name")).toBe("email");

    const password = document.getElementById("password")!;
    expect(password.hasAttribute("cz-shortcut-listen")).toBe(false);

    const name = document.getElementById("name")!;
    expect(name.hasAttribute("data-ai-detector-processed")).toBe(false);
    expect(name.getAttribute("data-custom")).toBe("keep");
  });

  it("is a no-op when no extension attributes are present", () => {
    document.body.innerHTML = `<input id="plain" type="text" name="q" />`;

    stripExtensionInjectedAttributes(document.body);

    expect(document.getElementById("plain")!.outerHTML).toBe(
      '<input id="plain" type="text" name="q">',
    );
  });

  it("does not throw when the document is unavailable", () => {
    expect(() => stripExtensionInjectedAttributes(null)).not.toThrow();
  });

  it("targets the attribute reported by the register page", () => {
    expect(EXTENSION_INJECTED_ATTRIBUTES).toContain("fdprocessedid");
  });
});
