// The station map: every station of the plant is a cell that can be tapped
import type { Plant, Report } from "./api";
import { element, mark } from "./elements";

const board = document.querySelector<HTMLFieldSetElement>("#board")!;

const PER_ROW = 12;

export function buildBoard(lines: Plant["lines"]) {
  for (const { line, stations } of lines) {
    const block = element("div", "", "plant-line");
    block.append(element("b", `L${line}`));

    // A number that is missing in the plant (S42, S46) leaves a gap, so the numbers stay in their place
    for (let station = stations[0]; station <= stations[stations.length - 1]; station++) {
      if (!stations.includes(station)) {
        block.append(element("i"));
        continue;
      }
      const cell = element("label");
      const input = element("input");
      input.type = "radio";
      input.name = "station";
      input.required = true;
      input.value = String(station);
      input.dataset.line = String(line);
      const text = element("span", `S${station}`);
      text.append(element("small"));
      cell.append(input, text);
      block.append(cell);
    }
    // Lines with more than one row need the label over all rows, short ones only over one
    const label = block.querySelector("b")!;
    if (stations.length <= PER_ROW) label.style.gridRow = "span 1";
    board.append(block);
  }
}

const cells = () => [...board.querySelectorAll<HTMLInputElement>("input")];

export function selectedStation() {
  const input = cells().find((cell) => cell.checked)!;
  return { line: Number(input.dataset.line), station: Number(input.value) };
}

// Select a station, but only if it is on the given line. Returns false if there is no such cell.
export function selectStation(line: number | null, station: number | null): boolean {
  let found = false;
  for (const cell of cells()) {
    cell.checked = cell.value === String(station) && cell.dataset.line === String(line);
    found ||= cell.checked;
  }
  return found;
}

// Show in each cell which types of defects were last reported there
export function markReports(reports: Report[]) {
  for (const cell of cells()) {
    const types = reports.filter((report) => report.station === Number(cell.value)).map((report) => report.defect_type);
    const place = cell.parentElement!.querySelector("small")!;
    place.replaceChildren(...[...new Set(types)].map(mark));
    place.title = types.length ? `Letzte Meldungen: ${types.join(", ")}` : "";
  }
}
