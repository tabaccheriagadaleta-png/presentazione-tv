import json
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0 Safari/537.36"
    ),
    "Accept-Language": "it-IT,it;q=0.9"
}

DATA_FILE = Path("data.json")

URL_MILLIONDAY = "https://www.totofortuna.it/estrazioni-millionday.php"
URL_LOTTO = "https://www.xamig.com/lotto/ultima-estrazione.php"
URL_SUPERENALOTTO = "https://www.superenalotto.it/archivio-estrazioni"
URL_SUPERWINFORLIFE = "https://www.winforlife.it/super/archivio-estrazioni"
URL_SIVINCETUTTO = "https://www.sivincetutto.it/archivio-estrazioni"
URL_VINCICASA = "https://www.vincicasa.it/archivio-estrazioni"
URL_EUROJACKPOT = "https://www.eurojackpot.it/archivio-estrazioni"

ADM_BASE = (
    "https://www.adm.gov.it/portale/monopoli/giochi/"
    "gioco-del-lotto/lotto_g/lotto_estr"
)

RUOTE = [
    "BARI",
    "CAGLIARI",
    "FIRENZE",
    "GENOVA",
    "MILANO",
    "NAPOLI",
    "PALERMO",
    "ROMA",
    "TORINO",
    "VENEZIA",
    "NAZIONALE"
]

SIMBOLI = {
    1: "Italia",
    2: "Mela",
    3: "Gatta",
    4: "Maiale",
    5: "Mano",
    6: "Luna",
    7: "Vaso",
    8: "Braghe",
    9: "Culla",
    10: "Fagioli",
    11: "Topi",
    12: "Soldato",
    13: "Rana",
    14: "Baule",
    15: "Ragazzo",
    16: "Naso",
    17: "Sfortuna",
    18: "Cerino",
    19: "Risata",
    20: "Festa",
    21: "Lupo",
    22: "Balestra",
    23: "Amo",
    24: "Pizza",
    25: "Natale",
    26: "Elmo",
    27: "Scala",
    28: "Ombrello",
    29: "Diamante",
    30: "Cacio",
    31: "Anguria",
    32: "Disco",
    33: "Elica",
    34: "Testa",
    35: "Uccello",
    36: "Nacchere",
    37: "Piano",
    38: "Pigna",
    39: "Forbici",
    40: "Quadro",
    41: "Buffone",
    42: "Caffè",
    43: "Funghi",
    44: "Prigione",
    45: "Rondine"
}


def carica_dati():
    if DATA_FILE.exists():
        return json.loads(
            DATA_FILE.read_text(encoding="utf-8")
        )

    return {}


