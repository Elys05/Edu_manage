import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthLayout } from '../shared/auth-layout';

@Component({
  selector: 'app-register',
  imports: [FormsModule, RouterLink, AuthLayout],
  template: `
    <app-auth-layout title="Créer un compte" subtitle="L'administration rattachera ensuite votre compte à votre fiche.">
      <form class="pair" #f="ngForm" (ngSubmit)="submit(f)">
        <label>Prénom <input name="first_name" [(ngModel)]="account.first_name" required /></label>
        <label>Nom <input name="last_name" [(ngModel)]="account.last_name" required /></label>
        <label>Nom d'utilisateur <input name="username" [(ngModel)]="account.username" required autocomplete="username" /></label>
        <label>Email <input name="email" type="email" [(ngModel)]="account.email" required email /></label>
        <label>Mot de passe
          <input name="password" type="password" [(ngModel)]="account.password" required minlength="6" autocomplete="new-password" />
        </label>
        <label>Confirmer le mot de passe
          <input name="password_confirm" type="password" [(ngModel)]="account.password_confirm" required autocomplete="new-password" />
        </label>
        @for (e of errors(); track e) {
          <p class="error" role="alert">{{ e }}</p>
        }
        <button [disabled]="f.invalid || loading()">{{ loading() ? 'Création…' : 'Créer mon compte' }}</button>
      </form>
      <p><a routerLink="/login">J'ai déjà un compte</a></p>
    </app-auth-layout>
  `,
})
export class Register {
  private http = inject(HttpClient);
  private router = inject(Router);

  account = { first_name: '', last_name: '', username: '', email: '', password: '', password_confirm: '' };
  errors = signal<string[]>([]);
  loading = signal(false);

  submit(form: NgForm) {
    if (form.invalid) return;
    this.loading.set(true);
    this.errors.set([]);
    this.http.post('/api/auth/register', this.account).subscribe({
      next: () => this.router.navigateByUrl('/login'),
      error: (e: HttpErrorResponse) => {
        this.loading.set(false);
        this.errors.set(
          e.status === 400 ? Object.values(e.error).flat().map(String) : ["Échec de l'inscription."],
        );
      },
    });
  }
}
