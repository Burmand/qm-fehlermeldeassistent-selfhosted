// Page logic: ask about a code, check and save a report, show saved reports
import "./style.css";
import { checkReport, explain, getHealth, listReports, saveReport, type ReportInput } from "./api";

const statusLine = document.querySelector<HTMLParagraphElement>("#status")!;
const explainForm = document.querySelector<HTMLFormElement>("#explain-form")!;
const questionInput = document.querySelector<HTMLInputElement>("#question")!;
const explainResult = document.querySelector<HTMLDivElement>("#explain-result")!;
const reportForm = document.querySelector<HTMLFormElement>("#report-form")!;
const reportResult = document.querySelector<HTMLDivElement>("#report-result")!;
const reportRows = document.querySelector<HTMLTableSectionElement>("#reports")!;

// Create an element with text. textContent (not innerHTML), so model output can never inject HTML.
function element<K extends keyof HTMLElementTagNameMap>(tag: K, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

// Show which models answer, or that the backend is not ready yet
async function showStatus() {
  try {
    const health = await getHealth();
    statusLine.textContent = `Modell: ${health.chat_model} (${health.llm_provider}), Embeddings: ${health.embed_model}`;
  } catch {
    statusLine.textContent = "Die API ist noch nicht erreichbar.";
  }
}

// --- Fehlercode erklären ---

explainForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = explainForm.querySelector("button")!;
  button.disabled = true;
  explainResult.replaceChildren(element("p", "Suche im Fehlerkatalog ... auf der CPU kann die Antwort bis zu einer Minute dauern.", "muted"));

  try {
    const result = await explain(questionInput.value);
    explainResult.replaceChildren();

    for (const hint of result.hints) explainResult.append(element("p", hint, "hint"));
    explainResult.append(element("p", result.answer, result.status === "answered" ? "answer" : "notice"));

    // The catalogue passages the answer is based on
    for (const source of result.sources) {
      const details = element("details");
      details.append(element("summary", `Quelle: ${source.title} (Seite ${source.page}, Ähnlichkeit ${source.similarity.toFixed(2)})`));
      details.append(element("pre", source.text));
      explainResult.append(details);
    }
    if (result.model) explainResult.append(element("p", `Antwort von ${result.model}`, "muted"));
  } catch (error) {
    explainResult.replaceChildren(element("p", (error as Error).message, "error"));
  } finally {
    button.disabled = false;
  }
});

// --- Fehler melden ---

function readReportForm(): ReportInput {
  const data = new FormData(reportForm);
  return {
    line: Number(data.get("line")),
    station: Number(data.get("station")),
    defect_type: String(data.get("defect_type")),
    quantity: Number(data.get("quantity")),
    description: String(data.get("description")),
  };
}

// Step 1: the API checks line and station, then the worker confirms the summary
reportForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const report = readReportForm();

  try {
    const check = await checkReport(report);
    const yes = element("button", "Ja, speichern");
    const no = element("button", "Nein, ändern", "secondary");
    yes.addEventListener("click", () => save(report));
    no.addEventListener("click", () => reportResult.replaceChildren());
    reportResult.replaceChildren(element("p", check.summary), element("p", "Passt das so?"), yes, no);
  } catch (error) {
    reportResult.replaceChildren(element("p", (error as Error).message, "error"));
  }
});

// Step 2: save the confirmed report and show the reference number like v1 (first 8 characters of the ID)
async function save(report: ReportInput) {
  try {
    const saved = await saveReport(report);
    reportResult.replaceChildren(element("p", `Gespeichert. Referenznummer ${saved.id.slice(0, 8)}`, "answer"));
    reportForm.reset();
    await showReports();
  } catch (error) {
    reportResult.replaceChildren(element("p", (error as Error).message, "error"));
  }
}

async function showReports() {
  const reports = await listReports();
  reportRows.replaceChildren(
    ...reports.map((report) => {
      const row = element("tr");
      row.append(
        element("td", new Date(report.created_at).toLocaleString("de-DE")),
        element("td", report.station_id),
        element("td", report.defect_type),
        element("td", String(report.quantity)),
        element("td", report.id.slice(0, 8)),
      );
      return row;
    }),
  );
}

showStatus();
showReports().catch(() => undefined);
