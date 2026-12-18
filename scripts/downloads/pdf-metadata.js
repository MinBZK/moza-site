/**
 * Schrijf documenteigenschappen in een PDF met een incrementele update.
 *
 * De bestaande objecten blijven onaangeroerd, zodat de tagstructuur van Chrome
 * (`/StructTreeRoot`, `/MarkInfo`, `/Lang`) blijft staan. Bibliotheken die de
 * PDF opnieuw wegschrijven, zoals pdf-lib, verliezen die.
 *
 * Werkt alleen op een klassieke xref-tabel; een xref-stream (PDF 1.5+) heeft een
 * ander formaat en laat dit hard falen.
 */

import { readFileSync, writeFileSync } from "node:fs";
import { deflateSync, inflateSync } from "node:zlib";

const XREF_ENTRY_LENGTH = 20;

/** PDF-tekst als hexstring in UTF-16BE, zodat accenten en aanhalingstekens kloppen. */
function pdfString(value) {
  const bom = Buffer.from([0xfe, 0xff]);
  const body = Buffer.from(value, "utf16le").swap16();
  return `<${Buffer.concat([bom, body]).toString("hex").toUpperCase()}>`;
}

function decodePdfString(raw) {
  if (raw.startsWith("<")) {
    const bytes = Buffer.from(raw.slice(1, -1).replace(/\s/g, ""), "hex");
    if (bytes.subarray(0, 2).equals(Buffer.from([0xfe, 0xff]))) {
      return Buffer.from(bytes.subarray(2)).swap16().toString("utf16le");
    }
    return bytes.toString("latin1");
  }
  return raw.slice(1, -1).replace(/\\([()\\])/g, "$1");
}

function escapeXml(value) {
  return value.replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" })[c]
  );
}

/** Leest het dictionary-fragment dat op `start` begint, met gebalanceerde haken. */
function readDict(text, start) {
  const open = text.indexOf("<<", start);
  if (open === -1) return null;

  let depth = 0;
  for (let i = open; i < text.length - 1; i++) {
    if (text.startsWith("<<", i)) {
      depth++;
      i++;
    } else if (text.startsWith(">>", i)) {
      depth--;
      i++;
      if (depth === 0) return text.slice(open, i + 1);
    }
  }
  return null;
}

/** Gegevens uit de laatste trailer die een incrementele update nodig heeft. */
function readTrailer(buffer) {
  const text = buffer.toString("latin1");

  const startxref = text.lastIndexOf("startxref");
  if (startxref === -1) throw new Error("Geen startxref gevonden; dit is geen bruikbare PDF.");
  const xrefOffset = Number(text.slice(startxref + 9).match(/\d+/)?.[0]);
  if (!Number.isInteger(xrefOffset)) throw new Error("Kon de xref-offset niet lezen.");

  if (!text.startsWith("xref", xrefOffset)) {
    throw new Error(
      "De PDF gebruikt geen klassieke xref-tabel (waarschijnlijk een xref-stream). " +
        "Deze incrementele update ondersteunt dat niet."
    );
  }

  const trailerDict = readDict(text, text.indexOf("trailer", xrefOffset));
  if (!trailerDict) throw new Error("Geen trailer-dictionary gevonden na de xref-tabel.");

  const size = Number(trailerDict.match(/\/Size\s+(\d+)/)?.[1]);
  const root = trailerDict.match(/\/Root\s+(\d+\s+\d+\s+R)/)?.[1];
  const id = trailerDict.match(/\/ID\s*(\[[^\]]*\])/)?.[1];
  if (!Number.isInteger(size) || !root) {
    throw new Error("Trailer mist /Size of /Root.");
  }

  return { xrefOffset, size, root, id };
}

/**
 * Positie van de laatste definitie van objectnummer `number`.
 *
 * Zoeken op de tekst "1 0 obj" vindt ook de staart van "31 0 obj"; vandaar de
 * cijfergrens ervoor.
 */
function findObject(text, number) {
  const pattern = new RegExp(`(^|[^0-9])${number}\\s+0\\s+obj`, "g");
  let position = -1;
  for (const match of text.matchAll(pattern)) {
    position = match.index + match[1].length;
  }
  return position;
}

/** De ruwe /Key waarde-paren uit de Info-dictionary waar de trailer naar wijst. */
function readInfoEntries(text, xrefOffset) {
  const trailerDict = readDict(text, text.indexOf("trailer", xrefOffset));
  const infoNumber = trailerDict?.match(/\/Info\s+(\d+)\s+\d+\s+R/)?.[1];
  if (!infoNumber) return {};

  const start = findObject(text, infoNumber);
  const infoDict = start === -1 ? null : readDict(text, start);
  if (!infoDict) return {};

  const entries = {};
  for (const [, key, value] of infoDict.matchAll(/\/(\w+)\s*(<[0-9A-Fa-f\s]*>|\([^)]*\))/g)) {
    entries[key] = value;
  }
  return entries;
}

