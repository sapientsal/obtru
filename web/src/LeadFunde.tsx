import { type ReactNode } from "react";

import { type Auftrag, type Fund, gebietText, kostenText, type Person, quellenText, type Stand, statusText, STUFE, tagText, type Tue } from "./leadtexte";
import { vorWann } from "./texte";

/** Eine zuständige Person: Name, Rolle, Nummer und Adresse, jeweils mit dem Hinweis, ob das Programm sie auf der Seite gefunden hat. */
export function PersonZeile({ person: p, stand, tue }: { person: Person; stand?: Stand; tue?: Tue }) {
  const darfFragen = stand?.handynummern.an && tue && p.name_geprueft && (p.handy_stand === "" || p.handy_stand === "nichts" || p.handy_stand === "fehler");
  return (
    <span className="leise">
      <strong>{p.name}</strong>{[p.rolle, p.abteilung].filter(Boolean).length > 0 && ` · ${[p.rolle, p.abteilung].filter(Boolean).join(", ")}`}
      {!p.name_geprueft && <> <span className="chip grau">Name nicht geprüft</span></>}
      {p.telefon && <><br />{p.telefon}{p.telefon_geprueft ? "" : " (nicht geprüft)"}</>}
      {p.email && <><br />{p.email} {p.email_stufe === "vermutet" && <span className="chip warn">vermutet</span>}</>}
      {p.handy && <><br />Handy: {p.handy} <span className="chip grau">vom Datenanbieter</span></>}
      {p.handy_stand === "laeuft" && <><br />Obtru fragt die Handynummer an …</>}
      {p.handy_stand === "nichts" && <><br />Keine Handynummer gefunden.</>}
      {darfFragen && <><br /><button className="schlicht" type="button" onClick={() => void tue(`/leads/kontakte/${p.id}/handynummer`)}>
        Handynummer anfragen · {stand.handynummern.kosten}</button></>}
    </span>
  );
}

/** Was die Kontakt-Recherche zu einer Firma ergab, oder der Knopf, sie zu starten. */
export function Kontakt({ fund: f, stand, tue }: { fund: Fund; stand: Stand; tue: Tue }) {
  if (f.art !== "firma") return null;
  if (f.kontakt_stand === "laeuft") return <span className="leise" role="status">Obtru sucht gerade, wer zuständig ist …</span>;
  const suche = (text: string) => <button type="button" onClick={() => void tue(`/leads/funde/${f.id}/kontakt`)}>{text}</button>;
  if (f.kontakt_stand === "") return suche(`Kontakt suchen · ${stand.kontakt_kosten}`);
  return (<>
    {f.kontakt_stand === "nichts" && <span className="leise">Keinen Kontakt gefunden.</span>}
    {f.kontakt_stand === "fehler" && <span className="leise">Die Kontaktsuche hat nicht geklappt.</span>}
    {f.zentrale && <span className="leise">Zentrale: {f.zentrale}{f.zentrale_geprueft ? "" : " (nicht geprüft)"}</span>}
    {f.kontakte.map((p) => <PersonZeile key={p.id} person={p} stand={stand} tue={tue} />)}
    {f.kontakt_stand !== "gefunden" && suche("Noch einmal suchen")}
  </>);
}

/** Ein Fund: Firma oder Ort, warum jetzt, die Quellen mit Datum und Zitat, und was man damit tun kann. */
export function FundKarte({ fund: f, stand, tue, kinder }: { fund: Fund; stand: Stand; tue: Tue; kinder?: ReactNode }) {
  const [wort, farbe] = STUFE[f.stufe] ?? [f.stufe, "grau"];
  return (
    <div className="karte">
      <div className="kartenkopf"><strong className="termintitel">{f.name}</strong><span className={`chip ${farbe}`}>{wort}</span></div>
      <span className="leise">{[f.art === "ort" ? "Ort" : "Firma", f.ort, f.website].filter(Boolean).join(" · ")}</span>
      <span>{f.warum_jetzt}</span>
      {f.frist && <span className="chip gold">Frist: {tagText(f.frist)}</span>}
      {f.quellen.map((q) => (
        <span className="leise" key={q.url}>
          <a href={q.url} target="_blank" rel="noreferrer noopener">{quellenText(q)}</a>{q.geprueft ? " · Zitat geprüft" : " · Zitat nicht geprüft"}
          {q.zitat && <><br />„{q.zitat}“</>}
        </span>
      ))}
      <Kontakt fund={f} stand={stand} tue={tue} />
      {kinder ?? (
        <div className="knopfreihe zwei">
          <button type="button" onClick={() => void tue(`/leads/funde/${f.id}/verwerfen`)}>Passt nicht</button>
          {f.auf_liste_seit
            ? <button type="button" onClick={() => void tue(`/leads/funde/${f.id}/liste`, { an: false })}>Von der Anrufliste</button>
            : <button className="haupt klein" type="button" onClick={() => void tue(`/leads/funde/${f.id}/liste`, { an: true })}>Auf die Anrufliste</button>}
        </div>
      )}
    </div>
  );
}

