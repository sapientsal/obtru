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

/** Wandelt Kommazahlen von -1 bis 1 in 16-Bit-Werte. */
export function zu16Bit(werte: Float32Array): Int16Array {
  const ergebnis = new Int16Array(werte.length);
  for (let i = 0; i < werte.length; i++) {
    const wert = Math.max(-1, Math.min(1, werte[i]));
    ergebnis[i] = wert < 0 ? wert * 0x8000 : wert * 0x7fff;
  }
  return ergebnis;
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

export class Tonanlage {
  private kontext: AudioContext | null = null;
  private sammlerBereit: Promise<void> | null = null;
  private strom: MediaStream | null = null;
  private quelle: MediaStreamAudioSourceNode | null = null;
  private knoten: AudioWorkletNode | null = null;
  private naechster = 0;
  private laufend = new Set<AudioBufferSourceNode>();
  rateAntwort = 24000;

  /** Muss direkt im Tippen aufgerufen werden, sonst bleibt der Ton in Safari stumm. */
  wecke(): void {
    if (!this.kontext) {
      this.kontext = new AudioContext();
      const adresse = URL.createObjectURL(new Blob([SAMMLER], { type: "application/javascript" }));
      this.sammlerBereit = this.kontext.audioWorklet.addModule(adresse).then(() => URL.revokeObjectURL(adresse));
    }
    void this.kontext.resume();
  }

  async starteMikrofon(beiTon: (ton: Int16Array) => void): Promise<void> {
    this.wecke();
    const kontext = this.kontext!;
    this.strom = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    await this.sammlerBereit;
    this.knoten = new AudioWorkletNode(kontext, "sammler");
    const rate = kontext.sampleRate;
    let puffer = new Float32Array(0);
    this.knoten.port.onmessage = (ereignis: MessageEvent<Float32Array>) => {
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
    this.quelle = kontext.createMediaStreamSource(this.strom);
    this.quelle.connect(this.knoten);
  }

  /** Hängt ein Stück Ton lückenlos an das bisher Gespielte an. */
  spiele(daten: ArrayBuffer): void {
    const kontext = this.kontext;
    const werte = new Int16Array(daten, 0, Math.floor(daten.byteLength / 2));
    if (!kontext || werte.length === 0) return;
    const puffer = kontext.createBuffer(1, werte.length, this.rateAntwort);
    const kanal = puffer.getChannelData(0);
    for (let i = 0; i < werte.length; i++) kanal[i] = werte[i] / 0x8000;
    const quelle = kontext.createBufferSource();
    quelle.buffer = puffer;
    quelle.connect(kontext.destination);
    this.naechster = Math.max(this.naechster, kontext.currentTime + 0.03);
    quelle.start(this.naechster);
    this.naechster += puffer.duration;
    this.laufend.add(quelle);
    quelle.onended = () => this.laufend.delete(quelle);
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
  }

  /** Gespräch zu Ende: Mikrofon aus, Anlage nur pausieren statt abbauen. */
  ruhe(): void {
    this.stopp();
    this.quelle?.disconnect();
    this.knoten?.disconnect();
    this.strom?.getTracks().forEach((spur) => spur.stop());
    this.quelle = null;
    this.knoten = null;
    this.strom = null;
    void this.kontext?.suspend();
  }
}