/**
 * XMP-pakket met Dublin Core-velden. De publicatie-URL hoort in `dc:identifier`;
 * `dc:source` is voor het werk waaruit een document is afgeleid.
 *
 * `pdfuaid:part` claimt conformiteit aan ISO 14289-1.
 */
function buildXmp({ title, description, url, creator }) {
  const veld = (naam, waarde) =>
    waarde ? `\n    <${naam}>${escapeXml(waarde)}</${naam}>` : "";
  const taalveld = (naam, waarde) =>
    waarde
      ? `\n    <${naam}><rdf:Alt><rdf:li xml:lang="x-default">${escapeXml(waarde)}` +
        `</rdf:li></rdf:Alt></${naam}>`
      : "";

  return (
    `<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>\n` +
    `<x:xmpmeta xmlns:x="adobe:ns:meta/">\n` +
    ` <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">\n` +
    `  <rdf:Description rdf:about=""\n` +
    `    xmlns:dc="http://purl.org/dc/elements/1.1/"\n` +
    `    xmlns:xmp="http://ns.adobe.com/xap/1.0/"\n` +
    `    xmlns:pdfuaid="http://www.aiim.org/pdfua/ns/id/">\n` +
    `    <pdfuaid:part>1</pdfuaid:part>` +
    taalveld("dc:title", title) +
    taalveld("dc:description", description) +
    veld("dc:identifier", url) +
    veld("xmp:CreatorTool", creator) +
    `\n  </rdf:Description>\n </rdf:RDF>\n</x:xmpmeta>\n<?xpacket end="w"?>\n`
  );
}

/** Groepeert objectnummers in aaneengesloten xref-subsecties. */
function xrefSections(objects) {
  const sorted = [...objects].sort((a, b) => a.number - b.number);
  const sections = [];

  for (const object of sorted) {
    const last = sections.at(-1);
    if (last && object.number === last.start + last.offsets.length) {
      last.offsets.push(object.offset);
    } else {
      sections.push({ start: object.number, offsets: [object.offset] });
    }
  }

  return sections
    .map(({ start, offsets }) => {
      const rows = offsets.map((offset) => {
        const entry = `${String(offset).padStart(10, "0")} 00000 n \n`;
        if (entry.length !== XREF_ENTRY_LENGTH) {
          throw new Error(
            `xref-regel is ${entry.length} bytes in plaats van ${XREF_ENTRY_LENGTH}.`
          );
        }
        return entry;
      });
      return `${start} ${offsets.length}\n${rows.join("")}`;
    })
    .join("");
}

/**
 * Alle objecten met hun dictionary, in bestandsvolgorde.
 *
 * De grens van een streamobject komt uit `/Length`, niet uit een zoekactie naar
 * `endstream`: die bytes kunnen toevallig in de ingepakte inhoud voorkomen.
 */
function objectDictionaries(text) {
  const gevonden = [];
  for (const kop of text.matchAll(/(?:^|[\r\n])(\d+)\s+\d+\s+obj\b/g)) {
    const begin = kop.index + kop[0].length;
    const dict = readDict(text, begin);
    if (!dict) continue;

    const naDict = text.indexOf(dict, begin) + dict.length;
    const streamWoord = text.slice(naDict, naDict + 16).match(/^\s*stream\r?\n/);
    let streamBegin = null;
    let streamEinde = null;
    if (streamWoord) {
      const lengte = Number(dict.match(/\/Length\s+(\d+)(?!\s+\d+\s+R)/)?.[1]);
      if (!Number.isInteger(lengte)) continue;
      streamBegin = naDict + streamWoord[0].length;
      streamEinde = streamBegin + lengte;
    }
    gevonden.push({ nummer: Number(kop[1]), dict, begin, streamBegin, streamEinde });
  }
  return gevonden;
}

/** De inhoud van een streamobject, uitgepakt wanneer die met Flate is ingepakt. */
function readStream(text, object) {
  if (object.streamBegin === null) return null;
  const ruw = Buffer.from(text.slice(object.streamBegin, object.streamEinde), "latin1");
  if (!object.dict.includes("/FlateDecode")) return ruw;
  try {
    return inflateSync(ruw);
  } catch {
    return null;
  }
}

/**
 * PDF/UA 7.2-20: een `LI` mag alleen `Lbl` en `LBody` bevatten. Chromium zet de
 * inhoud direct naast het opsommingsteken en schrijft nooit een `LBody`. Een
 * lijstitem zonder opsommingsteken, zoals een flex- of grid-item, heeft ook
 * geen `Lbl`. Eén enkel kind, zoals een blokvormige link, schrijft Chromium als
 * losse verwijzing in plaats van als lijst.
 */
