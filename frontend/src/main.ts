// Page logic: check and save a report, look up a code, show saved reports, voice input
import "./style.css";
import {
  checkReport,
  explain,
  getPlant,
  listReports,
  parseReport,
  saveReport,
  transcribe,
  type ExplainResponse,
  type ReportDraft,
  type ReportInput,
  type Source,
} from "./api";
import { buildBoard, markReports, selectedStation, selectStation } from "./board";
import { DEFECT_LETTERS, element, mark } from "./elements";
import { startRecording } from "./recorder";

const reportForm = document.querySelector<HTMLFormElement>("#report-form")!;
const reportResult = document.querySelector<HTMLDivElement>("#report-result")!;
const checkButton = document.querySelector<HTMLButtonElement>("#check")!;
const quantityInput = document.querySelector<HTMLInputElement>("#quantity")!;
const descriptionInput = document.querySelector<HTMLTextAreaElement>("#description")!;
const reportTable = document.querySelector<HTMLTableSectionElement>("#reports")!;
const reportVoice = document.querySelector<HTMLButtonElement>("#report-voice")!;
const voiceResult = document.querySelector<HTMLDivElement>("#voice-result")!;
const codeList = document.querySelector<HTMLDivElement>("#codes")!;
const explainForm = document.querySelector<HTMLFormElement>("#explain-form")!;
const questionInput = document.querySelector<HTMLTextAreaElement>("#question")!;
const questionVoice = document.querySelector<HTMLButtonElement>("#question-voice")!;
const explainResult = document.querySelector<HTMLDivElement>("#explain-result")!;

// --- Fehler melden ---

function readReportForm(): ReportInput {
  const data = new FormData(reportForm);
  return {
    ...selectedStation(),
    defect_type: String(data.get("defect_type")),
    quantity: Number(data.get("quantity")),
    description: String(data.get("description")),
  };
}

function button(label: string, className: string, onClick: () => void) {
  const node = element("button", label, className);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

// While a summary waits for an answer, the button for the check is hidden. So there is only one next step.
function showResult(...nodes: HTMLElement[]) {
  reportResult.replaceChildren(...nodes);
  checkButton.hidden = nodes.some((node) => node.className === "confirm");
}

// Step 1: the API checks line and station, then the worker confirms the summary
reportForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const report = readReportForm();
  try {
    const check = await checkReport(report);
    const confirm = element("div", check.summary, "confirm");
    confirm.append(
      element("br"),
      button("Speichern", "main", () => save(report)),
      button("Ändern", "", () => showResult()),
    );
    showResult(confirm);
  } catch (error) {
    showResult(element("p", (error as Error).message, "error"));
  }
  reportResult.scrollIntoView({ block: "nearest" });
});

// A changed form needs a new check, so the old summary disappears
reportForm.addEventListener("input", (event) => {
  showResult();
  (event.target as HTMLElement).closest("[data-field]")?.classList.remove("missing");
});

// Plus and minus for the number of parts, easier to hit than the small arrows of the browser
function changeQuantity(step: number) {
  quantityInput.value = String(Math.min(1000, Math.max(1, Number(quantityInput.value) + step)));
  quantityInput.dispatchEvent(new Event("input", { bubbles: true }));
}
document.querySelector("#less")!.addEventListener("click", () => changeQuantity(-1));
document.querySelector("#more")!.addEventListener("click", () => changeQuantity(1));

// Reference number like in v1: the first 8 characters of the ID
const reference = (id: string) => id.slice(0, 8);

// Step 2: save the confirmed report
async function save(report: ReportInput) {
  // A second click would save the report twice
  reportResult.querySelectorAll("button").forEach((node) => (node.disabled = true));
  try {
    const saved = await saveReport(report);
    voiceResult.replaceChildren();
    reportForm.reset();
    showResult(element("p", `Gespeichert. Deine Referenznummer ist ${reference(saved.id)}.`, "check"));
    await showReports(saved.id);
  } catch (error) {
    showResult(element("p", (error as Error).message, "error"));
  }
}

