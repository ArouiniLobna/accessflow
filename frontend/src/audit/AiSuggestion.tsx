import type { UseMutationResult } from "@tanstack/react-query";
import { useEffect, useRef } from "react";

import { ApiError } from "../api/client";
import type { ExplanationResponse } from "../api/types";
import { useExplainIssue } from "./useExplainIssue";

function errorMessage(error: Error): string {
  if (error instanceof ApiError && error.status === 503) {
    return "The AI service isn't available right now. Try again in a moment.";
  }
  if (error instanceof ApiError && error.status === 502) {
    return "The AI service sent an answer that couldn't be used. Try again.";
  }
  return "The explanation couldn't be generated. Try again.";
}

function statusText(
  mutation: UseMutationResult<ExplanationResponse, Error, void>,
): string {
  if (mutation.isPending) {
    return "Generating the explanation…";
  }
  if (mutation.isError) {
    return errorMessage(mutation.error);
  }
  return "";
}

export function AiSuggestion({ issueId }: { issueId: string }) {
  const mutation = useExplainIssue(issueId);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (mutation.isSuccess) {
      headingRef.current?.focus();
    }
  }, [mutation.isSuccess]);

  function requestExplanation() {
    if (!mutation.isPending) {
      mutation.mutate();
    }
  }

  return (
    <section aria-labelledby="ai-suggestion-heading">
      <h2 id="ai-suggestion-heading" ref={headingRef} tabIndex={-1}>
        AI suggestion
      </h2>
      <p>
        Written by an AI model. It can be wrong, so review it and do the manual
        checks before acting on it.
      </p>

      {!mutation.isSuccess && (
        <button
          type="button"
          onClick={requestExplanation}
          aria-disabled={mutation.isPending}
        >
          {mutation.isError ? "Try again" : "Explain this issue"}
        </button>
      )}

      <p role="status">{statusText(mutation)}</p>

      {mutation.isSuccess && <ExplanationView explanation={mutation.data} />}
    </section>
  );
}

function ExplanationView({
  explanation,
}: {
  explanation: ExplanationResponse;
}) {
  const { content } = explanation;
  const caveats = content.caveats ?? [];

  return (
    <>
      {explanation.is_mock && (
        <p className="notice">
          <strong>Demo:</strong> no AI model was used. This placeholder is the
          same for every issue.
        </p>
      )}

      <h3>What's wrong</h3>
      <p>{content.summary}</p>

      <h3>Who it affects</h3>
      <p>{content.user_impact}</p>

      <h3>How to fix it</h3>
      <p className="preserve-lines">{content.how_to_fix}</p>

      {content.code_example && (
        <>
          <h3>Example</h3>
          <pre>
            <code>{content.code_example}</code>
          </pre>
        </>
      )}

      <h3>Check it by hand</h3>
      <ol>
        {content.manual_checks.map((check, index) => (
          <li key={index}>{check}</li>
        ))}
      </ol>

      {caveats.length > 0 && (
        <>
          <h3>What the AI is unsure about</h3>
          <ul>
            {caveats.map((caveat, index) => (
              <li key={index}>{caveat}</li>
            ))}
          </ul>
        </>
      )}

      <p className="explanation-meta">
        Model: {explanation.model} · Prompt: {explanation.prompt_version}
      </p>
    </>
  );
}