function buildLijstParts(text, objecten, eersteVrijeNummer) {
  const perNummer = new Map(objecten.map((o) => [o.nummer, o]));
  const parts = [];
  let volgend = eersteVrijeNummer;

  for (const object of objecten) {
    if (!/\/S\s*\/LI\b/.test(object.dict)) continue;
    const kinderen = object.dict.match(/\/K\s*(?:\[([^\]]*)\]|(\d+\s+\d+\s+R))/);
    if (!kinderen) continue;
    const verwijzingen = [...(kinderen[1] ?? kinderen[2]).matchAll(/(\d+)\s+\d+\s+R/g)].map((m) => Number(m[1]));
    const label = /\/S\s*\/Lbl\b/.test(perNummer.get(verwijzingen[0])?.dict ?? "")
      ? verwijzingen[0]
      : null;
    const inhoud = label === null ? verwijzingen : verwijzingen.slice(1);
    if (!inhoud.length) continue;

    const body = volgend++;
    parts.push({
      number: body,
      bytes: Buffer.from(
        `${body} 0 obj\n<< /Type /StructElem /S /LBody /P ${object.nummer} 0 R ` +
          `/K [${inhoud.map((n) => `${n} 0 R`).join(" ")}] >>\nendobj\n`,
        "latin1"
      ),
    });
    for (const nummer of inhoud) {
      const kind = perNummer.get(nummer);
      if (!kind) continue;
      parts.push({
        number: nummer,
        bytes: Buffer.from(
          `${nummer} 0 obj\n${kind.dict.replace(/\/P\s+\d+\s+\d+\s+R/, `/P ${body} 0 R`)}\nendobj\n`,
          "latin1"
        ),
      });
    }
    parts.push({
      number: object.nummer,
      bytes: Buffer.from(
        `${object.nummer} 0 obj\n` +
          object.dict.replace(
            /\/K\s*(?:\[[^\]]*\]|\d+\s+\d+\s+R)/,
            `/K [${label === null ? "" : `${label} 0 R `}${body} 0 R]`
          ) +
          `\nendobj\n`,
        "latin1"
      ),
    });
  }
  return { parts, volgendNummer: volgend };
}

/**
 * PDF/UA 7.3-1: een `Figure` moet een Alt hebben. Chromium maakt van een
 * `<figure>` een Figure zonder Alt, met de `<img>` als Figure mét Alt erin.
 * Zo'n omhulsel wordt een `Div`; de Alt overnemen zou hem twee keer laten
 * voorlezen.
 */
function buildFiguurObjecten(objecten) {
  const perNummer = new Map(objecten.map((o) => [o.nummer, o]));
  return objecten.map((object) => {
    if (!/\/S\s*\/Figure\b/.test(object.dict) || /\/(Alt|ActualText)\b/.test(object.dict)) {
      return object;
    }
    const k = object.dict.match(/\/K\s*(\[[^\]]*\]|\d+\s+\d+\s+R)/);
    if (!k || k[1].replace(/\d+\s+\d+\s+R/g, "").replace(/[[\]\s]/g, "")) return object;
    const kinderen = [...k[1].matchAll(/(\d+)\s+\d+\s+R/g)].map((m) => perNummer.get(Number(m[1])));
    if (!kinderen.length || !kinderen.every((kind) => /\/Type\s*\/StructElem\b/.test(kind?.dict ?? ""))) {
      return object;
    }
    return { ...object, dict: object.dict.replace(/\/S\s*\/Figure\b/, "/S /Div") };
  });
}

const WITRUIMTE = " \t\r\n\f\0";
const SCHEIDINGSTEKENS = `${WITRUIMTE}()<>[]{}/%`;

/** Operatoren die inkt op de pagina zetten; `n` sluit een pad zonder te tekenen. */
const INKTOPERATOREN = new Set([
  "S", "s", "f", "F", "f*", "B", "B*", "b", "b*", "sh", "Do", "Tj", "TJ", "'", '"', "EI",
]);

/** Einde van de literale string die op `i` met een haakje opent. */
function naLiteraleString(tekst, i) {
  let diepte = 0;
  for (; i < tekst.length; i++) {
    if (tekst[i] === "\\") i++;
    else if (tekst[i] === "(") diepte++;
    else if (tekst[i] === ")" && --diepte === 0) return i + 1;
  }
  return tekst.length;
}

/**
 * De operatoren van een contentstroom, met hun positie.
 *
 * Strings, namen en commentaar worden overgeslagen, zodat `(EMC) Tj` niet als
 * tag telt. De bytes van een inline afbeelding zijn geen tokens: na `ID` loopt
 * de scanner door naar de eerstvolgende `EI`.
 */
