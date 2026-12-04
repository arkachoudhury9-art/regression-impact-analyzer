import { API_URL } from "./changes";
import type { RepositoryType } from "./github";

export type RepositorySetupResponse = {
  repository_id: number;
  repository_name: string;
  branch: string;
  documents_saved: number;
};

function isRepositorySetupResponse(value: unknown): value is RepositorySetupResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "repository_id" in value &&
    typeof value.repository_id === "number" &&
    "repository_name" in value &&
    typeof value.repository_name === "string" &&
    "branch" in value &&
    typeof value.branch === "string" &&
    "documents_saved" in value &&
    typeof value.documents_saved === "number"
  );
}

function getErrorMessage(payload: unknown, status: number): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = payload.detail;
    if (typeof detail === "string") {
      return detail;
    }
  }
  return `Repository setup failed (HTTP ${status}).`;
}

export async function setupRepository(
  repositoryUrl: string,
  branch: string,
  repositoryType: RepositoryType,
  token: string,
  documents: File[],
): Promise<RepositorySetupResponse> {
  const formData = new FormData();
  formData.append("repository_url", repositoryUrl);
  formData.append("branch", branch);
  formData.append("repository_type", repositoryType);
  if (repositoryType === "private") {
    formData.append("token", token);
  }
  documents.forEach((document) => formData.append("documents", document, document.name));

  const response = await fetch(`${API_URL}/repository/setup`, {
    method: "POST",
    body: formData,
  });
  const payload: unknown = await response.json();

  if (!response.ok) {
    throw new Error(getErrorMessage(payload, response.status));
  }
  if (!isRepositorySetupResponse(payload)) {
    throw new Error("The repository setup endpoint returned an invalid response.");
  }

  return payload;
}
