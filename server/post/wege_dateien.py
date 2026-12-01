"""Die Adressen für die Dateien an einem Entwurf: ansehen, hochladen, aus der Mail beifügen, ausfüllen, unterschreiben."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from server.anbieter import tuer as anbieter
from server.anbindungen import tuer as anbindungen
from server.kern.tuer import aktuelles_konto, protokolliere
from server.post import anlagen, dateien, entwuerfe, faecher, formular, gmailfach

router = APIRouter(prefix="/entwuerfe/{entwurf_id}/dateien")
PNG = b"\x89PNG\r\n\x1a\n"
UNTERSCHRIFT_HOECHSTENS = 1024 * 1024


def zeige_datei(datei: dict) -> dict:
    befund = datei["formular"] or {}
    felder = [{"id": feld["id"], "bezeichnung": feld["bezeichnung"], "wert": befund.get("werte", {}).get(feld["id"], "")}
              for feld in befund.get("felder", [])] if befund.get("art") in ("felder", "flach") else []
    return {**{feld: datei[feld] for feld in ("id", "name", "typ", "herkunft", "groesse", "unterschrift_noetig", "unterschrieben", "hinweis")},
            "seiten": befund.get("seiten", 1), "felder": felder, "hat_unterschriftsfeld": datei["unterschrift_feld"] is not None,
            "vorschau": datei["typ"] == "application/pdf" or datei["typ"].startswith("image/")}


def _offener_entwurf(konto: dict, entwurf_id: UUID) -> dict:
    entwurf = entwuerfe.hole(konto, entwurf_id)
    if entwurf is None or entwurf["status"] not in ("offen", "fehler"):
        raise HTTPException(404, "Diesen Entwurf gibt es nicht mehr, oder er ist schon gesendet")
    return entwurf


def _datei(konto: dict, entwurf_id: UUID, datei_id: UUID) -> dict:
    datei = dateien.hole(konto, entwurf_id, datei_id)
    if datei is None:
        raise HTTPException(404, "Diese Datei gibt es nicht")
    return datei


def _halte_fest(konto: dict, aktion: str, entwurf_id: UUID, **mehr) -> None:
    protokolliere(konto["firma_id"], "post", aktion, konto["id"], einzelheiten={"entwurf": str(entwurf_id), **mehr})


@router.get("")
def liste(entwurf_id: UUID, konto: dict = Depends(aktuelles_konto)) -> list[dict]:
    return [zeige_datei(datei) for datei in dateien.liste(konto, entwurf_id)]


@router.get("/{datei_id}")
def herunterladen(entwurf_id: UUID, datei_id: UUID, konto: dict = Depends(aktuelles_konto)) -> Response:
    datei = _datei(konto, entwurf_id, datei_id)
    return Response(bytes(datei["daten"]), media_type=datei["typ"], headers={
        "Content-Disposition": "inline", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@router.get("/{datei_id}/vorschau")
async def vorschau(entwurf_id: UUID, datei_id: UUID, seite: int = 0, konto: dict = Depends(aktuelles_konto)) -> Response:
    """Eine Seite als Bild, damit man vor dem Senden sieht, was hinausgeht."""
    datei = await asyncio.to_thread(_datei, konto, entwurf_id, datei_id)
    if datei["typ"].startswith("image/"):
        return Response(bytes(datei["daten"]), media_type=datei["typ"], headers={"Cache-Control": "no-store"})
    if datei["typ"] != "application/pdf":
        raise HTTPException(415, "Für diese Datei gibt es keine Vorschau")
    try:
        bild = await asyncio.to_thread(formular.vorschau, bytes(datei["daten"]), seite)
    except Exception:
        raise HTTPException(422, "Dieses PDF lässt sich nicht anzeigen") from None
    return Response(bild, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.put("", status_code=201)
async def hochladen(entwurf_id: UUID, name: str, request: Request, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Eine eigene Datei anhängen. Der Inhalt kommt roh im Körper der Anfrage, der Name als Angabe in der Adresse."""
    await asyncio.to_thread(_offener_entwurf, konto, entwurf_id)
    daten = await request.body()
    try:
        nummer = await asyncio.to_thread(anlagen.haenge_an, konto, entwurf_id, name, request.headers.get("content-type", ""), daten, "hochgeladen")
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    await asyncio.to_thread(_halte_fest, konto, "datei_hochgeladen", entwurf_id, groesse=len(daten))
    return {"id": nummer}


class AusDerMail(BaseModel):
    anhang: str          # die Kennung des Anhangs bei Microsoft, aus der Liste der Anhänge der Mail