function* operatoren(tekst) {
  let i = 0;
  while (i < tekst.length) {
    const teken = tekst[i];
    if (WITRUIMTE.includes(teken)) {
      i++;
    } else if (teken === "%") {
      const regeleinde = tekst.indexOf("\n", i);
      i = regeleinde === -1 ? tekst.length : regeleinde + 1;
    } else if (teken === "(") {
      i = naLiteraleString(tekst, i);
    } else if (tekst.startsWith("<<", i) || tekst.startsWith(">>", i)) {
      i += 2;
    } else if (teken === "<") {
      const sluiting = tekst.indexOf(">", i);
      i = sluiting === -1 ? tekst.length : sluiting + 1;
    } else if (teken === ">" || "[]{}".includes(teken) || teken === "/") {
      i++;
      while (i < tekst.length && !SCHEIDINGSTEKENS.includes(tekst[i])) i++;
    } else {
      const begin = i;
      while (i < tekst.length && !SCHEIDINGSTEKENS.includes(tekst[i])) i++;
      const naam = tekst.slice(begin, i);
      if (naam === "ID") {
        const eind = tekst.slice(i).search(/\sEI\s|\sEI$/);
        i = eind === -1 ? tekst.length : i + eind + 4;
        yield { naam: "EI", begin, einde: i };
      } else if (/^[A-Za-z'"*]/.test(naam)) {
        yield { naam, begin, einde: i };
      }
    }
  }
}

function eersteNietWit(tekst, i) {
  while (i < tekst.length && WITRUIMTE.includes(tekst[i])) i++;
  return i;
}

/**
 * De stukken inhoud die buiten elke marked-content-reeks vallen en inkt zetten.
 *
 * Een gat loopt tot waar de operanden van de volgende tag beginnen, niet tot de
 * tag zelf: `/NonStruct << /MCID 2 >> BDC` hoort in zijn geheel buiten het
 * artefact te blijven.
 *
 * Een reeks zonder MCID die geen artefact is, telt niet als tag maar hoort bij
 * het gat. Chromium zet zo'n reeks om een ligatuur in ongetagde tekst
 * (`/Span << /ActualText (fi) >> BDC`); die zou het gat anders in tweeën breken.
 */
function gatenBuitenTags(tekst) {
  const gaten = [];
  let diepte = 0;
  let los = 0;
  let tags = 0;
  let gatBegin = 0;
  let inkt = false;
  let xobjecten = [];
  let vorigEinde = 0;

  for (const operator of operatoren(tekst)) {
    if (operator.naam === "BDC" || operator.naam === "BMC") {
      const operanden = tekst.slice(vorigEinde, operator.begin);
      if (diepte === 0 && (los > 0 || !/\/MCID\b|\/Artifact\b/.test(operanden))) {
        los++;
      } else {
        if (diepte === 0) {
          tags++;
          if (inkt) gaten.push({ begin: gatBegin, einde: eersteNietWit(tekst, vorigEinde), xobjecten });
          inkt = false;
          xobjecten = [];
        }
        diepte++;
      }
    } else if (operator.naam === "EMC") {
      if (los > 0) {
        los--;
      } else {
        diepte = Math.max(0, diepte - 1);
        if (diepte === 0) gatBegin = operator.einde;
      }
    } else if (diepte === 0 && INKTOPERATOREN.has(operator.naam)) {
      inkt = true;
      if (operator.naam === "Do") xobjecten.push(tekst.slice(vorigEinde, operator.begin).trim());
    }
    vorigEinde = operator.einde;
  }
  if (inkt) gaten.push({ begin: gatBegin, einde: tekst.length, xobjecten });

  return { gaten, tags };
}

function isVersiering(text, paginaDict, naam, perNummer) {
  const xobjecten = paginaDict.match(/\/XObject\s*<<([^>]*)>>/);
  if (!xobjecten || !/^\/[^\s/]+$/.test(naam)) return false;
  const patroon = naam.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const verwijzing = xobjecten[1].match(new RegExp(`${patroon}\\s+(\\d+)\\s+\\d+\\s+R`));
  const xobject = verwijzing && perNummer.get(Number(verwijzing[1]));
  if (!xobject || /\/StructParents?\b/.test(xobject.dict)) return false;
  if (/\/Subtype\s*\/Image\b/.test(xobject.dict)) return true;
  if (!/\/Subtype\s*\/Form\b/.test(xobject.dict)) return false;
  const inhoud = readStream(text, xobject);
  if (!inhoud) return false;
  for (const { naam: operator } of operatoren(inhoud.toString("latin1"))) {
    if (["BDC", "BMC", "Do"].includes(operator)) return false;
  }
  return true;
}

/**
 * PDF/UA 7.1-3: elk stukje inkt moet getagde inhoud zijn of een artefact.
 * Chromium markeert wat niet in de toegankelijkheidsboom staat als niets: de
 * paginavulling vóór de eerste tag, het briefhoofd erna, en een pictogram met
 * `aria-hidden` ertussen. Elk zo'n gat wordt omsloten; de getagde inhoud blijft
 * byte voor byte gelijk.
 */
function buildPaginaParts(text, objecten) {
  const perNummer = new Map(objecten.map((o) => [o.nummer, o]));
  const parts = [];

  for (const object of objecten) {
    if (!/\/Type\s*\/Page\b/.test(object.dict)) continue;
    const verwijzing = object.dict.match(/\/Contents\s+(\d+)\s+\d+\s+R/);
    if (!verwijzing) continue;
    const stroom = perNummer.get(Number(verwijzing[1]));
    if (!stroom) continue;
    const inhoud = readStream(text, stroom);
    if (!inhoud) continue;

    const tekst = inhoud.toString("latin1");
    const { gaten, tags } = gatenBuitenTags(tekst);
    if (!tags || !gaten.length) continue;

    const invoegingen = [];
    for (const gat of gaten) {
      // Een XObject met getagde inhoud mag niet in een artefact belanden; dat
      // zou regel 7.1-2 breken. Een afbeelding of vorm zonder tags is versiering
      // (alt="", aria-hidden) en hoort daar juist wel.
      if (gat.xobjecten.some((naam) => !isVersiering(text, object.dict, naam, perNummer))) {
        throw new Error(
          `Pagina-object ${object.nummer} heeft een XObject buiten de getagde inhoud; ` +
            `dat kan niet als artefact gemarkeerd worden.`
        );
      }
      const staart = gat.einde === tekst.length;
      if (gat.begin === 0) {
        invoegingen.push({ positie: tekst.indexOf("\n") + 1, tekst: "/Artifact BMC\n" });
      } else {
        invoegingen.push({
          positie: gat.begin,
          tekst: staart ? "\n/Artifact << /Type /Pagination >> BDC" : "\n/Artifact BMC",
        });
      }
      invoegingen.push({ positie: gat.einde, tekst: staart ? "\nEMC\n" : "EMC\n" });
    }

    const stukken = [];
    let cursor = 0;
    for (const invoeging of invoegingen) {
      stukken.push(tekst.slice(cursor, invoeging.positie), invoeging.tekst);
      cursor = invoeging.positie;
    }
    stukken.push(tekst.slice(cursor));

    const ingepakt = deflateSync(Buffer.from(stukken.join(""), "latin1"));
    parts.push({
      number: stroom.nummer,
      bytes: Buffer.concat([
        Buffer.from(
          `${stroom.nummer} 0 obj\n<< /Filter /FlateDecode /Length ${ingepakt.length} >>\nstream\n`,
          "latin1"
        ),
        ingepakt,
        Buffer.from("\nendstream\nendobj\n", "latin1"),
      ]),
    });
  }
  return parts;
}

/**
 * Tekst vergelijkbaar maken: Chromium schrijft ligaturen (de "ff" in "Kick-off")
 * als één teken, en op een regelovergang verdwijnt de spatie tussen twee woorden
 * uit de tekststroom. Daarom valt alle witruimte weg in plaats van samen.
 */
function normaliseer(tekst) {
  return tekst.normalize("NFKC").replace(/\s+/g, "");
}

function leesCmap(perNummer, text, fontNummer) {
  const toUni = perNummer.get(fontNummer)?.dict.match(/\/ToUnicode\s+(\d+)\s+0\s+R/)?.[1];
  const tabel = new Map();
  if (!toUni) return { tabel, breedte: 1 };
  const stroom = readStream(text, perNummer.get(Number(toUni)))?.toString("latin1");
  if (!stroom) return { tabel, breedte: 1 };
  const breedte = (stroom.match(/begincodespacerange\s*<([0-9a-fA-F]+)>/)?.[1].length ?? 4) / 2;
  const utf16 = (hex) => Buffer.from(hex, "hex").swap16().toString("utf16le");
  for (const blok of stroom.matchAll(/beginbfchar(.*?)endbfchar/gs)) {
    for (const [, a, b] of blok[1].matchAll(/<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>/g)) {
      tabel.set(parseInt(a, 16), utf16(b));
    }
  }
  for (const blok of stroom.matchAll(/beginbfrange(.*?)endbfrange/gs)) {
    for (const [, a, b, c] of blok[1].matchAll(
      /<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>/g
    )) {
      const basis = utf16(c);
      for (let k = parseInt(a, 16); k <= parseInt(b, 16); k++) {
        tabel.set(k, String.fromCodePoint(basis.codePointAt(0) + k - parseInt(a, 16)));
      }
    }
  }
  return { tabel, breedte };
}

/** MCID naar tekst voor één pagina, via de ToUnicode-tabel van elk lettertype. */
function paginaTeksten(text, perNummer, pagina) {
  const verwijzing = pagina.dict.match(/\/Contents\s+(\d+)\s+0\s+R/);
  const stroom = verwijzing && perNummer.get(Number(verwijzing[1]));
  const inhoud = stroom && readStream(text, stroom)?.toString("latin1");
  const lettertypen = {};
  const blok = pagina.dict.match(/\/Font\s*<<(.*?)>>/s)?.[1];
  if (!inhoud || !blok) return new Map();
  for (const [, naam, nummer] of blok.matchAll(/\/(\w+)\s+(\d+)\s+0\s+R/g)) {
    lettertypen[naam] = leesCmap(perNummer, text, Number(nummer));
  }

  const teksten = new Map();
  const stapel = [];
  let font = { tabel: new Map(), breedte: 1 };
  const token =
    /\/\w+\s*<<\s*\/MCID\s+(\d+)\s*>>\s*BDC|\/\w+\s*<<[^>]*>>\s*BDC|\/\w+\s+BMC|\bEMC\b|\/(\w+)\s+[\d.]+\s+Tf|\[((?:<[0-9a-fA-F]*>|[-\d.]+|\s)*)\]\s*TJ|<([0-9a-fA-F]*)>\s*Tj/g;
  for (const m of inhoud.matchAll(token)) {
    if (m[1] !== undefined) stapel.push(Number(m[1]));
    else if (m[0].endsWith("BDC") || m[0].endsWith("BMC")) stapel.push(null);
    else if (m[0] === "EMC") stapel.pop();
    else if (m[2] !== undefined) font = lettertypen[m[2]] ?? font;
    else {
      const mcid = [...stapel].reverse().find((x) => x !== null);
      if (mcid === undefined) continue;
      for (const [, hex] of (m[3] ?? `<${m[4]}>`).matchAll(/<([0-9a-fA-F]*)>/g)) {
        const bytes = Buffer.from(hex, "hex");
        for (let k = 0; k < bytes.length; k += font.breedte) {
          const teken = font.tabel.get(bytes.readUIntBE(k, font.breedte)) ?? "�";
          teksten.set(mcid, (teksten.get(mcid) ?? "") + teken);
        }
      }
    }
  }
  return teksten;
}

/** Alle structuurelementen in documentvolgorde, met de tekst die eronder valt. */
function structuurElementen(text, objecten, structNummer) {
  const perNummer = new Map(objecten.map((o) => [o.nummer, o]));
  const paginas = new Map(
    objecten
      .filter((o) => /\/Type\s*\/Page\b/.test(o.dict))
      .map((o) => [o.nummer, paginaTeksten(text, perNummer, o)])
  );
  const elementen = [];
  const loop = (nummer, diepte, erfPagina) => {
    const { dict } = perNummer.get(nummer);
    const pagina = Number(dict.match(/\/Pg\s+(\d+)\s+0\s+R/)?.[1] ?? erfPagina);
    const kinderen = dict.match(/\/K\s*(\[[^\]]*\]|\d+\s+0\s+R|\d+)/s)?.[1] ?? "";
    const element = { nummer, diepte, tekst: "" };
    elementen.push(element);
    for (const t of kinderen.matchAll(/<<.*?>>|(\d+)\s+0\s+R|(\d+)/gs)) {
      if (t[1]) {
        element.tekst += loop(Number(t[1]), diepte + 1, pagina);
        continue;
      }
      const object = t[0].startsWith("<<");
      const mcid = object ? Number(t[0].match(/\/MCID\s+(\d+)/)?.[1]) : Number(t[2]);
      const op = object ? Number(t[0].match(/\/Pg\s+(\d+)/)?.[1] ?? pagina) : pagina;
      if (!Number.isNaN(mcid)) element.tekst += paginas.get(op)?.get(mcid) ?? "";
    }
    return element.tekst;
  };
  const wortel = perNummer.get(structNummer).dict.match(/\/K\s*(\[[^\]]*\]|\d+\s+0\s+R)/)?.[1] ?? "";
  for (const m of wortel.matchAll(/(\d+)\s+0\s+R/g)) loop(Number(m[1]), 0, NaN);
  return elementen;
}

