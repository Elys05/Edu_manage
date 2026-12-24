from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from .models import Grade, Timetable


def arrondi(valeur):
    return valeur.quantize(Decimal('0.01'), ROUND_HALF_UP)


def moyennes_par_matiere(student, classroom_id, period):
    """Liste de couples (matière, moyenne sur 20 non arrondie), triée par nom de matière."""
    notes = Grade.objects.filter(
        student=student,
        evaluation__classroom_id=classroom_id,
        evaluation__period=period,
    ).select_related('evaluation__subject')

    matieres = defaultdict(lambda: [Decimal(0), Decimal(0)])
    for note in notes:
        ev = note.evaluation
        total = matieres[ev.subject]
        total[0] += note.score * 20 / ev.max_score * ev.coefficient
        total[1] += ev.coefficient

    return sorted(
        ((matiere, somme / poids) for matiere, (somme, poids) in matieres.items() if poids),
        key=lambda couple: couple[0].name,
    )


def moyenne_generale(student, classroom_id, period):
    """Moyenne sur 20, pondérée par évaluation puis par matière. None si aucune note."""
    points = coefficients = Decimal(0)
    for matiere, moyenne in moyennes_par_matiere(student, classroom_id, period):
        points += moyenne * matiere.coefficient
        coefficients += matiere.coefficient

    if not coefficients:
        return None
    return arrondi(points / coefficients)


def mention(moyenne):
    if moyenne >= 14:
        return "Tableau d'honneur"
    if moyenne >= 12:
        return 'Encouragements'
    if moyenne >= 10:
        return 'Passable'
    return 'Insuffisant'


def affectations(profil):
    """Couples (classe, matière) d'un enseignant : emploi du temps et classes dont il est titulaire."""
    couples = {
        (t.classroom, t.subject)
        for t in Timetable.objects.filter(teacher=profil).select_related('classroom', 'subject')
    }
    for classe in profil.user.main_classes.all():
        couples.update((classe, matiere) for matiere in profil.subjects.all())
    return sorted(couples, key=lambda c: (c[0].name, c[1].name))


def est_affecte(profil, classe, matiere):
    return (classe, matiere) in affectations(profil)
