import { HttpErrorResponse } from '@angular/common/http';

// Transforme une erreur de l'API en message lisible
export function apiError(e: HttpErrorResponse): string {
  if (e.status === 400) return Object.values(e.error).flat().join(' ');
  return e.error?.detail ?? "L'opération a échoué.";
}