/**
 * WCAG 3.1.2: Chromium neemt `lang` van een span niet over in de PDF. Elk
 * fragment krijgt `/Lang` op het structuurelement waarvan de tekst er precies mee
 * overeenkomt. Op een groter element zou de taal naar alle kinderen erven.
 *
 * Fragmenten staan in documentvolgorde. Wat niet te vinden is, of alleen als
 * onderdeel van een groter element (een fragment met een kindelement erin),
 * laat de build falen.
 */
function buildTaalParts(text, objecten, structNummer, fragmenten) {
  const elementen = structuurElementen(text, objecten, structNummer);
  const perNummer = new Map(objecten.map((o) => [o.nummer, o]));
  const taalPerObject = new Map();
  const ontbrekend = [];
  let cursor = 0;

  for (const fragment of fragmenten) {
    const gezocht = normaliseer(fragment.text);
    let index = -1;
    for (let i = cursor; i < elementen.length; i++) {
      if (normaliseer(elementen[i].tekst) !== gezocht) continue;
      index = i;
      while (
        elementen[index + 1] &&
        elementen[index + 1].diepte > elementen[index].diepte &&
        normaliseer(elementen[index + 1].tekst) === gezocht
      ) {
        index++;
      }
      break;
    }
    if (index === -1) {
      ontbrekend.push(fragment);
      continue;
    }
    taalPerObject.set(elementen[index].nummer, fragment.lang);
    cursor = index + 1;
  }

  if (ontbrekend.length) {
    const lijst = ontbrekend.map((f) => `"${f.text}" (${f.lang})`).join(", ");
    throw new Error(
      `${ontbrekend.length} taalfragment(en) niet als eigen element in de PDF-structuur gevonden: ` +
        `${lijst}. Een fragment met een kindelement erin kan niet gemarkeerd worden.`
    );
  }

  return [...taalPerObject].map(([nummer, taal]) => ({
    number: nummer,
    dict: perNummer.get(nummer).dict,
    taal,
  }));
}

