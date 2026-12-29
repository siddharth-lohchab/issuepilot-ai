// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const show = (path: string) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
const reply = (status: number, body: unknown) =>
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(body), { status })));

test("landing page links to import", async () => {
  show("/");
  expect((await screen.findByRole("link", { name: /import a repository/i })).getAttribute("href")).toBe("/app/import");
});

test("shows an empty state with no repositories", async () => {
  reply(200, []);
  show("/app");
  expect(await screen.findByText("No repository yet")).toBeTruthy();
});

test("shows the server's error message", async () => {
  reply(500, { detail: "Database unavailable" });
  show("/app");
  expect((await screen.findByRole("alert")).textContent).toContain("Database unavailable");
});
