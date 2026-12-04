/** Ton im Browser: Mikrofon aufnehmen und die Antwort abspielen.
 *
 *  Es gibt eine einzige Tonanlage für beides. Sie wird einmal aufgebaut und
 *  danach nur pausiert, weil Auf- und Abbau die Seite kurz anhalten.
 */

export const MIKROFON_RATE = 16000;
const STUECK = 1280; // 80 Millisekunden bei 16.000 Werten pro Sekunde

/** Rechnet Ton auf eine andere Abtastrate um. Beim Verkleinern wird gemittelt. */
export function rechneUm(werte: Float32Array, von: number, nach: number): Float32Array {
  if (von === nach) return werte;
  const schritt = von / nach;
  const laenge = Math.floor(werte.length / schritt);
  const ergebnis = new Float32Array(laenge);
  for (let i = 0; i < laenge; i++) {
    const anfang = Math.floor(i * schritt);
    const ende = Math.max(anfang + 1, Math.min(werte.length, Math.floor((i + 1) * schritt)));
    let summe = 0;
    for (let j = anfang; j < ende; j++) summe += werte[j];
    ergebnis[i] = summe / (ende - anfang);
  }
  return ergebnis;
}

/** Mittlere Lautstärke eines Stücks Ton, 0 bis 1. */
export function lautstaerke(werte: Float32Array): number {
  if (werte.length === 0) return 0;
  let summe = 0;
  for (let i = 0; i < werte.length; i++) summe += werte[i] * werte[i];
  return Math.sqrt(summe / werte.length);
}

/** Wie viele Buchstaben zum Zeitpunkt jetzt gesprochen sind, gleichmäßig innerhalb jedes Stücks. */
export function zeichenZurZeit(abschnitte: { beginn: number; ende: number; von: number; bis: number }[], jetzt: number): number {
  let zeichen = 0;
  for (const stueck of abschnitte) {
    if (jetzt >= stueck.ende) zeichen = stueck.bis;
    else if (jetzt > stueck.beginn) {
      return stueck.von + ((stueck.bis - stueck.von) * (jetzt - stueck.beginn)) / (stueck.ende - stueck.beginn);
    } else break;
  }
  return zeichen;
}

/** Wandelt Kommazahlen von -1 bis 1 in 16-Bit-Werte. */
export function zu16Bit(werte: Float32Array): Int16Array {
  const ergebnis = new Int16Array(werte.length);
  for (let i = 0; i < werte.length; i++) {
    const wert = Math.max(-1, Math.min(1, werte[i]));
    ergebnis[i] = wert < 0 ? wert * 0x8000 : wert * 0x7fff;
  }
  return ergebnis;
}

/** Zwei gleich lange Stücke werden zu einem Stück mit zwei Kanälen: links, rechts, links, rechts … */
export function verschraenke(links: Int16Array, rechts: Int16Array): Int16Array {
  const ergebnis = new Int16Array(links.length * 2);
  for (let i = 0; i < links.length; i++) {
    ergebnis[2 * i] = links[i];
    ergebnis[2 * i + 1] = rechts[i] ?? 0;
  }
  return ergebnis;
}

/** Paart die Stücke zweier Quellen zu Ton mit getrennten Kanälen. Schweigt eine Seite länger, läuft die andere mit Stille weiter. */
export class Paarer {
  private warten: [Int16Array[], Int16Array[]] = [[], []];
  constructor(private beiTon: (ton: Int16Array) => void, private geduld = 6) {}

  nimm(seite: 0 | 1, ton: Int16Array): void {
    const [links, rechts] = this.warten;
    this.warten[seite].push(ton);
    while (links.length > 0 && rechts.length > 0) this.beiTon(verschraenke(links.shift()!, rechts.shift()!));
    const voll = this.warten[seite];
    while (voll.length > this.geduld) {
      const stueck = voll.shift()!;
      const stille = new Int16Array(stueck.length);
      this.beiTon(seite === 0 ? verschraenke(stueck, stille) : verschraenke(stille, stueck));
    }
  }
}

