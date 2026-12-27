from rest_framework import status
from rest_framework.response import Response


class SuppressionProtegee:
    """Refuse de supprimer un élément qui porte un historique (évite les cascades)."""
    dependances = {}  # {related_name: libellé affiché}

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        utilises = [libelle for nom, libelle in self.dependances.items() if getattr(instance, nom).exists()]
        if utilises:
            return Response(
                {'detail': f"Suppression impossible. Éléments rattachés : {', '.join(utilises)}."},
                status=status.HTTP_409_CONFLICT,
            )
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
