import { HttpClient } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { Auth } from '../auth/auth';
import { UnreadCounter } from '../notifications/unread-counter';

@Component({
  selector: 'app-header',
  imports: [RouterLink, RouterLinkActive],
  template: `
    <header>
      <a class="brand" routerLink="/">EduManage</a>
      <button type="button" class="burger" (click)="open.set(!open())" [attr.aria-expanded]="open()" aria-controls="menu">
        {{ open() ? 'Fermer' : 'Menu' }}
      </button>
      <nav id="menu" [class.open]="open()" (click)="open.set(false)">
        <a routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">Tableau de bord</a>
        <a routerLink="/eleves" routerLinkActive="active">Élèves</a>
        <a routerLink="/bulletins" routerLinkActive="active">Bulletins</a>
        <a routerLink="/absences" routerLinkActive="active">Absences</a>
        <a routerLink="/emploi-du-temps" routerLinkActive="active">Emploi du temps</a>
        @if (isStaff()) {
          <a routerLink="/enseignants" routerLinkActive="active">Enseignants</a>
          <a routerLink="/rapports" routerLinkActive="active">Rapports</a>
        }
        @if (isAdmin()) {
          <a routerLink="/comptes" routerLinkActive="active">Comptes</a>
        }
        @if (canGrade()) {
          <a routerLink="/notes" routerLinkActive="active">Notes</a>
          <a routerLink="/classes" routerLinkActive="active">Classes</a>
        }
        <a routerLink="/notifications" routerLinkActive="active">
          Notifications @if (unread.count()) { <span class="badge">{{ unread.count() }}</span> }
        </a>
        <a routerLink="/profil" routerLinkActive="active">Profil</a>
      </nav>
      <button type="button" class="logout" (click)="auth.logout()">Déconnexion</button>
    </header>
  `,
})
export class Header {
  auth = inject(Auth);
  unread = inject(UnreadCounter);
  canGrade = signal(false);
  isStaff = signal(false);
  isAdmin = signal(false);
  open = signal(false);

  constructor() {
    this.unread.refresh();
    inject(HttpClient)
      .get<{ role: string }>('/api/auth/profile')
      .subscribe((user) => {
        this.isAdmin.set(user.role === 'ADMIN');
        this.isStaff.set(user.role === 'ADMIN' || user.role === 'GESTIONNAIRE');
        this.canGrade.set(this.isStaff() || user.role === 'ENSEIGNANT');
      });
  }
}