/** Ein Suchplan als Karte: was gesucht wird, wo, die Knöpfe für das Ja und was daraus wurde. */
export function Suchplan({ auftrag: a, stand, tue }: { auftrag: Auftrag; stand: Stand; tue: Tue }) {
  const wartet = a.status === "entwurf";
  const funde = stand.funde.filter((f) => f.auftrag_id === a.id);
  const ohneKontakt = funde.filter((f) => f.art === "firma" && (f.kontakt_stand === "" || f.kontakt_stand === "fehler")).length;
  return (
    <div className={`karte ${wartet ? "jakarte" : ""}`}>
      <span className={`bereichsname ${wartet ? "gold" : ""}`}>Suchplan · {statusText(a, stand.stufen)} · {vorWann(a.erstellt_am)}</span>
      <strong className="termintitel">{a.auftrag.ziel}</strong>
      <span className="leise">Gebiet: {gebietText(a.auftrag)}</span>
      {a.auftrag.signale.length > 0 && (
        <span className="leise">Achtet auf: {a.auftrag.signale.map((s) => `${s.was} (höchstens ${s.tage} Tage alt)`).join("; ")}</span>
      )}
      {wartet && <span className="leise">Auf jeder Karte: {a.auftrag.pflichtfelder.map((f) => stand.felder[f] ?? f).join(", ")}</span>}
      {a.auftrag.ausschluesse.length > 0 && <span className="leise">Nicht gewünscht: {a.auftrag.ausschluesse.join("; ")}</span>}
      <details className="frueher" open={wartet || undefined}>
        <summary>Wo Obtru sucht ({a.plan.sucher.length} Stellen)</summary>
        {a.plan.sucher.map((s) => {
          const art = stand.quellenarten[s.quellenart];
          return (
            <div className="frueherzeile gilt" key={s.quellenart}>
              <span><strong>{art?.name ?? s.quellenart}</strong> {art?.ampel === "gelb" && <span className="chip grau">nur einzeln</span>}</span>
              {s.wozu && <span className="leise">{s.wozu}</span>}
              {s.anfragen.map((anfrage) => <span className="leise" key={anfrage}>„{anfrage}“</span>)}
            </div>
          );
        })}
      </details>
      {a.hinweise.map((h) => <span className="leise" key={h}>Hinweis: {h}</span>)}
      {wartet && (<>
        <div className="knopfreihe zwei">
          {Object.entries(stand.stufen).map(([kurz, s]) => (
            <button className={kurz === "gruendlich" ? "haupt klein" : ""} type="button" key={kurz} title={s.kurz}
              onClick={() => void tue(`/leads/auftraege/${a.id}/bestaetigen`, { stufe: kurz })}>{s.name} · {s.kosten}</button>
          ))}
        </div>
        <button className="schlicht" type="button" onClick={() => void tue(`/leads/auftraege/${a.id}/verwerfen`)}>Verwerfen</button>
      </>)}
      {a.status === "laeuft" && <span className="leise" role="status">Der Recherche-Agent sucht gerade. Das dauert ein paar Minuten, du kannst die Seite verlassen. Stoppen kannst du unter Agenten.</span>}
      {a.ergebnis && a.status !== "laeuft" && <span role="status">{a.ergebnis}{a.kosten_mikro > 0 && <span className="leise"> Kosten bisher: {kostenText(a.kosten_mikro)}</span>}</span>}
      {!wartet && a.status !== "laeuft" && (
        <div className="knopfreihe zwei">
          <button type="button" onClick={() => void tue(`/leads/auftraege/${a.id}/verwerfen`)}>Löschen</button>
          <button type="button" onClick={() => void tue(`/leads/auftraege/${a.id}/starten`)}>{a.status === "bestaetigt" ? "Suche starten" : "Noch einmal suchen"}</button>
        </div>
      )}
      {ohneKontakt > 1 && a.status !== "laeuft" && (
        <button type="button" onClick={() => void tue(`/leads/auftraege/${a.id}/kontakte`)}>Kontakte für {Math.min(ohneKontakt, 15)} Firmen suchen · {stand.kontakt_kosten}</button>
      )}
    </div>
  );
}
