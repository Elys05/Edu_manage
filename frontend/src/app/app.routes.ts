import { Routes } from '@angular/router';
import { authGuard } from './auth/auth-guard';
import { Dashboard } from './dashboard/dashboard';
import { Login } from './login/login';
import { Students } from './students/students';

export const routes: Routes = [
  { path: 'login', component: Login },
  { path: '', component: Dashboard, canActivate: [authGuard] },
  { path: 'eleves', component: Students, canActivate: [authGuard] },
  { path: '**', redirectTo: '' },
];
