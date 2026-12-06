import { useCallback, useEffect, useState } from "react";

import { MeetingKarte, type MeetingKurz } from "./MeetingKarte";
import { Post, type PostStand } from "./Post";
import { Vorgaenge } from "./Vorgaenge";
import { frage } from "./server";

/** Die Seite „Post“ (Entscheidung 045): Termine von heute, Mails, die warten, und was im Blick ist. Vorher stand das auf der Übersicht. */
export function Postseite({ schluessel, zurueck, geaendert }: { schluessel: string; zurueck: () => void; geaendert: () => void }) {
  const [post, setPost] = useState<PostStand | null>(null);
  const lade = useCallback(() => { frage<PostStand>("/post", { schluessel }).then(setPost, () => undefined); }, [schluessel]);
  useEffect(lade, [lade]);
  const ruhig = post?.verbunden && !(post.termine?.length || post.mails_warten_auf_antwort?.length || post.neu_im_postfach?.length || post.du_wartest_auf_antwort?.length);
  return (
    <main className="seite mitleiste">
      <div className="kopfzeile nurhandy"><span className="etikett">Post</span><button className="schlicht" type="button" onClick={zurueck}>Zurück</button></div>
      <h1 className="links">Post</h1>
      {post && !post.verbunden && <p className="leise">Noch kein Postfach verbunden. Das geht unter „Anbindungen“.</p>}
      {ruhig && <p className="leise">Alles ruhig: keine Termine heute und keine Mail, die auf dich wartet.</p>}
      <Post stand={post} entwirf={async (mailId, art, anlass) => {
        const meldung = await frage("/post/entwuerfe", { methode: "POST", daten: { mail_id: mailId, art, anlass }, schluessel })
          .then(() => "", (grund: Error) => grund.message || "Der Entwurf ließ sich nicht starten.");
        lade();
        geaendert();
        return meldung;
      }} imBlick={async (mailId) => {
        await frage("/post/vorgaenge", { methode: "POST", daten: { mail_id: mailId }, schluessel }).catch(() => undefined);
        lade();
      }} />
      <Vorgaenge schluessel={schluessel} vorgaenge={post?.vorgaenge ?? []} geaendert={lade} />
    </main>
  );
}

type Meetings = { schluessel: string; zurueck: () => void; nacherzaehlen: (bekannt: string[]) => void; oeffne: (id: string) => void; mithoeren: (quelle: "vor_ort" | "rechner") => void };

/** Die Seite „Meetings“: mithören, nacherzählen und die letzten Meetings. */
export function Meetingseite({ schluessel, zurueck, nacherzaehlen, oeffne, mithoeren }: Meetings) {
  const [stand, setStand] = useState<{ meetings: MeetingKurz[]; quellen: string[] }>({ meetings: [], quellen: [] });
  useEffect(() => { frage<{ meetings: MeetingKurz[]; quellen: string[] }>("/meetings", { schluessel }).then(setStand, () => undefined); }, [schluessel]);
  return (
    <main className="seite mitleiste">
      <div className="kopfzeile nurhandy"><span className="etikett">Meetings</span><button className="schlicht" type="button" onClick={zurueck}>Zurück</button></div>
      <h1 className="links">Meetings</h1>
      <MeetingKarte schluessel={schluessel} meetings={stand.meetings} quellen={stand.quellen} nacherzaehlen={() => nacherzaehlen(stand.meetings.map((m) => m.id))}
        oeffne={oeffne} mithoeren={mithoeren} />
    </main>
  );
}
