// Page logic: ask about a code, check and save a report, show saved reports, voice input
import "./style.css";
import {
  checkReport,
  explain,
  getHealth,
  listReports,
  parseReport,
  saveReport,
  transcribe,
  type ReportDraft,
  type ReportInput,
} from "./api";
import { startRecording } from "./recorder";

const statusLine = document.querySelector<HTMLParagraphElement>("#status")!;
const explainForm = document.querySelector<HTMLFormElement>("#explain-form")!;
const questionInput = document.querySelector<HTMLInputElement>("#question")!;
const explainResult = document.querySelector<HTMLDivElement>("#explain-result")!;
const reportForm = document.querySelector<HTMLFormElement>("#report-form")!;
const reportResult = document.querySelector<HTMLDivElement>("#report-result")!;
const reportRows = document.querySelector<HTMLTableSectionElement>("#reports")!;
const questionVoice = document.querySelector<HTMLButtonElement>("#question-voice")!;
const reportVoice = document.querySelector<HTMLButtonElement>("#report-voice")!;
const voiceResult = document.querySelector<HTMLDivElement>("#voice-result")!;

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
    statusLine.textContent =
      `Modell: ${health.chat_model} (${health.llm_provider}), Embeddings: ${health.embed_model}, ` +
      `Sprache: Whisper ${health.speech_model}`;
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
    voiceResult.replaceChildren();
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

// --- Spracheingabe ---

// One button starts and stops the recording, then the speech service turns it into text
function voiceButton(button: HTMLButtonElement, output: HTMLElement, onText: (text: string) => Promise<void> | void) {
  const label = button.textContent ?? "";
  let stop: (() => Promise<Blob>) | null = null;

  button.addEventListener("click", async () => {
    try {
      if (stop === null) {
        stop = await startRecording();
        button.textContent = "Stopp";
        output.replaceChildren(element("p", "Aufnahme läuft ... zum Beenden auf Stopp klicken.", "muted"));
        return;
      }
      const audio = await stop();
      stop = null;
      button.textContent = label;
      button.disabled = true;
      output.replaceChildren(element("p", "Wandle Sprache in Text um ...", "muted"));

      const { text } = await transcribe(audio);
      if (!text) {
        output.replaceChildren(element("p", "Ich habe nichts verstanden. Bitte noch einmal.", "notice"));
        return;
      }
      output.replaceChildren();
      await onText(text);
    } catch (error) {
      stop = null;
      button.textContent = label;
      // The browser names a refused microphone NotAllowedError
      const message = (error as Error).name === "NotAllowedError"
        ? "Bitte erlaub den Zugriff aufs Mikrofon."
        : (error as Error).message;
      output.replaceChildren(element("p", message, "error"));
    } finally {
      button.disabled = false;
    }
  });
}

// A spoken question goes into the question field, so the worker can correct it before asking
voiceButton(questionVoice, explainResult, (text) => {
  questionInput.value = text;
  questionInput.focus();
  explainResult.replaceChildren(element("p", "Bitte prüf die Frage und klick auf Fragen.", "muted"));
});

const FIELD_NAMES: Record<string, string> = {
  line: "Linie",
  station: "Station",
  defect_type: "Fehlerart",
  quantity: "Anzahl Teile",
};

// Put the fields read from the text into the form. Nothing is saved, the worker still checks and confirms.
function fillReportForm(draft: ReportDraft) {
  const field = (name: string) => reportForm.querySelector<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>(`[name="${name}"]`)!;
  field("line").value = draft.line === null ? "" : String(draft.line);
  field("station").value = draft.station === null ? "" : String(draft.station);
  field("defect_type").value = draft.defect_type ?? "";
  field("quantity").value = draft.quantity === null ? "" : String(draft.quantity);
  field("description").value = draft.description;

  reportResult.replaceChildren();
  voiceResult.replaceChildren(element("p", `Verstanden: "${draft.description}"`, "muted"));
  for (const hint of draft.hints) voiceResult.append(element("p", hint, "hint"));
  const missing = draft.missing.map((name) => FIELD_NAMES[name]);
  voiceResult.append(
    missing.length
      ? element("p", `Bitte noch ausfüllen: ${missing.join(", ")}.`, "notice")
      : element("p", "Bitte prüf die Felder und klick auf Prüfen.", "answer"),
  );
}

voiceButton(reportVoice, voiceResult, async (text) => fillReportForm(await parseReport(text)));

showStatus();
showReports().catch(() => undefined);