// "22.12. 10:12"
function shortTime(date: string): string {
  const time = new Date(date);
  const day = time.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit" });
  return `${day} ${time.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}`;
}

async function showReports(newId = "") {
  const reports = await listReports();
  reportTable.replaceChildren(
    ...reports.map((report) => {
      const row = element("tr", "", report.id === newId ? "new" : "");
      const type = element("td");
      type.append(mark(report.defect_type), report.defect_type);
      row.append(
        element("td", shortTime(report.created_at)),
        element("td", `L${report.line} S${report.station}`),
        type,
        element("td", String(report.quantity), "number"),
        element("td", report.description),
        element("td", reference(report.id)),
      );
      return row;
    }),
  );
  markReports(reports);
}

// --- Code nachschlagen ---

// All known codes, sorted by their letter
function buildCodeList(codes: string[]) {
  for (const [name, letter] of Object.entries(DEFECT_LETTERS)) {
    const group = codes.filter((code) => code.startsWith(letter));
    if (!group.length) continue;
    const row = element("div");
    row.append(
      ...group.map((code) =>
        button(code, "", () => {
          questionInput.value = `Was bedeutet ${code}?`;
          explainForm.requestSubmit();
        }),
      ),
    );
    const heading = element("h3");
    heading.append(mark(name), name);
    codeList.append(heading, row);
  }
}

const ANSWER_FIELDS = ["Code", "Bezeichnung", "Stationen", "Typische Ursachen", "Erste Maßnahme", "Eskalation"];

// Split an answer like "Bezeichnung: ...", "Stationen: ..." into its fields. The model writes free text,
// so if one line does not fit, the answer is shown as it is and nothing gets lost.
function readAnswer(answer: string): Map<string, string> | null {
  const fields = new Map<string, string>();
  for (const line of answer.split("\n").map((line) => line.trim()).filter(Boolean)) {
    const name = ANSWER_FIELDS.find((field) => line.startsWith(`${field}: `));
    if (!name || fields.has(name)) return null;
    fields.set(name, line.slice(name.length + 2));
  }
  return fields.has("Bezeichnung") && fields.has("Erste Maßnahme") ? fields : null;
}

function answerBlock(result: ExplainResponse): HTMLElement {
  const block = element("div", "", "answer");
  const fields = readAnswer(result.answer);
  if (!fields) {
    block.append(element("h3", result.code ?? ""), element("p", result.answer));
    return block;
  }

  // What to do comes first, the background after it
  block.append(element("h3", `${fields.get("Code") ?? result.code} ${fields.get("Bezeichnung")}`));
  block.append(element("p", fields.get("Erste Maßnahme"), "first"));
  for (const name of ["Eskalation", "Typische Ursachen", "Stationen"]) {
    if (!fields.has(name)) continue;
    const line = element("p");
    line.append(element("b", name), ` ${fields.get(name)}`);
    block.append(line);
  }
  return block;
}

// The passages the answer is based on, with the page to look it up in the printed catalogue
function sourceDetails(sources: Source[]): HTMLElement {
  const pages = [...new Set(sources.map((source) => source.page))].sort().join(", ");
  const details = element("details");
  details.append(element("summary", `Fehlerkatalog Seite ${pages}`));
  details.append(...sources.map((source) => element("p", source.text)));
  details.append(element("p", "Die Antwort oben schreibt ein Sprachmodell. Im Zweifel gilt der Katalog.", "muted"));
  return details;
}

// Enter asks the question, a new line is not needed here
questionInput.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.isComposing) return;
  event.preventDefault();
  const submit = explainForm.querySelector<HTMLButtonElement>("button[type=submit]")!;
  if (!submit.disabled) explainForm.requestSubmit();
});

explainForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value;
  const buttons = document.querySelectorAll<HTMLButtonElement>(".lookup button");
  buttons.forEach((node) => {
    node.disabled = true;
    node.classList.toggle("open", question === `Was bedeutet ${node.textContent}?`);
  });

  // An answer takes a while on the CPU, so the seconds show that it is still working
  const waiting = element("p", "Suche im Katalog ...", "muted");
  explainResult.replaceChildren(waiting);
  const start = Date.now();
  const timer = setInterval(() => {
    waiting.textContent = `Suche im Katalog ... ${Math.round((Date.now() - start) / 1000)} s`;
  }, 1000);

  try {
    const result = await explain(question);
    explainResult.replaceChildren(
      ...result.hints.map((hint) => element("p", hint, "check")),
      result.status === "answered" ? answerBlock(result) : element("p", result.answer, "check"),
      ...(result.sources.length ? [sourceDetails(result.sources)] : []),
    );
  } catch (error) {
    explainResult.replaceChildren(element("p", (error as Error).message, "error"));
  } finally {
    clearInterval(timer);
    buttons.forEach((node) => (node.disabled = false));
  }
});

// --- Spracheingabe ---

// One button starts and stops the recording, then the speech service turns it into text
function voiceButton(button: HTMLButtonElement, output: HTMLElement, onText: (text: string) => Promise<void> | void) {
  const label = button.textContent!;
  let stop: (() => Promise<Blob>) | null = null;

  function show(recording: boolean) {
    button.classList.toggle("recording", recording);
    button.textContent = recording ? "Aufnahme beenden" : label;
  }

  button.addEventListener("click", async () => {
    try {
      if (stop === null) {
        stop = await startRecording();
        show(true);
        output.replaceChildren();
        return;
      }
      const audio = await stop();
      stop = null;
      show(false);
      button.disabled = true;
      output.replaceChildren(element("p", "Aufnahme wird ausgewertet ...", "muted"));

      const { text } = await transcribe(audio);
      if (!text) {
        output.replaceChildren(element("p", "Ich habe nichts verstanden. Bitte noch einmal.", "check"));
        return;
      }
      output.replaceChildren();
      await onText(text);
    } catch (error) {
      stop = null;
      show(false);
      // The browser names a refused microphone NotAllowedError
      const reason = (error as Error).name === "NotAllowedError"
        ? "Bitte erlaub den Zugriff aufs Mikrofon."
        : (error as Error).message;
      output.replaceChildren(element("p", reason, "error"));
    } finally {
      button.disabled = false;
    }
  });
}

// A spoken question goes into the question field, so the worker can correct it before asking
voiceButton(questionVoice, explainResult, (text) => {
  questionInput.value = text;
  questionInput.focus();
});

// Put the fields read from the text into the form. Nothing is saved, the worker still checks and confirms.
function fillReportForm(draft: ReportDraft) {
  reportForm.reset();
  showResult();
  descriptionInput.value = draft.description;
  quantityInput.value = draft.quantity === null ? "" : String(draft.quantity);
  (reportForm.elements.namedItem("defect_type") as RadioNodeList).value = draft.defect_type ?? "";

  const hints = [...draft.hints];
  const missing = new Set(draft.missing.filter((name) => name !== "line"));
  // A misheard number may not exist on this line, then the worker taps the right station
  if (!selectStation(draft.line, draft.station)) {
    missing.add("station");
    if (draft.line !== null && draft.station !== null) {
      hints.push(`Station ${draft.station} gibt es auf Linie ${draft.line} nicht.`);
    }
  }
  reportForm.querySelectorAll<HTMLElement>("[data-field]").forEach((field) => {
    field.classList.toggle("missing", missing.has(field.dataset.field!));
  });

  if (missing.size) hints.push("Bitte ergänz, was gelb markiert ist.");
  voiceResult.replaceChildren(...(hints.length ? [element("p", hints.join(" "), "check")] : []));
}

voiceButton(reportVoice, voiceResult, async (text) => fillReportForm(await parseReport(text)));

// --- Start ---

async function start() {
  try {
    const plant = await getPlant();
    buildBoard(plant.lines);
    buildCodeList(plant.codes);
    await showReports();
  } catch {
    document.querySelector<HTMLElement>("#offline")!.hidden = false;
  }
}

start();
