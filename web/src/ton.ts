/** Ton im Browser: Mikrofon aufnehmen und die Antwort abspielen. */

export const MIKROFON_RATE = 16000;
const STUECK = 1280; // 80 Millisekunden bei 16.000 Werten pro Sekunde

/** Rechnet Ton auf eine andere Abtastrate um (einfache Zwischenwerte). */
export function rechneUm(werte: Float32Array, von: number, nach: number): Float32Array {
  if (von === nach) return werte;
  const laenge = Math.floor((werte.length * nach) / von);
  const ergebnis = new Float32Array(laenge);
  for (let i = 0; i < laenge; i++) {
    const stelle = (i * von) / nach;
    const links = Math.floor(stelle);
    const rechts = Math.min(links + 1, werte.length - 1);
    ergebnis[i] = werte[links] + (werte[rechts] - werte[links]) * (stelle - links);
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
  process(eingang) {
    const kanal = eingang[0] && eingang[0][0];
    if (kanal) this.port.postMessage(kanal.slice(0));
    return true;
  }
}
registerProcessor("sammler", Sammler);
`;

export class Mikrofon {
  private kontext: AudioContext | null = null;
  private strom: MediaStream | null = null;

  async starte(beiTon: (ton: Int16Array) => void): Promise<void> {
    this.strom = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    this.kontext = new AudioContext({ sampleRate: MIKROFON_RATE });
    const adresse = URL.createObjectURL(new Blob([SAMMLER], { type: "application/javascript" }));
    await this.kontext.audioWorklet.addModule(adresse);
    URL.revokeObjectURL(adresse);
    const knoten = new AudioWorkletNode(this.kontext, "sammler");
    const rate = this.kontext.sampleRate;
    let puffer = new Float32Array(0);
    knoten.port.onmessage = (ereignis: MessageEvent<Float32Array>) => {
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
    this.kontext.createMediaStreamSource(this.strom).connect(knoten);
  }

  stoppe(): void {
    this.strom?.getTracks().forEach((spur) => spur.stop());
    void this.kontext?.close();
    this.strom = null;
    this.kontext = null;
  }
}

export class Lautsprecher {
  private kontext: AudioContext;
  private naechster = 0;
  private laufend = new Set<AudioBufferSourceNode>();

  constructor(private rate: number) {
    this.kontext = new AudioContext();
  }

  /** Hängt ein Stück Ton lückenlos an das bisher Gespielte an. */
  spiele(daten: ArrayBuffer): void {
    const werte = new Int16Array(daten, 0, Math.floor(daten.byteLength / 2));
    if (werte.length === 0) return;
    const puffer = this.kontext.createBuffer(1, werte.length, this.rate);
    const kanal = puffer.getChannelData(0);
    for (let i = 0; i < werte.length; i++) kanal[i] = werte[i] / 0x8000;
    const quelle = this.kontext.createBufferSource();
    quelle.buffer = puffer;
    quelle.connect(this.kontext.destination);
    this.naechster = Math.max(this.naechster, this.kontext.currentTime + 0.03);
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

  schliesse(): void {
    this.stopp();
    void this.kontext.close();
  }
}
