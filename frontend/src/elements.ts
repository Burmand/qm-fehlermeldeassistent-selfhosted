// Create an element with text. textContent (not innerHTML), so model output can never inject HTML.
export function element<K extends keyof HTMLElementTagNameMap>(tag: K, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

// The letters of the defect catalogue
export const DEFECT_LETTERS: Record<string, string> = {
  Kratzer: "K",
  Maßabweichung: "M",
  Undichtigkeit: "U",
  Sonstiges: "S",
};

// Coloured letter for a type of defect
export function mark(defectType: string) {
  const letter = DEFECT_LETTERS[defectType];
  return element("i", letter, `mark ${letter}`);
}
