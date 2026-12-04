import { useMutation } from "@tanstack/react-query";

import { explainIssue } from "../api/explanations";

export function useExplainIssue(issueId: string) {
  return useMutation({
    mutationFn: () => explainIssue(issueId),
  });
}
