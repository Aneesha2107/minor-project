import * as React from "react";
import { act } from "react";
import { renderToString } from "react-dom/server";
import { hydrateRoot } from "react-dom/client";
import { Input } from "@/components/ui/input";
import { stripExtensionInjectedAttributes } from "@/lib/extension-attributes";

const HYDRATION_MISMATCH = "didn't match the client properties";

async function hydrate(element: React.ReactElement, container: HTMLElement) {
  await act(async () => {
    hydrateRoot(container, element);
  });
  await act(async () => {
    await Promise.resolve();
  });
}

describe("register input hydration with an extension-injected attribute", () => {
  let consoleError: jest.SpyInstance;

  beforeEach(() => {
    consoleError = jest.spyOn(console, "error").mockImplementation(() => {});
  });

  afterEach(() => {
    consoleError.mockRestore();
  });

  it("reports a mismatch when the attribute is left in place", async () => {
    const element = <Input id="email" type="email" placeholder="you@example.com" />;
    const container = document.createElement("div");
    container.innerHTML = renderToString(element);
    container.querySelector("input")!.setAttribute("fdprocessedid", "hqvg1");

    await hydrate(element, container);

    const messages = consoleError.mock.calls.map((call) => String(call[0]));
    expect(messages.some((message) => message.includes(HYDRATION_MISMATCH))).toBe(true);
  });

  it("hydrates cleanly when the sanitizer runs before hydration", async () => {
    const element = <Input id="email" type="email" placeholder="you@example.com" />;
    const container = document.createElement("div");
    container.innerHTML = renderToString(element);
    container.querySelector("input")!.setAttribute("fdprocessedid", "hqvg1");
    stripExtensionInjectedAttributes(container);

    await hydrate(element, container);

    const messages = consoleError.mock.calls.map((call) => String(call[0]));
    expect(messages.some((message) => message.includes(HYDRATION_MISMATCH))).toBe(false);
  });
});