const SAMMLER = `
class Sammler extends AudioWorkletProcessor {
  constructor() { super(); this.puffer = new Float32Array(2048); this.fuellstand = 0; }
  process(eingang) {
    const kanal = eingang[0] && eingang[0][0];
    if (!kanal) return true;
    this.puffer.set(kanal, this.fuellstand);
    this.fuellstand += kanal.length;
    if (this.fuellstand >= 1920) {
      this.port.postMessage(this.puffer.slice(0, this.fuellstand));
      this.fuellstand = 0;
    }
    return true;
  }
}
registerProcessor("sammler", Sammler);
`;

const PRUEFE_STILLE_NACH_MS = 2000;
const PRUEFE_BELEGT_NACH_MS = 3500;

/** Ob ein Anruf (WhatsApp, Telefon) das Mikrofon hat: Spur stumm, Ton der Seite „unterbrochen“ oder gar kein Signal. */
export function mikrofonBelegt(spurStumm: boolean, kontextZustand: string, spitze: number | null): boolean {
  return spurStumm || kontextZustand === "interrupted" || (spitze !== null && istStille(spitze));
}

/** Echte Stille: nicht leise, sondern gar kein Signal. Ein offenes Mikrofon rauscht immer ein wenig. */
export function istStille(spitze: number): boolean {
  return spitze < 0.0004;
}

export const OHNE_TON = "Es wurde kein Ton geteilt. Wähle beim Teilen den Tab mit dem Meeting und setze den Haken bei „Tab-Audio teilen“.";

/** Ob dieser Browser den Ton eines Tabs teilen kann: am Rechner in Chrome oder Edge. */
export function kannRechnerTon(navi: { userAgent: string; mediaDevices?: { getDisplayMedia?: unknown } } = navigator): boolean {
  const mobil = /Android|iPhone|iPad|iPod|Mobile/i.test(navi.userAgent);
  const chromium = /Chrome\//.test(navi.userAgent);
  return !mobil && chromium && typeof navi.mediaDevices?.getDisplayMedia === "function";
}

export class Tonanlage {
  private kontext: AudioContext | null = null;
  private sammlerBereit: Promise<void> | null = null;
  private strom: MediaStream | null = null;
  private quelle: MediaStreamAudioSourceNode | null = null;
  private rechnerStrom: MediaStream | null = null;
  private rechnerQuelle: MediaStreamAudioSourceNode | null = null;
  private rechnerKnoten: AudioWorkletNode | null = null;
  private knoten: AudioWorkletNode | null = null;
  private naechster = 0;
  private laufend = new Set<AudioBufferSourceNode>();
  private messer: AnalyserNode | null = null;
  private messwerte = new Float32Array(512);
  private mikrofonPegel = 0;
  private spitze = 0;
  private antwortBeginn = 0;
  /** Je Stück Ton: wann es läuft und bis zu welchem Buchstaben des Textes es reicht. */
  private abschnitte: { beginn: number; ende: number; von: number; bis: number }[] = [];
  rateAntwort = 24000;

  /** Muss direkt im Tippen aufgerufen werden, sonst bleibt der Ton in Safari stumm. */
  wecke(): void {
    if (!this.kontext) {
      this.kontext = new AudioContext();
      this.messer = this.kontext.createAnalyser();
      this.messer.fftSize = 512;
      this.messer.connect(this.kontext.destination);
      const adresse = URL.createObjectURL(new Blob([SAMMLER], { type: "application/javascript" }));
      this.sammlerBereit = this.kontext.audioWorklet.addModule(adresse).then(() => URL.revokeObjectURL(adresse));
    }
    void this.kontext.resume();
  }

