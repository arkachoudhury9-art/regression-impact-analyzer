import { API_URL } from "./changes";

export type ChangedFile = {
  file_path: string;
  file_content: string;
  diff_content: string;
  criticality: string;
};

export type RegressionRisk = {
  risk: string;
  reason: string;
  affected_area: string;
  severity: string;
};

export type AnalysisResponse = {
  change_summary: string;
  regression_risks: RegressionRisk[];
  changed_files: ChangedFile[];
};

export type ApprovalDetails = {
  message: string;
  change_summary: string;
  changed_files: string[];
};

export type AnalysisApiResult = AnalysisResponse & {
  status: "complete" | "awaiting_approval";
  thread_id: string | null;
  approval: ApprovalDetails | null;
};

const SELECTION_STORAGE_KEY = "analysis.changeIds";

function validChangeIds(value: unknown): number[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return [...new Set(value.filter((id): id is number => Number.isInteger(id) && id > 0))];
}

export function storeChangeIds(changeIds: number[]): void {
  sessionStorage.setItem(SELECTION_STORAGE_KEY, JSON.stringify(validChangeIds(changeIds)));
}

export function readStoredChangeIds(): number[] {
  const raw = sessionStorage.getItem(SELECTION_STORAGE_KEY);
  if (!raw) {
    return [];
  }
  try {
    return validChangeIds(JSON.parse(raw) as unknown);
  } catch {
    return [];
  }
}

async function readAnalysis(response: Response, label: string): Promise<AnalysisApiResult> {
  if (!response.ok) {
    throw new Error(`${label} returned ${response.status}`);
  }
  return response.json() as Promise<AnalysisApiResult>;
}

export async function requestAnalysis(
  changeIds: number[],
  signal?: AbortSignal,
): Promise<AnalysisApiResult> {
  const response = await fetch(`${API_URL}/analysis/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ change_ids: changeIds }),
    signal,
  });
  return readAnalysis(response, "Analysis API");
}

export async function resumeAnalysis(
  threadId: string,
  approved: boolean,
  signal?: AbortSignal,
): Promise<AnalysisApiResult> {
  const response = await fetch(`${API_URL}/analysis/resume`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ thread_id: threadId, approved }),
    signal,
  });
  return readAnalysis(response, "Analysis resume API");
}
