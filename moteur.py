import random
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

JOURS_SEMAINE = {
    0: "lundi", 1: "mardi", 2: "mercredi", 3: "jeudi",
    4: "vendredi", 5: "samedi", 6: "dimanche"
}


def premiere_semaine_complete(mois: int, annee: int) -> date:
    """Trouve le premier lundi du mois (fidèle à ta fonction premiereSemaineComplete)."""
    jour = date(annee, mois, 1)
    while jour.weekday() != 0:  # 0 = Lundi
        jour += timedelta(days=1)
    return jour


class Lecteur:
    COOLDOWN_MIN = 6
    COOLDOWN_MAX = 22

    def __init__(self, nom: str, jours_interdits: list[int] = None):
        self.nom = nom
        self.jours_interdits = jours_interdits if jours_interdits else []
        self.indisponibilites = []
        self.historique_lectures = []

    def definir_absence(self, date_debut: date, date_fin: date):
        self.indisponibilites.append((date_debut, date_fin))

    def est_disponible(self, date_reunion: date, index_reunion_actuelle: int, index_derniere_lecture: int | None) -> bool:
        if date_reunion.weekday() in self.jours_interdits:
            return False

        for debut, fin in self.indisponibilites:
            if debut <= date_reunion <= fin:
                return False

        if index_derniere_lecture is not None:
            ecart = index_reunion_actuelle - index_derniere_lecture
            if ecart < self.COOLDOWN_MIN:
                return False

        return True

    def nb_lectures_par_type(self, type_reunion: str) -> int:
        return sum(1 for _, t in self.historique_lectures if t == type_reunion)

    @property
    def total_lectures(self) -> int:
        return len(self.historique_lectures)


class Programme:
    def __init__(
        self,
        lecteurs: list[Lecteur],
        mois_debut: int,
        annee: int,
        duree_mois: int = 4,
        jour_eba: int = 1,
        heure_eba: str = "19h30",
        jour_tdg: int = 6,
        heure_tdg: str = "10h00",
        evenements_speciaux: list[dict] = None
    ):
        self.lecteurs = lecteurs
        self.mois_debut = mois_debut
        self.annee = annee
        self.duree_mois = duree_mois
        self.jour_eba = jour_eba
        self.heure_eba = heure_eba
        self.jour_tdg = jour_tdg
        self.heure_tdg = heure_tdg
        self.evenements_speciaux = evenements_speciaux if evenements_speciaux else []
        
        self.dernier_index_lecture = {lecteur.nom: None for lecteur in lecteurs}
        self.planning = []
        self.planning_hebdo = []

    def _verifier_evenement_special(self, date_reunion: date) -> str | None:
        for evt in self.evenements_speciaux:
            if evt["debut"] <= date_reunion <= evt["fin"]:
                return evt["nom"]
        return None

    def _generer_dates_reunions(self) -> list[tuple[date, str]]:
        """Démarre au premier lundi complet du mois et couvre toutes les semaines de la période."""
        debut = premiere_semaine_complete(self.mois_debut, self.annee)
        date_limite = date(self.annee, self.mois_debut, 1) + relativedelta(months=self.duree_mois)
        
        reunions = []
        lundi_courant = debut
        while lundi_courant < date_limite:
            # On parcourt les 7 jours de cette semaine complète (du lundi au dimanche)
            for offset in range(7):
                jour = lundi_courant + timedelta(days=offset)
                if jour.weekday() == self.jour_eba:
                    reunions.append((jour, "EBA"))
                elif jour.weekday() == self.jour_tdg:
                    reunions.append((jour, "TdG"))
            lundi_courant += timedelta(weeks=1)
        return reunions

    def _choisir_meilleur_lecteur(self, candidats: list[Lecteur], type_reunion: str, index_actuel: int) -> Lecteur:
        random.shuffle(candidats)

        def score_priorite(lecteur: Lecteur):
            dernier_idx = self.dernier_index_lecture[lecteur.nom]
            ecart = (index_actuel - dernier_idx) if dernier_idx is not None else 999
            urgence_cooldown_max = 0 if ecart >= Lecteur.COOLDOWN_MAX else 1
            
            return (
                urgence_cooldown_max,
                lecteur.total_lectures,
                lecteur.nb_lectures_par_type(type_reunion),
                -ecart
            )

        candidats.sort(key=score_priorite)
        return candidats[0]

    def generer(self):
        reunions = self._generer_dates_reunions()
        self.planning = []
        semaines_dict = {}

        for index_reunion, (date_reunion, type_reunion) in enumerate(reunions):
            lundi_semaine = date_reunion - timedelta(days=date_reunion.weekday())
            if lundi_semaine not in semaines_dict:
                semaines_dict[lundi_semaine] = {"EBA": "-", "TdG": "-"}

            evt_special = self._verifier_evenement_special(date_reunion)
            if evt_special:
                self.planning.append((date_reunion, type_reunion, evt_special))
                semaines_dict[lundi_semaine][type_reunion] = evt_special
                continue

            candidats = [
                l for l in self.lecteurs
                if l.est_disponible(date_reunion, index_reunion, self.dernier_index_lecture[l.nom])
            ]

            if not candidats:
                self.planning.append((date_reunion, type_reunion, "AUCUN LECTEUR"))
                semaines_dict[lundi_semaine][type_reunion] = "AUCUN LECTEUR"
                continue

            elu = self._choisir_meilleur_lecteur(candidats, type_reunion, index_reunion)
            elu.historique_lectures.append((date_reunion, type_reunion))
            self.dernier_index_lecture[elu.nom] = index_reunion
            
            self.planning.append((date_reunion, type_reunion, elu.nom))
            semaines_dict[lundi_semaine][type_reunion] = elu.nom

        self.planning_hebdo = []
        for lundi in sorted(semaines_dict.keys()):
            self.planning_hebdo.append({
                "Semaine": f"semaine du {lundi.strftime('%d/%m')}",
                "EBA": semaines_dict[lundi]["EBA"],
                "TdG": semaines_dict[lundi]["TdG"]
            })