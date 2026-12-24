/** A small workbook writer for the sample mode only. The real workbook comes from the server. */
type Cell = string | { n: string } | { f: string } | { link: string; text: string };
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
const col = (i: number) => String.fromCharCode(65 + i);

const table = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = (b: Uint8Array) => { let c = ~0; for (const x of b) c = table[(c ^ x) & 255]! ^ (c >>> 8); return ~c >>> 0; };
const le = (n: number, size: number) => Array.from({ length: size }, (_, i) => (n >>> (8 * i)) & 255);

function zip(files: [string, string][]): Blob {
  const enc = new TextEncoder(), parts: Uint8Array[] = [], index: number[] = [];
  let at = 0;
  for (const [name, text] of files) {
    const n = enc.encode(name), d = enc.encode(text), common = [20, 0, 0, 0, 0, 0, 0, 0, 0x21, 0x5c, ...le(crc(d), 4), ...le(d.length, 4), ...le(d.length, 4), ...le(n.length, 2), 0, 0];
    const local = Uint8Array.from([0x50, 0x4b, 3, 4, ...common, ...n]);
    index.push(0x50, 0x4b, 1, 2, 20, 0, ...common, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, ...le(at, 4), ...n);
    parts.push(local, d); at += local.length + d.length;
  }
  parts.push(Uint8Array.from([...index, 0x50, 0x4b, 5, 6, 0, 0, 0, 0, ...le(files.length, 2), ...le(files.length, 2), ...le(index.length, 4), ...le(at, 4), 0, 0]));
  return new Blob(parts as BlobPart[], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
}

export function workbook(name: string, rows: Cell[][], widths: number[]): Blob {
  const links: string[] = [];
  const body = rows.map((r, y) => `<row r="${y + 1}">${r.map((c, x) => {
    const ref = `${col(x)}${y + 1}`;
    if (typeof c === "string") return `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${esc(c)}</t></is></c>`;
    if ("n" in c) return `<c r="${ref}"><v>${c.n}</v></c>`;
    if ("f" in c) return `<c r="${ref}"><f>${esc(c.f)}</f></c>`;
    links.push(`<hyperlink ref="${ref}" r:id="l${links.length + 1}"/><!--${esc(c.link)}-->`);
    return `<c r="${ref}" t="inlineStr"><is><t>${esc(c.text)}</t></is></c>`;
  }).join("")}</row>`).join("");
  const targets = links.map((l) => /<!--(.*)-->/.exec(l)![1]);
  const x = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', o = "http://schemas.openxmlformats.org", rel = `${o}/officeDocument/2006/relationships`, pkg = `${o}/package/2006`;
  return zip([
    ["[Content_Types].xml", `${x}<Types xmlns="${pkg}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>`],
    ["_rels/.rels", `${x}<Relationships xmlns="${pkg}/relationships"><Relationship Id="r1" Type="${rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
    ["xl/workbook.xml", `${x}<workbook xmlns="${o}/spreadsheetml/2006/main" xmlns:r="${rel}"><sheets><sheet name="${esc(name)}" sheetId="1" r:id="r1"/></sheets><calcPr fullCalcOnLoad="1"/></workbook>`],
    ["xl/_rels/workbook.xml.rels", `${x}<Relationships xmlns="${pkg}/relationships"><Relationship Id="r1" Type="${rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`],
    ["xl/worksheets/sheet1.xml", `${x}<worksheet xmlns="${o}/spreadsheetml/2006/main" xmlns:r="${rel}"><cols>${widths.map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("")}</cols><sheetData>${body}</sheetData>${links.length ? `<hyperlinks>${links.join("").replace(/<!--.*?-->/g, "")}</hyperlinks>` : ""}</worksheet>`],
    ["xl/worksheets/_rels/sheet1.xml.rels", `${x}<Relationships xmlns="${pkg}/relationships">${targets.map((t, i) => `<Relationship Id="l${i + 1}" Type="${rel}/hyperlink" Target="${t}" TargetMode="External"/>`).join("")}</Relationships>`],
  ]);
}
