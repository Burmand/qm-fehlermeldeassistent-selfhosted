// Types and calls for the FastAPI backend. nginx (or the Vite dev server) forwards /api to it.

export type Source = {
  title: string;
  page: number;
  text: string;
  similarity: number;
};

export type ExplainResponse = {
  status: "answered" | "no_code" | "unknown_code" | "not_found";
  code: string | null;
  answer: string;
  hints: string[];
  sources: Source[];
  model: string | null;
};

export type ReportInput = {
  line: number;
  station: number;
  defect_type: string;
  quantity: number;
  description: string;
};

export type Report = ReportInput & {
  id: string;
  station_id: string;
  created_at: string;
};

export type Health = {
  status: string;
  llm_provider: string;
  chat_model: string;
  embed_model: string;
};

// Send a request and turn FastAPI errors into one readable message
async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    // HTTPException sends a string, a failed schema check sends a list of errors
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((error: { msg: string }) => error.msg).join(", ")
      : detail ?? `Fehler ${response.status}`;
    throw new Error(message);
  }
  return data as T;
}

export const getHealth = () => request<Health>("/health");
export const explain = (question: string) => request<ExplainResponse>("/explain", { question });
export const checkReport = (report: ReportInput) =>
  request<{ station_id: string; summary: string }>("/reports/check", report);
export const saveReport = (report: ReportInput) => request<Report>("/reports", report);
export const listReports = () => request<Report[]>("/reports");
