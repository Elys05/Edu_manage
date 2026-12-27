import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { Auth } from './auth';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(Auth);
  // La connexion et l'inscription n'envoient pas de jeton
  const isLogin = req.url.endsWith('/auth/login') || req.url.endsWith('/auth/register');
  const token = auth.token;

  if (token && !isLogin) {
    req = req.clone({ setHeaders: { Authorization: `Bearer ${token}` } });
  }

  return next(req).pipe(
    catchError((error: HttpErrorResponse) => {
      // Jeton expiré ou invalide : retour à la connexion
      if (error.status === 401 && !isLogin) auth.logout();
      return throwError(() => error);
    }),
  );
};
