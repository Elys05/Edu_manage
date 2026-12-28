import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Auth } from './auth';

export const authGuard: CanActivateFn = () =>
  inject(Auth).token ? true : inject(Router).parseUrl('/login');

// À la racine, un visiteur non connecté voit la page d'accueil
export const homeGuard: CanActivateFn = () =>
  inject(Auth).token ? true : inject(Router).parseUrl('/accueil');
