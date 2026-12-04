import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";

import { expectNoAxeViolations } from "../test/axe";
import { jsonResponse, makeExplanationResponse } from "../test/fixtures";
import { mockFetch, requestsTo } from "../test/mockFetch";
import { renderWithProviders } from "../test/renderWithProviders";
import { AiSuggestion } from "./AiSuggestion";

const EXPLAIN_URL = "/api/v1/issues/abc/explanation";

afterEach(() => {
  vi.restoreAllMocks();
});

it("doesn't call the AI until the button is pressed", () => {
  const spy = mockFetch({
    [EXPLAIN_URL]: () => jsonResponse(makeExplanationResponse()),
  });

  renderWithProviders(<AiSuggestion issueId="abc" />);

  expect(
    screen.getByRole("button", { name: "Explain this issue" }),
  ).toBeInTheDocument();
  expect(requestsTo(spy, EXPLAIN_URL)).toHaveLength(0);
});

it("shows the explanation and moves focus to the section heading", async () => {
  const user = userEvent.setup();
  mockFetch({ [EXPLAIN_URL]: () => jsonResponse(makeExplanationResponse()) });

  renderWithProviders(<AiSuggestion issueId="abc" />);
  await user.click(screen.getByRole("button", { name: "Explain this issue" }));

  expect(
    await screen.findByText("The logo image has no text alternative."),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("heading", { level: 2, name: "AI suggestion" }),
  ).toHaveFocus();
  expect(
    screen.queryByRole("button", { name: "Explain this issue" }),
  ).not.toBeInTheDocument();
  expect(screen.getByText(/Model: test-model/)).toBeInTheDocument();
});

it("labels a mock answer as a demo", async () => {
  const user = userEvent.setup();
  mockFetch({
    [EXPLAIN_URL]: () =>
      jsonResponse(makeExplanationResponse({ model: "mock", is_mock: true })),
  });

  renderWithProviders(<AiSuggestion issueId="abc" />);
  await user.click(screen.getByRole("button", { name: "Explain this issue" }));

  expect(await screen.findByText(/no AI model was used/)).toBeInTheDocument();
});

it("ignores extra presses while generating, and keeps the button focusable", async () => {
  const user = userEvent.setup();
  const spy = vi
    .spyOn(globalThis, "fetch")
    .mockReturnValue(new Promise(() => {}));

  renderWithProviders(<AiSuggestion issueId="abc" />);
  const button = screen.getByRole("button", { name: "Explain this issue" });
  await user.click(button);
  await user.click(button);

  expect(screen.getByRole("status")).toHaveTextContent(
    "Generating the explanation…",
  );
  expect(button).toHaveAttribute("aria-disabled", "true");
  expect(button).not.toBeDisabled();
  expect(spy).toHaveBeenCalledTimes(1);
});

it("explains a 503 and works after trying again", async () => {
  const user = userEvent.setup();
  let calls = 0;
  mockFetch({
    [EXPLAIN_URL]: () =>
      calls++ === 0
        ? new Response(null, { status: 503 })
        : jsonResponse(makeExplanationResponse()),
  });

  renderWithProviders(<AiSuggestion issueId="abc" />);
  await user.click(screen.getByRole("button", { name: "Explain this issue" }));

  expect(
    await screen.findByText(/isn't available right now/),
  ).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Try again" }));

  expect(
    await screen.findByText("The logo image has no text alternative."),
  ).toBeInTheDocument();
});

it("shows the model's code example as text, never as markup", async () => {
  const user = userEvent.setup();
  const malicious = '<img src="x" onerror="alert(1)">';
  const response = makeExplanationResponse();
  mockFetch({
    [EXPLAIN_URL]: () =>
      jsonResponse({
        ...response,
        content: { ...response.content, code_example: malicious },
      }),
  });

  const { container } = renderWithProviders(<AiSuggestion issueId="abc" />);
  await user.click(screen.getByRole("button", { name: "Explain this issue" }));

  expect(await screen.findByText(malicious)).toBeInTheDocument();
  expect(container.querySelector("img")).toBeNull();
});

it("has no automatically detectable accessibility problems once explained", async () => {
  const user = userEvent.setup();
  mockFetch({ [EXPLAIN_URL]: () => jsonResponse(makeExplanationResponse()) });

  const { container } = renderWithProviders(<AiSuggestion issueId="abc" />);
  await user.click(screen.getByRole("button", { name: "Explain this issue" }));
  await screen.findByText("The logo image has no text alternative.");

  await expectNoAxeViolations(container);
});