/** Zet /Lang op de objecten; een object dat al herschreven wordt, krijgt het erbij. */
function pasTaalToe(parts, taalParts) {
  for (const { number, dict, taal } of taalParts) {
    const bestaand = parts.find((p) => p.number === number);
    if (bestaand) {
      const tekst = bestaand.bytes.toString("latin1");
      bestaand.bytes = Buffer.from(
        tekst.replace(/\s*>>\s*endobj\s*$/, ` /Lang (${taal}) >>\nendobj\n`),
        "latin1"
      );
    } else {
      parts.push({
        number,
        bytes: Buffer.from(`${number} 0 obj\n${dict.slice(0, -2)} /Lang (${taal}) >>\nendobj\n`, "latin1"),
      });
    }
  }
}

/** Bouwt de bytes die achter de bestaande PDF geplakt worden. */
function buildIncrementalUpdate(buffer, meta) {
  const fragmenten = meta.taalFragmenten ?? [];
  if (!meta.title && !meta.description && !meta.url && !meta.creator && !fragmenten.length) {
    return null;
  }

  const { xrefOffset, size, root, id } = readTrailer(buffer);
  const text = buffer.toString("latin1");
  const rootNumber = Number(root.match(/^(\d+)/)[1]);

  const infoNumber = size;
  const metadataNumber = size + 1;

  // Wat we niet zelf zetten, zoals Producer en CreationDate, nemen we
  // ongewijzigd over: het nieuwe object vervangt het oude volledig.
  const eigen = { Title: meta.title, Subject: meta.description, Creator: meta.creator };
  const entries = [
    ...Object.entries(eigen)
      .filter(([, value]) => value)
      .map(([key, value]) => `/${key} ${pdfString(value)}`),
    ...Object.entries(readInfoEntries(text, xrefOffset))
      .filter(([key]) => !(key in eigen))
      .map(([key, value]) => `/${key} ${value}`),
  ];

  const catalogStart = findObject(text, rootNumber);
  const catalogDict = catalogStart === -1 ? null : readDict(text, catalogStart);
  if (!catalogDict) {
    throw new Error(`Catalogusobject ${rootNumber} niet gevonden; mogelijk een object-stream.`);
  }
  const catalog = catalogDict.includes("/Metadata")
    ? catalogDict.replace(/\/Metadata\s+\d+\s+\d+\s+R/, `/Metadata ${metadataNumber} 0 R`)
    : `${catalogDict.slice(0, -2)} /Metadata ${metadataNumber} 0 R >>`;

  // PDF/UA 7.1-5: Chromium tagt <strong> en <em> als structuurtypen die de
  // PDF-standaard niet kent. Zonder RoleMap naar een standaardtype zakt elk
  // document op deze regel.
  const structNumber = Number((catalogDict.match(/\/StructTreeRoot\s+(\d+)\s+\d+\s+R/) || [])[1]);
  let structPart = null;
  if (structNumber) {
    const structStart = findObject(text, structNumber);
    const structDict = structStart === -1 ? null : readDict(text, structStart);
    if (structDict && !structDict.includes("/RoleMap")) {
      const metRoleMap = `${structDict.slice(0, -2)} /RoleMap << /Strong /Span /Em /Span >> >>`;
      structPart = {
        number: structNumber,
        bytes: Buffer.from(`${structNumber} 0 obj\n${metRoleMap}\nendobj\n`, "latin1"),
      };
    }
  }

  // PDF/UA 7.18.1-2 en 7.18.5-2: een linkannotatie moet een beschrijving hebben,
  // en Chromium schrijft die niet.
  //
  // Zoeken vanuit de annotatie terug naar zijn objectkop vindt ook cijferparen
  // binnen inhoudsstromen, en één regex over de hele dictionary kost
  // exponentiële tijd. Vandaar de gang langs de objecten zelf.
  const linkParts = [];
  for (const kop of text.matchAll(/(?:^|[\r\n])(\d+)\s+\d+\s+obj\b/g)) {
    const begin = kop.index + kop[0].length;
    const einde = text.indexOf("endobj", begin);
    if (einde === -1) continue;
    const dict = text.slice(begin, einde).trim();
    if (!dict.startsWith("<<") || !dict.endsWith(">>")) continue;
    if (!/\/Subtype\s*\/Link\b/.test(dict) || dict.includes("/Contents")) continue;
    const uri = dict.match(/\/URI\s*\(([^)]*)\)/);
    // Een verwijzing binnen het document draagt geen URI maar een naam, die uit
    // de kop is afgeleid. Daar valt een leesbare beschrijving uit te maken.
    const dest = dict.match(/\/Dest\s*\/([^\s/\]>]+)/);
    let beschrijving;
    if (uri) {
      beschrijving = uri[1];
    } else if (dest) {
      const woorden = decodeURIComponent(dest[1]).replace(/^\d+-/, "").replace(/-/g, " ");
      beschrijving = `Verwijzing naar ${woorden}`;
    } else {
      continue;
    }
    linkParts.push({
      number: Number(kop[1]),
      bytes: Buffer.from(
        `${kop[1]} 0 obj\n${dict.slice(0, -2)} /Contents ${pdfString(beschrijving)} >>\nendobj\n`,
        "latin1"
      ),
    });
  }

  const origineel = objectDictionaries(text);
  const objecten = buildFiguurObjecten(origineel);
  const { parts: lijstParts, volgendNummer } = buildLijstParts(text, objecten, size + 2);
  const figuurParts = objecten
    .filter((object, i) => object !== origineel[i])
    .filter((object) => !lijstParts.some((p) => p.number === object.nummer))
    .map((object) => ({
      number: object.nummer,
      bytes: Buffer.from(`${object.nummer} 0 obj\n${object.dict}\nendobj\n`, "latin1"),
    }));
  const paginaParts = buildPaginaParts(text, objecten);
  const hoogsteNummer = Math.max(volgendNummer - 1, metadataNumber);

  const xmp = Buffer.from(buildXmp(meta), "utf8");
  const parts = [
    {
      number: infoNumber,
      bytes: Buffer.from(`${infoNumber} 0 obj\n<< ${entries.join(" ")} >>\nendobj\n`, "latin1"),
    },
    {
      number: metadataNumber,
      bytes: Buffer.concat([
        Buffer.from(
          `${metadataNumber} 0 obj\n<< /Type /Metadata /Subtype /XML ` +
            `/Length ${xmp.length} >>\nstream\n`,
          "latin1"
        ),
        xmp,
        Buffer.from("\nendstream\nendobj\n", "latin1"),
      ]),
    },
    {
      number: rootNumber,
      bytes: Buffer.from(`${rootNumber} 0 obj\n${catalog}\nendobj\n`, "latin1"),
    },
    ...(structPart ? [structPart] : []),
    ...linkParts,
    ...lijstParts,
    ...figuurParts,
    ...paginaParts,
  ];

  if (fragmenten.length) {
    if (!structNumber) throw new Error("Geen StructTreeRoot; de taalfragmenten kunnen nergens heen.");
    pasTaalToe(parts, buildTaalParts(text, objecten, structNumber, fragmenten));
  }

  const prefix = buffer.subarray(-1).toString("latin1") === "\n" ? "" : "\n";
  let offset = buffer.length + prefix.length;
  for (const part of parts) {
    part.offset = offset;
    offset += part.bytes.length;
  }

  const trailer =
    `trailer\n<< /Size ${hoogsteNummer + 1} /Root ${root} ` +
    `/Info ${infoNumber} 0 R${id ? ` /ID ${id}` : ""} /Prev ${xrefOffset} >>\n` +
    `startxref\n${offset}\n%%EOF\n`;

  return Buffer.concat([
    Buffer.from(prefix, "latin1"),
    ...parts.map((part) => part.bytes),
    Buffer.from(`xref\n${xrefSections(parts)}${trailer}`, "latin1"),
  ]);
}

