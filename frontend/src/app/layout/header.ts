import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { Auth } from '../auth/auth';

@Component({
  selector: 'app-header',
  imports: [RouterLink, RouterLinkActive],
  template: `
    <header>
      <strong>EduManage</strong>
      <nav>
        <a routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">Tableau de bord</a>
        <a routerLink="/eleves" routerLinkActive="active">Élèves</a>
      </nav>
      <button (click)="auth.logout()">Déconnexion</button>
    </header>
  `,
})
export class Header {
  auth = inject(Auth);
}