@router.post("/aus_der_mail", status_code=201)
async def aus_der_mail(entwurf_id: UUID, eingabe: AusDerMail, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Einen Anhang der ursprünglichen Mail mitschicken, zum Beispiel um ihn selbst auszufüllen und zu unterschreiben."""
    entwurf = await asyncio.to_thread(_offener_entwurf, konto, entwurf_id)
    bezug = await asyncio.to_thread(entwuerfe.bezugsmail, konto, entwurf["bezug_mail_id"]) if entwurf["bezug_mail_id"] else None
    anhang = next((a for a in (bezug or {}).get("anhaenge", []) if a["fremd_id"] == eingabe.anhang), None)
    if anhang is None:
        raise HTTPException(404, "Diesen Anhang hat die Mail nicht")
    zugang = None if gmailfach.ist(bezug["fremd_id"]) else await faecher.outlook_zugang(konto, await asyncio.to_thread(faecher.fuer_mail, konto, bezug))
    if zugang is None and not gmailfach.ist(bezug["fremd_id"]):
        raise HTTPException(409, "Das Postfach ist nicht verbunden oder die Anmeldung gilt nicht mehr")
    try:
        daten = (await gmailfach.anhang_inhalt(konto, bezug["fremd_id"], anhang["name"]) if zugang is None
                 else await anbieter.microsoft.anhang_inhalt(zugang, bezug["fremd_id"], anhang["fremd_id"]))
        nummer = await asyncio.to_thread(anlagen.haenge_an, konto, entwurf_id, anhang["name"], anhang["typ"], daten, "aus_der_mail")
    except anbieter.AnbieterFehler as fehler:
        raise HTTPException(502, str(fehler)) from None
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    await asyncio.to_thread(_halte_fest, konto, "datei_aus_der_mail", entwurf_id)
    return {"id": nummer}


class Aenderung(BaseModel):
    werte: dict[str, str] | None = None
    unterschrift_noetig: bool | None = None


@router.patch("/{datei_id}")
def aendern(entwurf_id: UUID, datei_id: UUID, eingabe: Aenderung, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Werte im Formular ändern (danach muss neu unterschrieben werden) oder sagen, ob eine Unterschrift nötig ist."""
    _offener_entwurf(konto, entwurf_id)
    _datei(konto, entwurf_id, datei_id)
    if eingabe.werte is not None:
        try:
            anlagen.fuelle_neu(konto, entwurf_id, datei_id, eingabe.werte)
        except ValueError as fehler:
            raise HTTPException(422, str(fehler)) from None
        _halte_fest(konto, "formular_geaendert", entwurf_id)
    if eingabe.unterschrift_noetig is not None:
        dateien.setze_noetig(konto, entwurf_id, datei_id, eingabe.unterschrift_noetig)
    return zeige_datei(_datei(konto, entwurf_id, datei_id))


@router.post("/{datei_id}/unterschrift")
async def unterschreiben(entwurf_id: UUID, datei_id: UUID, request: Request, seite: int | None = None, x: float | None = None,
                         y: float | None = None, konto: dict = Depends(aktuelles_konto)) -> dict:
    """Die Person hat in Obtru unterschrieben. Das Bild kommt roh als PNG. Es wird nicht gespeichert, nur eingesetzt."""
    await asyncio.to_thread(_offener_entwurf, konto, entwurf_id)
    bild = await request.body()
    if not bild.startswith(PNG) or len(bild) > UNTERSCHRIFT_HOECHSTENS:
        raise HTTPException(422, "Die Unterschrift muss als PNG-Bild kommen")
    stelle = {"seite": seite, "x": x, "y": y} if None not in (seite, x, y) else None
    try:
        await asyncio.to_thread(anlagen.unterschreibe, konto, entwurf_id, datei_id, bild, stelle)
    except LookupError as fehler:
        raise HTTPException(404, str(fehler)) from None
    except ValueError as fehler:
        raise HTTPException(422, str(fehler)) from None
    await asyncio.to_thread(_halte_fest, konto, "unterschrieben", entwurf_id, datei=str(datei_id))
    return zeige_datei(await asyncio.to_thread(_datei, konto, entwurf_id, datei_id))


@router.delete("/{datei_id}")
def entfernen(entwurf_id: UUID, datei_id: UUID, konto: dict = Depends(aktuelles_konto)) -> dict:
    _offener_entwurf(konto, entwurf_id)
    if not dateien.loesche(konto, entwurf_id, datei_id):
        raise HTTPException(404, "Diese Datei gibt es nicht")
    _halte_fest(konto, "datei_entfernt", entwurf_id)
    return {"status": "entfernt"}
