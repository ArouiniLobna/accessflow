import { postJson } from "./client";
import type { ExplanationResponse } from "./types";

export function explainIssue(issueId: string): Promise<ExplanationResponse> {
  return postJson<ExplanationResponse>(
    `/api/v1/issues/${encodeURIComponent(issueId)}/explanation`,
  );
}