/** Leest de Info-dictionary terug via de nieuwste trailer. */
function readPdfMetadata(buffer) {
  const text = buffer.toString("latin1");
  const { xrefOffset } = readTrailer(buffer);

  const result = {};
  for (const [key, value] of Object.entries(readInfoEntries(text, xrefOffset))) {
    result[key] = decodePdfString(value);
  }
  return result;
}

/** Leest het XMP-pakket waar de catalogus naar verwijst. */
function readXmp(buffer) {
  const text = buffer.toString("latin1");
  const { root } = readTrailer(buffer);
  const rootNumber = Number(root.match(/^(\d+)/)[1]);

  const catalogStart = findObject(text, rootNumber);
  const catalogDict = catalogStart === -1 ? null : readDict(text, catalogStart);
  const metadataNumber = catalogDict?.match(/\/Metadata\s+(\d+)\s+\d+\s+R/)?.[1];
  if (!metadataNumber) return null;

  const start = findObject(text, metadataNumber);
  if (start === -1) return null;

  const streamStart = text.indexOf("stream\n", start) + "stream\n".length;
  const streamEnd = text.indexOf("\nendstream", streamStart);
  return buffer.subarray(streamStart, streamEnd).toString("utf8");
}

/** Schrijft de eigenschappen in het bestand op `path`. */
function setPdfMetadata(path, meta) {
  const buffer = readFileSync(path);
  const update = buildIncrementalUpdate(buffer, meta);
  if (update) writeFileSync(path, Buffer.concat([buffer, update]));
}

export {
  setPdfMetadata,
  buildIncrementalUpdate,
  buildLijstParts,
  buildFiguurObjecten,
  buildPaginaParts,
  buildTaalParts,
  objectDictionaries,
  readPdfMetadata,
  readXmp,
  buildXmp,
  pdfString,
};