def salva_dati(dati):
    DATA_FILE.write_text(
        json.dumps(
            dati,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


def giorno_italiano(data_str):
    dt = datetime.strptime(
        data_str,
        "%d/%m/%Y"
    )

    giorni = [
        "Lunedì",
        "Martedì",
        "Mercoledì",
        "Giovedì",
        "Venerdì",
        "Sabato",
        "Domenica"
    ]

    return giorni[dt.weekday()]


def get_json(url):
    risposta = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    print(
        "HTTP",
        risposta.status_code,
        url
    )

    risposta.raise_for_status()

    return risposta.json()


def get_text(url, params=None):
    risposta = requests.get(
        url,
        params=params,
        headers=HEADERS,
        timeout=30
    )

    print(
        "HTTP",
        risposta.status_code,
        risposta.url
    )

    risposta.raise_for_status()

    return risposta.text


# --------------------------------------------------
# MILLIONDAY
# --------------------------------------------------

def aggiorna_millionday(dati):
    """Legge le estrazioni MillionDAY da un archivio alternativo aggiornato."""
    try:
        html = get_text(URL_MILLIONDAY)
        soup = BeautifulSoup(html, "html.parser")
        estrazioni = []

        for riga in soup.find_all("tr"):
            testo = riga.get_text(" ", strip=True)
            m = re.search(
                r"^(\d{2}/\d{2}/\d{4})\s+(\d+)\b",
                testo
            )
            if not m:
                continue

            data_it = m.group(1)
            concorso = int(m.group(2))
            resto = testo[m.end():]
            numeri_riga = [
                int(x) for x in re.findall(r"\b\d{1,2}\b", resto)
            ]

            # Una riga valida deve contenere 5 numeri + 5 Extra.
            if len(numeri_riga) < 10:
                continue
            numeri = numeri_riga[:5]
            extra = numeri_riga[5:10]
            if not all(1 <= n <= 55 for n in numeri + extra):
                continue
            if len(set(numeri)) != 5 or len(set(extra)) != 5:
                continue

            estrazioni.append({
                "data": data_it,
                "concorso": concorso,
                "numeri": numeri,
                "extra": extra
            })

        if not estrazioni:
            raise RuntimeError("Nessuna riga MillionDAY valida trovata")

        # Raggruppa le estrazioni per data e ordina per numero concorso.
        per_data = {}
        for e in estrazioni:
            per_data.setdefault(e["data"], []).append(e)

        data_recente = max(
            per_data,
            key=lambda d: datetime.strptime(d, "%d/%m/%Y")
        )
        giorno_estrazioni = sorted(
            per_data[data_recente], key=lambda e: e["concorso"]
        )

        archivio = dati.setdefault("millionday", {})

        def aggiorna_slot(chiave, estrazione):
            precedente = archivio.get(chiave, {})
            nuova_chiave = (
                datetime.strptime(estrazione["data"], "%d/%m/%Y"),
                int(estrazione["concorso"])
            )
            vecchia_chiave = None
            if precedente.get("data") and precedente.get("concorso"):
                try:
                    vecchia_chiave = (
                        datetime.strptime(precedente["data"], "%d/%m/%Y"),
                        int(precedente["concorso"])
                    )
                except (ValueError, TypeError):
                    vecchia_chiave = None

            # Non sostituire mai un'estrazione più recente con una più vecchia.
            if vecchia_chiave is None or nuova_chiave >= vecchia_chiave:
                archivio[chiave] = {
                    "giorno": giorno_italiano(estrazione["data"]),
                    "data": estrazione["data"],
                    "concorso": estrazione["concorso"],
                    "numeri": estrazione["numeri"],
                    "extra": estrazione["extra"]
                }

        # Il primo concorso del giorno è quello delle 13:00;
        # il secondo è quello delle 20:30.
        aggiorna_slot("13", giorno_estrazioni[0])
        if len(giorno_estrazioni) >= 2:
            aggiorna_slot("2030", giorno_estrazioni[1])

        print(
            "MillionDAY OK:", data_recente,
            "- concorsi:", [e["concorso"] for e in giorno_estrazioni],
            "- fonte:", URL_MILLIONDAY
        )

    except Exception as e:
        print("ATTENZIONE MillionDAY:", repr(e))

# --------------------------------------------------
# CALCOLO NUMERO CONCORSO LOTTO
# --------------------------------------------------

def concorso_teorico_anno(
    giorno
):
    inizio = date(
        giorno.year,
        1,
        1
    )

    totale = 0
    d = inizio

    while d <= giorno:
        # martedì, giovedì,
        # venerdì, sabato
        if d.weekday() in (
            1,
            3,
            4,
            5
        ):
            totale += 1

        d += timedelta(days=1)

    return totale


# --------------------------------------------------
# ADM LOTTO + SIMBOLOTTO
# --------------------------------------------------

def scarica_concorso_adm(
    anno,
    concorso
):
    params = {
        "_it_sogei_wda_web_portlet_WebDisplayAamsPortlet_anno":
            anno,

        "_it_sogei_wda_web_portlet_WebDisplayAamsPortlet_prog":
            concorso,

        "p_p_cacheability":
            "cacheLevelPage",

        "p_p_id":
            "it_sogei_wda_web_portlet_WebDisplayAamsPortlet",

        "p_p_lifecycle":
            "2",

        "p_p_mode":
            "view",

        "p_p_state":
            "normal"
    }

    html = get_text(
        ADM_BASE,
        params=params
    )

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    testo = soup.get_text(
        " ",
        strip=True
    )

    if (
        "Estrazione n" not in testo
        and "RUOTA" not in testo
    ):
        raise RuntimeError(
            "Pagina ADM non valida"
        )

    return testo


def parse_adm(
    testo
):
    intestazione = re.search(
        r"Estrazione\s+n[°.]?\s*"
        r"(\d+)\s+del\s+"
        r"(\d{2}/\d{2}/\d{4})",
        testo,
        re.I
    )

    if not intestazione:
        raise RuntimeError(
            "Numero concorso/data ADM non trovati"
        )

    concorso = intestazione.group(1)
    data_estrazione = intestazione.group(2)

    ruote = {}

    for i, ruota in enumerate(RUOTE):

        if i < len(RUOTE) - 1:
            prossima = RUOTE[i + 1]

            pattern = (
                rf"{ruota}\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})"
                rf".*?"
                rf"Numero Oro:\s*"
                rf"(\d{{1,2}})"
                rf".*?"
                rf"{prossima}"
            )

        else:
            pattern = (
                rf"{ruota}\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})\s+"
                rf"(\d{{1,2}})"
                rf".*?"
                rf"Numero Oro:\s*"
                rf"(\d{{1,2}})"
            )

        m = re.search(
            pattern,
            testo,
            re.I | re.S
        )

        if not m:
            raise RuntimeError(
                f"Ruota ADM non trovata: {ruota}"
            )

        numeri = [
            int(m.group(1)),
            int(m.group(2)),
            int(m.group(3)),
            int(m.group(4)),
            int(m.group(5))
        ]

        oro = int(
            m.group(6)
        )

        ruote[
            ruota.title()
        ] = {
            "numeri": numeri,
            "oro": oro
        }

    m_simbolotto = re.search(
        r"Simbolotto.*?"
        r"(\d{1,2})\s+"
        r"(\d{1,2})\s+"
        r"(\d{1,2})\s+"
        r"(\d{1,2})\s+"
        r"(\d{1,2})",
        testo,
        re.I | re.S
    )

    if not m_simbolotto:
        raise RuntimeError(
            "Simbolotto ADM non trovato"
        )

    simbolotto_numeri = [
        int(m_simbolotto.group(i))
        for i in range(1, 6)
    ]

    simbolotto_simboli = [
        SIMBOLI[n]
        for n in simbolotto_numeri
    ]

    return {
        "lotto": {
            "giorno":
                giorno_italiano(
                    data_estrazione
                ),

            "data":
                data_estrazione,

            "concorso":
                concorso,

            "ruote":
                ruote
        },

        "simbolotto": {
            "numeri":
                simbolotto_numeri,

            "simboli":
                simbolotto_simboli
        }
    }


def aggiorna_lotto_adm(dati):
    """Recupera Lotto e Simbolotto dalla pagina archivio dell'estrazione.

    La fonte Xamig usata in precedenza esponeva le ruote ma il formato del
    Simbolotto è cambiato. Questa funzione legge una pagina datata che contiene
    insieme le 11 ruote, i 5 numeri Simbolotto e la ruota del mese.
    """
    mesi = {
        "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4,
        "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
        "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12
    }

    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    pagina = None
    data_dt = None
    concorso = None
    url_usato = None

    # Cerca l'ultima pagina di estrazione disponibile (anche dopo festività).
    for giorni_indietro in range(0, 8):
        giorno_candidato = oggi - timedelta(days=giorni_indietro)
        url = f"https://lottosestosenso.com/estrazioni/{giorno_candidato:%Y-%m-%d}/"
        try:
            html = get_text(url)
            soup_candidato = BeautifulSoup(html, "html.parser")
            testo_candidato = soup_candidato.get_text(" ", strip=True)
            m_titolo = re.search(
                r"Estrazione\s+n\.?\s*(\d+).*?(\d{1,2})\s+"
                r"(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|"
                r"settembre|ottobre|novembre|dicembre)\s+(\d{4})",
                testo_candidato,
                re.I
            )
            if not m_titolo:
                continue

            numero_concorso = int(m_titolo.group(1))
            giorno = int(m_titolo.group(2))
            mese = mesi[m_titolo.group(3).lower()]
            anno = int(m_titolo.group(4))
            data_pagina = date(anno, mese, giorno)
            if data_pagina > oggi:
                continue

            # La pagina deve contenere la sezione Simbolotto: così evitiamo
            # di accettare una pagina incompleta o non ancora pubblicata.
            if "Simbolotto" not in testo_candidato:
                continue

            pagina = soup_candidato
            data_dt = data_pagina
            concorso = numero_concorso
            url_usato = url
            break
        except Exception as e:
            print("Fonte archivio Lotto non disponibile:", url, repr(e))

    if pagina is None:
        raise RuntimeError("Nessuna pagina recente completa Lotto/Simbolotto trovata negli ultimi 7 giorni")

    data_estrazione = data_dt.strftime("%d/%m/%Y")
    ruote = {}
    ruote_attese = {r.title() for r in RUOTE}

    # Le righe della prima tabella dell'estrazione riportano nome ruota + 5 numeri.
    for riga in pagina.find_all("tr"):
        celle = [c.get_text(" ", strip=True) for c in riga.find_all(["th", "td"])]
        if len(celle) < 2:
            continue
        nome_ruota = celle[0].strip().title()
        if nome_ruota not in ruote_attese:
            continue
        numeri = []
        for cella in celle[1:]:
            trovati = re.findall(r"\b\d{1,2}\b", cella)
            if trovati:
                numeri.extend(int(x) for x in trovati)
        if len(numeri) >= 5:
            numeri = numeri[:5]
            if all(1 <= n <= 90 for n in numeri):
                ruote[nome_ruota] = {"numeri": numeri, "oro": numeri[4]}

    mancanti = [r for r in RUOTE if r.title() not in ruote]
    if mancanti:
        raise RuntimeError("Ruote mancanti nella pagina archivio: " + ", ".join(mancanti))

    # Prima salva il Lotto: un eventuale problema della fonte Simbolotto
    # non deve impedire l'aggiornamento delle 11 ruote e del 10eLotto.
    precedente = dati.get("lotto", {})
    if precedente.get("data"):
        try:
            data_precedente = datetime.strptime(precedente["data"], "%d/%m/%Y").date()
            concorso_precedente = int(precedente.get("concorso", 0))
            if (data_dt, concorso) < (data_precedente, concorso_precedente):
                print("Lotto: fonte più vecchia dei dati salvati, mantengo i dati esistenti")
                return
        except (ValueError, TypeError):
            pass

    dati["lotto"] = {
        "giorno": giorno_italiano(data_estrazione),
        "data": data_estrazione,
        "concorso": str(concorso),
        "ruote": ruote
    }
    print("Lotto OK:", concorso, data_estrazione, "- ruote:", len(ruote), "- fonte:", url_usato)

    # Simbolotto: usa una pagina indipendente che espone i nomi dei simboli
    # nelle descrizioni delle immagini (alt/title), evitando di leggere
    # numeri casuali dal testo delle ruote.
    try:
        url_simbolotto = "https://www.agipronews.it/lotto/"
        html_simbolotto = get_text(url_simbolotto)
        soup_simbolotto = BeautifulSoup(html_simbolotto, "html.parser")
        testo_simbolotto = soup_simbolotto.get_text(" ", strip=True)

        intestazione = re.search(
            r"Estrazione\s+N[.]?\s*(\d+)\s+del\s+(\d{1,2})[.]\s*(\d{1,2})[.]\s*(\d{4})",
            testo_simbolotto,
            re.I
        )
        if not intestazione:
            # Alcune versioni della pagina possono usare slash invece dei punti.
            intestazione = re.search(
                r"Estrazione\s+N[.]?\s*(\d+)\s+del\s+(\d{1,2})[./](\d{1,2})[./](\d{4})",
                testo_simbolotto,
                re.I
            )
        if not intestazione:
            raise RuntimeError("Data/concorso Simbolotto non riconosciuti su Agipronews")

        concorso_simbolotto = int(intestazione.group(1))
        data_simbolotto = date(
            int(intestazione.group(4)),
            int(intestazione.group(3)),
            int(intestazione.group(2))
        )
        if concorso_simbolotto != concorso or data_simbolotto != data_dt:
            raise RuntimeError(
                "Lotto e Simbolotto non appartengono allo stesso concorso: "
                f"Lotto {concorso}/{data_estrazione}, "
                f"Simbolotto {concorso_simbolotto}/{data_simbolotto:%d/%m/%Y}"
            )

        ruota_match = re.search(
            r"La\s+ruota\s+di\s+[a-zà-ÿ]+\s+è\s+([A-Za-zÀ-ÿ]+)|"
            r"Ruota\s+del\s+mese\s*:?\s*([A-Za-zÀ-ÿ]+)",
            testo_simbolotto,
            re.I
        )
        if not ruota_match:
            raise RuntimeError("Ruota del mese Simbolotto non trovata su Agipronews")
        ruota_simbolotto = (ruota_match.group(1) or ruota_match.group(2)).title()

        # Le immagini dei cinque simboli hanno alt/title del tipo
        # 'Ragazzo 15 RAGAZZO'. Si riconoscono tramite il dizionario ufficiale.
        coppie = []
        viste = set()
        for immagine in soup_simbolotto.find_all("img"):
            descrizione = " ".join(
                str(immagine.get(attributo, ""))
                for attributo in ("alt", "title", "aria-label")
            ).strip()
            descrizione_lower = descrizione.lower()
            for numero, nome in SIMBOLI.items():
                if nome.lower() in descrizione_lower:
                    if numero not in viste:
                        coppie.append((numero, nome))
                        viste.add(numero)
                    break

        if len(coppie) != 5:
            # Fallback sul testo accessibile della pagina, se i simboli sono
            # presenti come testo anziché come alt delle immagini.
            testo_lower = testo_simbolotto.lower()
            coppie_testo = []
            for numero, nome in SIMBOLI.items():
                if re.search(rf"\b{re.escape(nome.lower())}\b", testo_lower):
                    # Il fallback è valido solo se la pagina riporta anche il
                    # numero vicino al nome, non basta una menzione generica.
                    pattern_nome_numero = rf"(?:\b{numero}\b\s*[-:]?\s*{re.escape(nome.lower())}|{re.escape(nome.lower())}\s*[-:]?\s*\b{numero}\b)"
                    if re.search(pattern_nome_numero, testo_lower):
                        coppie_testo.append((numero, nome))
            coppie = coppie_testo

        simbolotto_numeri = [numero for numero, _ in coppie]
        if (len(simbolotto_numeri) != 5 or len(set(simbolotto_numeri)) != 5
                or not all(1 <= numero <= 45 for numero in simbolotto_numeri)):
            raise RuntimeError("Agipronews non ha restituito cinque simboli validi: " + repr(coppie))

        dati["simbolotto"] = {
            "ruota": ruota_simbolotto,
            "numeri": simbolotto_numeri,
            "simboli": [SIMBOLI[numero] for numero in simbolotto_numeri]
        }
        print(
            "Simbolotto OK:", concorso_simbolotto, data_estrazione,
            "- ruota:", ruota_simbolotto,
            "- numeri:", simbolotto_numeri,
            "- simboli:", dati["simbolotto"]["simboli"],
            "- fonte:", url_simbolotto
        )
    except Exception as e:
        print("ATTENZIONE Simbolotto: Lotto aggiornato, Simbolotto non modificato:", repr(e))



# --------------------------------------------------
# 10ELOTTO CALCOLATO DAL LOTTO
# --------------------------------------------------

def calcola_10elotto(dati):
    ruote = dati.get("lotto", {}).get("ruote", {})

    ruote_citta = [
        "Bari",
        "Cagliari",
        "Firenze",
        "Genova",
        "Milano",
        "Napoli",
        "Palermo",
        "Roma",
        "Torino",
        "Venezia"
    ]

    # Percorso ufficiale:
    # 1ª colonna di tutte le ruote,
    # poi 2ª colonna,
    # poi 3ª, ecc.
    percorso = []

    for colonna in range(5):
        for ruota in ruote_citta:
            numeri_ruota = ruote.get(ruota, [])

            if isinstance(numeri_ruota, dict):
                numeri_ruota = numeri_ruota.get(
                    "numeri",
                    []
                )

            if len(numeri_ruota) > colonna:
                percorso.append(
                    numeri_ruota[colonna]
                )

    principali = []
    indice_ultimo = -1

    # Trova i 20 numeri principali senza duplicati
    for i, numero in enumerate(percorso):
        if numero not in principali:
            principali.append(numero)

        if len(principali) == 20:
            indice_ultimo = i
            break

    if len(principali) != 20:
        raise RuntimeError(
            "Impossibile calcolare i 20 numeri 10eLotto"
        )

    # Numero Oro e Doppio Oro:
    # primi due estratti della ruota di Bari
    bari = ruote.get("Bari", [])

    if isinstance(bari, dict):
        bari = bari.get("numeri", [])

    if len(bari) < 2:
        raise RuntimeError(
            "Numeri Bari insufficienti"
        )

    oro = bari[0]
    doppio_oro = [
        bari[0],
        bari[1]
    ]

    # EXTRA:
    # si continua dal numero immediatamente
    # successivo a quello che ha completato i 20 principali
    extra = []

    for numero in percorso[indice_ultimo + 1:]:
        if (
            numero not in principali
            and numero not in extra
        ):
            extra.append(numero)

        if len(extra) == 15:
            break

    # Se non bastano, si continua sulla Nazionale
    if len(extra) < 15:
        nazionale = ruote.get(
            "Nazionale",
            []
        )

        if isinstance(nazionale, dict):
            nazionale = nazionale.get(
                "numeri",
                []
            )

        for numero in nazionale:
            if (
                numero not in principali
                and numero not in extra
            ):
                extra.append(numero)

            if len(extra) == 15:
                break

    if len(extra) < 15:
        print(
            "ATTENZIONE: trovati solo",
            len(extra),
            "numeri Extra"
        )

    dati["10elotto"] = {
        "numeri": sorted(principali),
        "oro": oro,
        "doppio_oro": doppio_oro,
        "extra": sorted(extra)
    }

    print(
        "10eLotto completo:",
        len(principali),
        "principali -",
        len(extra),
        "Extra"
    )

# --------------------------------------------------
# SUPERENALOTTO
# --------------------------------------------------

def aggiorna_superenalotto(dati):
    try:
        html = get_text(URL_SUPERENALOTTO)

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        testo = soup.get_text(
            " ",
            strip=True
        )

        pattern = re.compile(
            r"Concorso\s*N[º°]?\s*"
            r"(\d+)\s+del\s+"
            r"(\d{1,2})\s+"
            r"([A-Za-zÀ-ÿ]+)\s+"
            r"(\d{4})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})",
            re.I
        )

        risultati = []

        mesi = {
            "gennaio": 1,
            "febbraio": 2,
            "marzo": 3,
            "aprile": 4,
            "maggio": 5,
            "giugno": 6,
            "luglio": 7,
            "agosto": 8,
            "settembre": 9,
            "ottobre": 10,
            "novembre": 11,
            "dicembre": 12
        }

        for m in pattern.finditer(testo):

            concorso = int(m.group(1))

            giorno = int(m.group(2))
            mese_nome = m.group(3).lower()
            anno = int(m.group(4))

            if mese_nome not in mesi:
                continue

            mese = mesi[mese_nome]

            numeri = [
                int(m.group(5)),
                int(m.group(6)),
                int(m.group(7)),
                int(m.group(8)),
                int(m.group(9)),
                int(m.group(10))
            ]

            jolly = int(m.group(11))
            superstar = int(m.group(12))

            data_dt = date(
                anno,
                mese,
                giorno
            )

            oggi = datetime.now(
                ZoneInfo("Europe/Rome")
            ).date()

            if data_dt > oggi:
                continue

            risultati.append({
                "data_dt": data_dt,
                "concorso": concorso,
                "numeri": numeri,
                "jolly": jolly,
                "superstar": superstar
            })

        if not risultati:
            raise RuntimeError(
                "Nessuna estrazione SuperEnalotto valida trovata"
            )

        ultima = max(
            risultati,
            key=lambda x: (
                x["data_dt"],
                x["concorso"]
            )
        )

        data_it = ultima[
            "data_dt"
        ].strftime(
            "%d/%m/%Y"
        )

        dati["superenalotto"] = {
            "giorno": giorno_italiano(
                data_it
            ),
            "data": data_it,
            "concorso": ultima["concorso"],
            "numeri": ultima["numeri"],
            "jolly": ultima["jolly"],
            "superstar": ultima["superstar"]
        }

        print(
            "SuperEnalotto OK:",
            dati["superenalotto"]["concorso"],
            dati["superenalotto"]["data"],
            dati["superenalotto"]["numeri"],
            "Jolly:",
            dati["superenalotto"]["jolly"],
            "SuperStar:",
            dati["superenalotto"]["superstar"]
        )

    except Exception as e:
        print(
            "ATTENZIONE SuperEnalotto:",
            repr(e)
        )

# --------------------------------------------------
# SUPER WIN FOR LIFE
# --------------------------------------------------

def aggiorna_superwinforlife(dati):
    try:
        risposta = requests.get(
            URL_SUPERWINFORLIFE,
            headers=HEADERS,
            timeout=90
        )

        print(
            "HTTP",
            risposta.status_code,
            URL_SUPERWINFORLIFE
        )

        risposta.raise_for_status()

        html = risposta.text

        soup = BeautifulSoup(
            html,
            "html.parser"
        )
        estrazioni = []

        mesi = {
            "gennaio": 1,
            "febbraio": 2,
            "marzo": 3,
            "aprile": 4,
            "maggio": 5,
            "giugno": 6,
            "luglio": 7,
            "agosto": 8,
            "settembre": 9,
            "ottobre": 10,
            "novembre": 11,
            "dicembre": 12
        }

        for riga in soup.find_all("tr"):

            testo = riga.get_text(
                " ",
                strip=True
            )

            m = re.search(
                r"Concorso\s*N[º°]?\s*"
                r"(\d+)\s+del\s+"
                r"(\d{1,2})\s+"
                r"([A-Za-zÀ-ÿ]+)\s+"
                r"(\d{4})",
                testo,
                re.I
            )

            if not m:
                continue

            concorso = int(m.group(1))
            giorno = int(m.group(2))
            mese_nome = m.group(3).lower()
            anno = int(m.group(4))

            if mese_nome not in mesi:
                continue

            data_dt = date(
                anno,
                mesi[mese_nome],
                giorno
            )

            # Togliamo dalla riga la parte
            # con concorso e data
            restante = testo[
                m.end():
            ]

            numeri = [
                int(x)
                for x in re.findall(
                    r"\b\d{1,2}\b",
                    restante
                )
            ]

            # Super Win for Life deve avere
            # esattamente 8 numeri estratti
            if len(numeri) < 8:
                continue

            numeri = numeri[:8]

            if not all(
                1 <= n <= 90
                for n in numeri
            ):
                continue

            oggi = datetime.now(
                ZoneInfo("Europe/Rome")
            ).date()

            if data_dt > oggi:
                continue

            estrazioni.append({
                "data_dt": data_dt,
                "concorso": concorso,
                "numeri": numeri
            })

        if not estrazioni:
            raise RuntimeError(
                "Nessuna estrazione Super Win for Life valida trovata"
            )

        ultima = max(
            estrazioni,
            key=lambda x: (
                x["data_dt"],
                x["concorso"]
            )
        )

        data_it = ultima[
            "data_dt"
        ].strftime(
            "%d/%m/%Y"
        )

        dati["superwinforlife"] = {
            "giorno": giorno_italiano(
                data_it
            ),
            "data": data_it,
            "concorso": ultima["concorso"],
            "numeri": ultima["numeri"]
        }

        print(
            "Super Win for Life OK:",
            dati["superwinforlife"]["concorso"],
            dati["superwinforlife"]["data"],
            dati["superwinforlife"]["numeri"]
        )

    except Exception as e:
        print(
            "ATTENZIONE Super Win for Life:",
            repr(e)
        )

# --------------------------------------------------
# SI VINCETUTTO
# --------------------------------------------------

def aggiorna_sivincetutto(dati):
    try:
        html = get_text(
            URL_SIVINCETUTTO
        )

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        testo = soup.get_text(
            " ",
            strip=True
        )

        mesi = {
            "gennaio": 1,
            "febbraio": 2,
            "marzo": 3,
            "aprile": 4,
            "maggio": 5,
            "giugno": 6,
            "luglio": 7,
            "agosto": 8,
            "settembre": 9,
            "ottobre": 10,
            "novembre": 11,
            "dicembre": 12
        }

        pattern = re.compile(
            r"Concorso\s*N[º°]?\s*"
            r"(\d+)\s+del\s+"
            r"(\d{1,2})\s+"
            r"([A-Za-zÀ-ÿ]+)\s+"
            r"(\d{4})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})",
            re.I
        )

        estrazioni = []

        oggi = datetime.now(
            ZoneInfo("Europe/Rome")
        ).date()

        for m in pattern.finditer(testo):

            concorso = int(
                m.group(1)
            )

            giorno = int(
                m.group(2)
            )

            mese_nome = (
                m.group(3)
                .lower()
            )

            anno = int(
                m.group(4)
            )

            if mese_nome not in mesi:
                continue

            data_dt = date(
                anno,
                mesi[mese_nome],
                giorno
            )

            if data_dt > oggi:
                continue

            numeri = [
                int(m.group(5)),
                int(m.group(6)),
                int(m.group(7)),
                int(m.group(8)),
                int(m.group(9)),
                int(m.group(10))
            ]

            if not all(
                1 <= n <= 90
                for n in numeri
            ):
                continue

            estrazioni.append({
                "data_dt": data_dt,
                "concorso": concorso,
                "numeri": numeri
            })

        if not estrazioni:
            raise RuntimeError(
                "Nessuna estrazione SiVinceTutto valida trovata"
            )

        ultima = max(
            estrazioni,
            key=lambda x: (
                x["data_dt"],
                x["concorso"]
            )
        )

        data_it = ultima[
            "data_dt"
        ].strftime(
            "%d/%m/%Y"
        )

        dati["sivincetutto"] = {
            "giorno": giorno_italiano(
                data_it
            ),
            "data": data_it,
            "concorso": ultima[
                "concorso"
            ],
            "numeri": ultima[
                "numeri"
            ]
        }

        print(
            "SiVinceTutto OK:",
            dati["sivincetutto"]["concorso"],
            dati["sivincetutto"]["data"],
            dati["sivincetutto"]["numeri"]
        )

    except Exception as e:
        print(
            "ATTENZIONE SiVinceTutto:",
            repr(e)
        )

# --------------------------------------------------
# VINCICASA
# --------------------------------------------------

def aggiorna_vincicasa(dati):
    try:
        html = get_text(
            URL_VINCICASA
        )

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        testo = soup.get_text(
            " ",
            strip=True
        )

        mesi = {
            "gennaio": 1,
            "febbraio": 2,
            "marzo": 3,
            "aprile": 4,
            "maggio": 5,
            "giugno": 6,
            "luglio": 7,
            "agosto": 8,
            "settembre": 9,
            "ottobre": 10,
            "novembre": 11,
            "dicembre": 12
        }

        pattern = re.compile(
            r"Concorso\s*N[º°]?\s*"
            r"(\d+)\s+del\s+"
            r"(\d{1,2})\s+"
            r"([A-Za-zÀ-ÿ]+)\s+"
            r"(\d{4})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})",
            re.I
        )

        estrazioni = []

        oggi = datetime.now(
            ZoneInfo("Europe/Rome")
        ).date()

        for m in pattern.finditer(testo):

            concorso = int(
                m.group(1)
            )

            giorno = int(
                m.group(2)
            )

            mese_nome = (
                m.group(3)
                .lower()
            )

            anno = int(
                m.group(4)
            )

            if mese_nome not in mesi:
                continue

            data_dt = date(
                anno,
                mesi[mese_nome],
                giorno
            )

            if data_dt > oggi:
                continue

            numeri = [
                int(m.group(5)),
                int(m.group(6)),
                int(m.group(7)),
                int(m.group(8)),
                int(m.group(9))
            ]

            if not all(
                1 <= n <= 40
                for n in numeri
            ):
                continue

            estrazioni.append({
                "data_dt": data_dt,
                "concorso": concorso,
                "numeri": numeri
            })

        if not estrazioni:
            raise RuntimeError(
                "Nessuna estrazione VinciCasa valida trovata"
            )

        ultima = max(
            estrazioni,
            key=lambda x: (
                x["data_dt"],
                x["concorso"]
            )
        )

        data_it = ultima[
            "data_dt"
        ].strftime(
            "%d/%m/%Y"
        )

        dati["vincicasa"] = {
            "giorno": giorno_italiano(
                data_it
            ),
            "data": data_it,
            "concorso": ultima[
                "concorso"
            ],
            "numeri": ultima[
                "numeri"
            ]
        }

        print(
            "VinciCasa OK:",
            dati["vincicasa"]["concorso"],
            dati["vincicasa"]["data"],
            dati["vincicasa"]["numeri"]
        )

    except Exception as e:
        print(
            "ATTENZIONE VinciCasa:",
            repr(e)
        )

# --------------------------------------------------
# EUROJACKPOT
# --------------------------------------------------

def aggiorna_eurojackpot(dati):
    try:
        html = get_text(
            URL_EUROJACKPOT
        )

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        testo = soup.get_text(
            " ",
            strip=True
        )

        mesi = {
            "gennaio": 1,
            "febbraio": 2,
            "marzo": 3,
            "aprile": 4,
            "maggio": 5,
            "giugno": 6,
            "luglio": 7,
            "agosto": 8,
            "settembre": 9,
            "ottobre": 10,
            "novembre": 11,
            "dicembre": 12
        }

        # Formato reale:
        # Concorso Nº 70 del 28 Agosto 2026
        # 23 34 39 45 49
        # 1 4
        pattern = re.compile(
            r"Concorso\s+N[º°]?\s*(\d+)\s+del\s+"
            r"(\d{1,2})\s+([A-Za-zÀ-ÿ]+)\s+(\d{4})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})\s+"
            r"(\d{1,2})",
            re.I
        )

        estrazioni = []

        oggi = datetime.now(
            ZoneInfo("Europe/Rome")
        ).date()

        for m in pattern.finditer(testo):

            concorso = int(m.group(1))
            giorno = int(m.group(2))
            mese_nome = m.group(3).lower()
            anno = int(m.group(4))

            if mese_nome not in mesi:
                continue

            data_dt = date(
                anno,
                mesi[mese_nome],
                giorno
            )

            if data_dt > oggi:
                continue

            numeri = [
                int(m.group(5)),
                int(m.group(6)),
                int(m.group(7)),
                int(m.group(8)),
                int(m.group(9))
            ]

            euronumeri = [
                int(m.group(10)),
                int(m.group(11))
            ]

            # Controlli di sicurezza
            if not all(
                1 <= n <= 50
                for n in numeri
            ):
                continue

            if not all(
                1 <= n <= 12
                for n in euronumeri
            ):
                continue

            estrazioni.append({
                "data_dt": data_dt,
                "concorso": concorso,
                "numeri": numeri,
                "euronumeri": euronumeri
            })

        if not estrazioni:
            raise RuntimeError(
                "Nessuna estrazione Eurojackpot valida trovata"
            )

        ultima = max(
            estrazioni,
            key=lambda x: (
                x["data_dt"],
                x["concorso"]
            )
        )

        data_it = ultima[
            "data_dt"
        ].strftime(
            "%d/%m/%Y"
        )

        dati["eurojackpot"] = {
            "giorno": giorno_italiano(
                data_it
            ),
            "data": data_it,
            "concorso": ultima[
                "concorso"
            ],
            "numeri": ultima[
                "numeri"
            ],
            "euronumeri": ultima[
                "euronumeri"
            ]
        }

        print(
            "Eurojackpot OK:",
            dati["eurojackpot"]["concorso"],
            dati["eurojackpot"]["data"],
            dati["eurojackpot"]["numeri"],
            "Euronumeri:",
            dati["eurojackpot"]["euronumeri"]
        )

    except Exception as e:
        print(
            "ATTENZIONE Eurojackpot:",
            repr(e)
        )

# --------------------------------------------------
# SCHERMATA 2 - STRUTTURA DATI
# --------------------------------------------------

def assicura_schermata2(dati):

    dati.setdefault(
        "superenalotto",
        {
            "giorno": "",
            "data": "",
            "concorso": "",
            "numeri": [],
            "jolly": "",
            "superstar": ""
        }
    )

    dati.setdefault(
        "superwinforlife",
        {
            "giorno": "",
            "data": "",
            "concorso": "",
            "numeri": []
        }
    )

    dati.setdefault(
        "sivincetutto",
        {
            "giorno": "",
            "data": "",
            "concorso": "",
            "numeri": []
        }
    )

    dati.setdefault(
        "vincicasa",
        {
            "giorno": "",
            "data": "",
            "concorso": "",
            "numeri": []
        }
    )

    dati.setdefault(
        "eurojackpot",
        {
            "giorno": "",
            "data": "",
            "concorso": "",
            "numeri": [],
            "euronumeri": []
        }
    )

# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():
    dati = carica_dati()

    assicura_schermata2(dati)

    print(
        "=== AGGIORNAMENTO ESTRAZIONI ==="
    )

    aggiorna_millionday(
        dati
    )

    aggiorna_superenalotto(
        dati
    )

    aggiorna_superwinforlife(
        dati
    )

    aggiorna_sivincetutto(
        dati
    )

    aggiorna_vincicasa(
        dati
    )

    aggiorna_eurojackpot(
        dati
    )

    try:
        aggiorna_lotto_adm(
            dati
        )

        calcola_10elotto(
            dati
        )

    except Exception as e:
        print(
            "ATTENZIONE Lotto/ADM:",
            repr(e)
        )

    ora = datetime.now(
        ZoneInfo("Europe/Rome")
    )

    dati[
        "ultimo_aggiornamento"
    ] = ora.strftime(
        "%d/%m/%Y %H:%M:%S"
    )

    salva_dati(
        dati
    )

    print(
        "data.json salvato"
    )


if __name__ == "__main__":
    main()
