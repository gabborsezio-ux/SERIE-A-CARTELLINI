import math
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Arbitro:
    nome: str
    media_gialli_stagione: float
    media_gialli_ultime_5: float
    media_gialli_ultime_10: float
    media_rossi_stagione: float
    media_falli_fischiati: float
    indice_severita_tensione: float = 1.0


@dataclass
class Squadra:
    nome: str
    posizione_classifica: int
    media_falli_commessi: float
    media_gialli_subiti: float
    media_gialli_ultime_5: float
    indice_intensita_duelli: float = 1.0
    tendenza_falli_tattici: float = 1.0


@dataclass
class Partita:
    casa: Squadra
    trasferta: Squadra
    arbitro: Arbitro
    is_scontro_salvezza: bool = False
    is_derby_o_rivalita: bool = False
    is_alta_classifica: bool = False
    nota_tattica: str = ""
    quota_over_2_5: Optional[float] = None
    quota_over_3_5: Optional[float] = None
    quota_over_4_5: Optional[float] = None
    quota_over_5_5: Optional[float] = None


def poisson_prob_over(lam: float, linea: float) -> float:
    lam = max(0.05, lam)
    k_max = int(math.floor(linea))
    p_le = sum((math.exp(-lam) * (lam ** k)) / math.factorial(k) for k in range(k_max + 1))
    return max(0.0, min(1.0, 1.0 - p_le))


def calcola_ev(prob: float, quota: Optional[float]) -> Optional[float]:
    if quota is None or quota <= 1.0:
        return None
    return (prob * quota) - 1.0


def analizza_partita(p: Partita, soglia_ev_pct: float = 3.0) -> Dict:
    arb_media = (
        0.55 * p.arbitro.media_gialli_stagione
        + 0.30 * p.arbitro.media_gialli_ultime_10
        + 0.15 * p.arbitro.media_gialli_ultime_5
        + (0.50 * p.arbitro.media_rossi_stagione)
    )
    casa_media = 0.65 * p.casa.media_gialli_subiti + 0.35 * p.casa.media_gialli_ultime_5
    trasf_media = 0.65 * p.trasferta.media_gialli_subiti + 0.35 * p.trasferta.media_gialli_ultime_5
    squadre_media = casa_media + trasf_media

    somma_falli = p.casa.media_falli_commessi + p.trasferta.media_falli_commessi
    fattore_falli = max(0.85, min(1.20, 1.0 + ((somma_falli - 25.0) / 110.0)))

    media_duelli = (p.casa.indice_intensita_duelli + p.trasferta.indice_intensita_duelli) / 2.0
    media_tattici = (p.casa.tendenza_falli_tattici + p.trasferta.tendenza_falli_tattici) / 2.0
    fattore_tattico = max(0.88, min(1.18, 0.5 + 0.30 * media_duelli + 0.20 * media_tattici))

    base_xc = (0.48 * arb_media) + (0.52 * squadre_media)
    xc = base_xc * fattore_falli * fattore_tattico

    motivi: List[str] = []
    rischi: List[str] = []

    if arb_media >= 4.9:
        motivi.append(f"Arbitro {p.arbitro.nome} severo ({arb_media:.2f} cart. pesati)")
    elif arb_media <= 3.8:
        rischi.append(f"Arbitro {p.arbitro.nome} permissivo ({arb_media:.2f})")

    if p.arbitro.media_gialli_ultime_5 - p.arbitro.media_gialli_stagione >= 0.45:
        motivi.append(f"Trend recente {p.arbitro.nome} in crescita ({p.arbitro.media_gialli_ultime_5:.2f} u5)")

    if somma_falli >= 27.5:
        motivi.append(f"Volume falli elevato ({somma_falli:.1f}/match)")
    elif somma_falli <= 22.0:
        rischi.append(f"Pochi falli combinati ({somma_falli:.1f}/match)")

    if p.is_scontro_salvezza:
        xc *= (1.07 * p.arbitro.indice_severita_tensione)
        motivi.append(f"Scontro salvezza ({p.casa.posizione_classifica}ª vs {p.trasferta.posizione_classifica}ª)")
    if p.is_derby_o_rivalita:
        xc *= 1.10
        motivi.append("Derby / forte rivalità")
    if p.is_alta_classifica:
        xc *= 1.04
        motivi.append("Scontro di alta classifica")

    if not motivi:
        motivi.append("Parametri nella media della lega")

    probs = {
        "2.5": poisson_prob_over(xc, 2.5),
        "3.5": poisson_prob_over(xc, 3.5),
        "4.5": poisson_prob_over(xc, 4.5),
        "5.5": poisson_prob_over(xc, 5.5),
    }

    quote = {
        "2.5": p.quota_over_2_5,
        "3.5": p.quota_over_3_5,
        "4.5": p.quota_over_4_5,
        "5.5": p.quota_over_5_5,
    }

    linee_valore: List[str] = []
    ev_dict: Dict[str, Optional[float]] = {}
    qmin_dict: Dict[str, Optional[float]] = {}

    for l, q in quote.items():
        pr = probs[l]
        ev = calcola_ev(pr, q)
        ev_dict[l] = round(ev * 100, 1) if ev is not None else None
        qmin_dict[l] = round(1.0 / pr, 2) if pr > 0.01 else None
        if ev is not None and (ev * 100) >= soglia_ev_pct:
            linee_valore.append(f"O{l} @ {q:.2f} (EV {ev*100:+.1f}%)")

    return {
        "Partita": f"{p.casa.nome} - {p.trasferta.nome}",
        "Arbitro": p.arbitro.nome,
        "xC (Cart. Attesi)": round(xc, 2),
        "O2.5 %": round(probs["2.5"] * 100, 1),
        "O3.5 %": round(probs["3.5"] * 100, 1),
        "O4.5 %": round(probs["4.5"] * 100, 1),
        "O5.5 %": round(probs["5.5"] * 100, 1),
        "EV O3.5 %": ev_dict["3.5"],
        "EV O4.5 %": ev_dict["4.5"],
        "EV O5.5 %": ev_dict["5.5"],
        "Q.min O4.5": qmin_dict["4.5"],
        "Valore": " | ".join(linee_valore) if linee_valore else "Nessuno",
        "Motivi": " ; ".join(motivi),
        "Rischi": " ; ".join(rischi) if rischi else "Nessun rischio critico",
        "Nota tattica": p.nota_tattica,
    }