  private async oeffneMikrofon(raum: boolean): Promise<void> {
    this.quelle?.disconnect();
    this.strom?.getTracks().forEach((spur) => spur.stop());
    this.strom = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: !raum, noiseSuppression: !raum, autoGainControl: true, channelCount: 1 },
    });
    this.quelle = this.kontext!.createMediaStreamSource(this.strom);
    this.quelle.connect(this.knoten!);
  }

  /**
   * raum: Das Handy liegt auf dem Tisch und soll alle im Raum hören, auch die weiter weg. Dafür werden
   * Echo- und Rauschunterdrückung ausgeschaltet. Manche Browser (Safari) liefern damit nur Stille.
   * Kommt in den ersten Sekunden gar nichts an, wird das Mikrofon deshalb mit den üblichen Einstellungen neu geöffnet.
   */
  async starteMikrofon(beiTon: (ton: Int16Array) => void, raum = false, beiBelegt?: (belegt: boolean) => void): Promise<void> {
    this.wecke();
    const kontext = this.kontext!;
    await this.sammlerBereit;
    this.knoten = new AudioWorkletNode(kontext, "sammler");
    this.spitze = 0;
    this.knoten.port.onmessage = this.stueckle(kontext.sampleRate, beiTon, (pegel) => {
      this.mikrofonPegel = pegel;
      this.spitze = Math.max(this.spitze, pegel);
    });
    await this.oeffneMikrofon(raum);
    if (beiBelegt) this.beobachte(kontext, beiBelegt);
    if (raum) {
      const knoten = this.knoten;
      window.setTimeout(() => {
        if (this.knoten === knoten && istStille(this.spitze)) void this.oeffneMikrofon(false).catch(() => undefined);
      }, PRUEFE_STILLE_NACH_MS);
    }
  }

  /** Macht aus dem, was ein Sammler liefert, gleich lange Stücke in der Rate des Servers. */
  private stueckle(rate: number, beiTon: (ton: Int16Array) => void, beiPegel?: (pegel: number) => void) {
    let puffer = new Float32Array(0);
    return (ereignis: MessageEvent<Float32Array>) => {
      beiPegel?.(lautstaerke(ereignis.data));
      const neu = rechneUm(ereignis.data, rate, MIKROFON_RATE);
      const zusammen = new Float32Array(puffer.length + neu.length);
      zusammen.set(puffer);
      zusammen.set(neu, puffer.length);
      puffer = zusammen;
      while (puffer.length >= STUECK) {
        beiTon(zu16Bit(puffer.subarray(0, STUECK)));
        puffer = puffer.slice(STUECK);
      }
    };
  }

  /** Meldet, wenn ein Anruf das Mikrofon übernimmt oder wieder freigibt. */
  private beobachte(kontext: AudioContext, beiBelegt: (belegt: boolean) => void): void {
    const spur = this.strom?.getAudioTracks()[0];
    const pruefe = (spitze: number | null) => beiBelegt(mikrofonBelegt(Boolean(spur?.muted), kontext.state, spitze));
    if (spur) {
      spur.onmute = () => beiBelegt(true);
      spur.onunmute = () => pruefe(null);
      spur.onended = () => beiBelegt(true);
    }
    kontext.onstatechange = () => pruefe(null);
    pruefe(null);
    const knoten = this.knoten;
    window.setTimeout(() => { if (this.knoten === knoten) pruefe(this.spitze); }, PRUEFE_BELEGT_NACH_MS);
  }

  /**
   * Für Online-Meetings: nimmt den Ton eines geteilten Tabs oder Bildschirms zusammen mit dem Mikrofon auf.
   * Der Browser fragt, was geteilt werden soll. Ohne geteilten Ton gibt es einen Fehler mit Erklärung.
   * beiEnde wird gerufen, wenn das Teilen im Browser beendet wird.
   * getrennt: Der Ton kommt mit zwei Kanälen, links das Mikrofon, rechts der Tab. So ist sicher, wer was gesagt hat.
   */
  async starteRechnerTon(beiTon: (ton: Int16Array) => void, beiEnde: () => void, getrennt = false): Promise<void> {
    this.wecke();
    const geteilt = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
    if (geteilt.getAudioTracks().length === 0) {
      geteilt.getTracks().forEach((spur) => spur.stop());
      throw new Error(OHNE_TON);
    }
    this.rechnerStrom = geteilt;
    geteilt.getTracks().forEach((spur) => spur.addEventListener("ended", beiEnde, { once: true }));
    const paarer = getrennt ? new Paarer(beiTon) : null;
    try {
      await this.starteMikrofon(paarer ? (ton) => paarer.nimm(0, ton) : beiTon);
    } catch (grund) {
      geteilt.getTracks().forEach((spur) => spur.stop());
      this.rechnerStrom = null;
      throw grund;
    }
    // Beide Quellen laufen in denselben Sammler und werden dort zu einem Ton.
    this.rechnerQuelle = this.kontext!.createMediaStreamSource(new MediaStream(geteilt.getAudioTracks()));
    if (!paarer) {
      this.rechnerQuelle.connect(this.knoten!);
      return;
    }
    // Getrennt: Der Tab bekommt seinen eigenen Sammler und wird zum rechten Kanal.
    this.rechnerKnoten = new AudioWorkletNode(this.kontext!, "sammler");
    this.rechnerKnoten.port.onmessage = this.stueckle(this.kontext!.sampleRate, (ton) => paarer.nimm(1, ton));
    this.rechnerQuelle.connect(this.rechnerKnoten);
  }

  /** Hängt ein Stück Ton lückenlos an das bisher Gespielte an. */
  spiele(daten: ArrayBuffer, zeichenBis: number | null = null): void {
    const kontext = this.kontext;
    const werte = new Int16Array(daten, 0, Math.floor(daten.byteLength / 2));
    if (!kontext || werte.length === 0) return;
    const puffer = kontext.createBuffer(1, werte.length, this.rateAntwort);
    const kanal = puffer.getChannelData(0);
    for (let i = 0; i < werte.length; i++) kanal[i] = werte[i] / 0x8000;
    const quelle = kontext.createBufferSource();
    quelle.buffer = puffer;
    quelle.connect(this.messer ?? kontext.destination);
    if (this.naechster <= kontext.currentTime) this.antwortBeginn = kontext.currentTime + 0.03;
    this.naechster = Math.max(this.naechster, kontext.currentTime + 0.03);
    quelle.start(this.naechster);
    if (zeichenBis !== null) {
      const von = this.abschnitte.length ? this.abschnitte[this.abschnitte.length - 1].bis : 0;
      this.abschnitte.push({ beginn: this.naechster, ende: this.naechster + puffer.duration, von, bis: Math.max(von, zeichenBis) });
    }
    this.naechster += puffer.duration;
    this.laufend.add(quelle);
    quelle.onended = () => this.laufend.delete(quelle);
  }

  /** Wie laut gerade gesprochen wird, je 0 bis 1: am Mikrofon und in der Antwort. */
  pegel(): { mikrofon: number; antwort: number } {
    let antwort = 0;
    if (this.messer && this.laufend.size > 0) {
      this.messer.getFloatTimeDomainData(this.messwerte);
      antwort = lautstaerke(this.messwerte);
    }
    return { mikrofon: this.mikrofonPegel, antwort };
  }

  /** Welcher Anteil der bisher erhaltenen Antwort schon zu hören war, 0 bis 1. */
  fortschritt(): number {
    const kontext = this.kontext;
    if (!kontext || this.naechster <= this.antwortBeginn) return 0;
    return Math.max(0, Math.min(1, (kontext.currentTime - this.antwortBeginn) / (this.naechster - this.antwortBeginn)));
  }

  /** Bis zu welchem Buchstaben die Antwort gerade gesprochen ist. null, wenn der Anbieter das nicht meldet. */
  gesprocheneZeichen(): number | null {
    const kontext = this.kontext;
    if (!kontext || this.abschnitte.length === 0) return null;
    return zeichenZurZeit(this.abschnitte, kontext.currentTime);
  }

  /** Eine neue Antwort beginnt: Die Marken der alten gelten nicht mehr. */
  neueAntwort(): void {
    this.abschnitte = [];
  }

  /** Sofort still, zum Beispiel wenn man dem Assistenten ins Wort fällt. */
  stopp(): void {
    this.laufend.forEach((quelle) => {
      try {
        quelle.stop();
      } catch {
        /* schon zu Ende */
      }
    });
    this.laufend.clear();
    this.naechster = 0;
    this.antwortBeginn = 0;
  }

  /** Gespräch zu Ende: Mikrofon aus, Anlage nur pausieren statt abbauen. */
  ruhe(): void {
    this.stopp();
    this.quelle?.disconnect();
    this.knoten?.disconnect();
    this.strom?.getTracks().forEach((spur) => spur.stop());
    this.rechnerQuelle?.disconnect();
    this.rechnerKnoten?.disconnect();
    this.rechnerKnoten = null;
    this.rechnerStrom?.getTracks().forEach((spur) => spur.stop());
    this.rechnerQuelle = null;
    this.rechnerStrom = null;
    this.quelle = null;
    this.knoten = null;
    this.strom = null;
    this.mikrofonPegel = 0;
    void this.kontext?.suspend();
  }
}
