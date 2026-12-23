from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from .models import Grade


def moyenne_generale(student, classroom_id, period):
    """Moyenne sur 20, pondérée par évaluation puis par matière. None si aucune note."""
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

    points = coefficients = Decimal(0)
    for matiere, (somme, poids) in matieres.items():
        if poids:
            points += somme / poids * matiere.coefficient
            coefficients += matiere.coefficient

    if not coefficients:
        return None
    return (points / coefficients).quantize(Decimal('0.01'), ROUND_HALF_UP)