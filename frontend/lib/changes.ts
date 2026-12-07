export type Criticality = "low" | "medium" | "high";

export type CommitFile = {
  id: number;
  change_id: string | null;
  file_name: string | null;
};

export type Change = {
  commit_sha: string | null;
  category: string | null;
  criticality: Criticality | null;
  created_at: string;
  files: CommitFile[];
};

export function commitKey(change: Change): string {
  return change.commit_sha ?? change.files.map((file) => file.id).join(",");
}

export function fileNames(change: Change): string {
  return change.files.map((file) => file.file_name ?? "Unknown file").join(", ");
}

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

/** Same interval as the backend repository poll in backend/main.py. */
export const CHANGE_POLL_INTERVAL_MS = 120_000;

export const CRITICALITY_RANK: Record<Criticality, number> = {
  low: 1,
  medium: 2,
  high: 3,
};

const CATEGORY_LABELS: Record<string, string> = {
  business_logic: "Business logic",
  template: "Template",
  ui: "UI",
};

export function formatCategory(category: string | null): string {
  if (!category) {
    return "Uncategorized";
  }
  return (
    CATEGORY_LABELS[category] ??
    category.replace(/_/g, " ").replace(/^\w/, (letter) => letter.toUpperCase())
  );
}

export async function fetchChanges(
  repositoryId?: number,
  signal?: AbortSignal,
): Promise<Change[]> {
  const query = repositoryId === undefined
    ? ""
    : `?${new URLSearchParams({ repository_id: String(repositoryId) }).toString()}`;
  const response = await fetch(`${API_URL}/change/${query}`, { signal });
  if (!response.ok) {
    throw new Error(`Changes API returned ${response.status}`);
  }
  return response.json() as Promise<Change[]>;
}
