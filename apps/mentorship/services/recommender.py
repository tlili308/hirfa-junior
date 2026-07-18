"""
Recommandeur de maitres base sur le GRAPHE DE COMPETENCES (Track E).

Principe (Responsible AI, explicable, jamais automatique) :
1. On determine le PARCOURS CIBLE : toutes les competences du metier vise,
   ETENDUES par fermeture transitive de `Skill.prerequisites` (traversee du
   graphe) -> on detecte ainsi les « trous » reels du parcours.
2. Les competences manquantes = parcours cible moins competences acquises.
3. Pour chaque maitre candidat, le score combine TROIS regles ponderees
   (poids configurables par le coordinateur, defauts 60/25/15) :
       - couverture des competences manquantes (60 %)
       - proximite geographique (25 %)
       - disponibilite / places (15 %)
4. Chaque recommandation expose les competences cibles COUVERTES et NON
   COUVERTES + la decomposition du score regle par regle. AUCUNE boite noire,
   AUCUNE selection automatique : le coordinateur valide (cf. override humain).
"""

from decimal import Decimal

from apps.catalog.models import Skill
from apps.core.services import region_distance_km
from apps.governance.models import MatchingConfig
from apps.mentorship.models import MatchingRecommendation
from apps.skills.models import Master

SLOTS_CAP = 3  # au-dela, la disponibilite est consideree « pleine »


def required_skills_for_craft(craft):
    """
    Fermeture transitive des competences d'un metier via leurs prerequis
    (traversee du graphe). Retourne un dict {skill_id: Skill}.
    """
    result = {}
    frontier = list(Skill.objects.filter(craft=craft).prefetch_related("prerequisites"))
    while frontier:
        skill = frontier.pop()
        if skill.id in result:
            continue
        result[skill.id] = skill
        for prereq in skill.prerequisites.all():
            if prereq.id not in result:
                frontier.append(prereq)
    return result


def _craft_skill_map():
    """Dict {craft_id: set(skill_ids)} en une requete (pour la couverture)."""
    mapping = {}
    for sid, cid in Skill.objects.values_list("id", "craft_id"):
        mapping.setdefault(cid, set()).add(sid)
    return mapping


def compute_recommendations(request):
    """
    Calcule (sans persister) la liste priorisee des maitres pour une demande,
    via le graphe de competences. Retourne une liste de dicts :
    {master, score, distance_km, coverage_ratio, covered, uncovered,
     rule_breakdown, explanation}.
    """
    config = MatchingConfig.load()

    # 1-2. Parcours cible (graphe) et competences manquantes.
    required = required_skills_for_craft(request.craft)
    acquired_ids = set(request.apprentice.acquisitions.values_list("skill_id", flat=True))
    missing = [s for s in required.values() if s.id not in acquired_ids]
    missing_ids = {s.id for s in missing}

    craft_skills = _craft_skill_map()
    masters = Master.objects.select_related("user").prefetch_related("crafts")

    results = []
    for master in masters:
        master_craft_ids = [c.id for c in master.crafts.all()]

        # Filtres durs : enseigne le metier vise, a des places, dans la distance.
        if request.craft_id not in master_craft_ids:
            continue
        if master.available_slots <= 0:
            continue
        distance = region_distance_km(request.region, master.region)
        if distance is None or distance > config.max_distance_km:
            continue

        # Competences enseignables par ce maitre (tous ses metiers).
        teachable = set()
        for cid in master_craft_ids:
            teachable |= craft_skills.get(cid, set())
        covered = [s for s in missing if s.id in teachable]
        uncovered = [s for s in missing if s.id not in teachable]

        coverage_ratio = (len(covered) / len(missing)) if missing else 1.0
        proximity_ratio = 1 - (distance / config.max_distance_km) if config.max_distance_km else 1.0
        availability_ratio = min(master.available_slots, SLOTS_CAP) / SLOTS_CAP

        cov_pts = round(config.w_coverage * coverage_ratio, 2)
        prox_pts = round(config.w_proximity * proximity_ratio, 2)
        avail_pts = round(config.w_availability * availability_ratio, 2)
        score = round(Decimal(str(cov_pts + prox_pts + avail_pts)), 2)

        covered_names = [s.name for s in covered]
        uncovered_names = [s.name for s in uncovered]

        breakdown = [
            {
                "rule": f"Couverture competences ({config.w_coverage}%)",
                "points": cov_pts,
                "detail": (
                    f"{len(covered)}/{len(missing)} competence(s) manquante(s) "
                    f"couverte(s) par le maitre."
                ),
            },
            {
                "rule": f"Proximite geographique ({config.w_proximity}%)",
                "points": prox_pts,
                "detail": (
                    f"Distance {request.get_region_display()} -> "
                    f"{master.get_region_display()} = {distance} km "
                    f"(seuil {config.max_distance_km} km)."
                ),
            },
            {
                "rule": f"Disponibilite ({config.w_availability}%)",
                "points": avail_pts,
                "detail": f"{master.available_slots} place(s) disponible(s).",
            },
        ]
        explanation = _explanation(master, score, breakdown, covered_names, uncovered_names)

        results.append({
            "master": master,
            "score": score,
            "distance_km": distance,
            "coverage_ratio": round(coverage_ratio, 2),
            "covered": covered_names,
            "uncovered": uncovered_names,
            "rule_breakdown": breakdown,
            "explanation": explanation,
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def _explanation(master, score, breakdown, covered, uncovered):
    name = master.user.get_full_name() or master.user.username
    lines = [f"Score {score}/100 pour {name} :"]
    for r in breakdown:
        lines.append(f"  - {r['rule']} (+{r['points']}) : {r['detail']}")
    lines.append(f"  Competences couvertes : {', '.join(covered) or 'aucune'}.")
    lines.append(f"  Competences non couvertes : {', '.join(uncovered) or 'aucune'}.")
    return "\n".join(lines)


def recommend_and_store(request):
    """(Re)calcule et PERSISTE les recommandations (snapshot des faits)."""
    request.recommendations.all().delete()
    rows = compute_recommendations(request)
    created = []
    for rank, row in enumerate(rows, start=1):
        created.append(MatchingRecommendation.objects.create(
            request=request, master=row["master"], score=row["score"], rank=rank,
            distance_km=row["distance_km"], explanation=row["explanation"],
            rule_breakdown=row["rule_breakdown"],
            covered_skills=row["covered"], uncovered_skills=row["uncovered"],
        ))
    return created
