import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Auth } from '../auth/auth';
import { AuthLayout } from '../shared/auth-layout';

@Component({
  selector: 'app-login',
  imports: [FormsModule, RouterLink, AuthLayout],
  template: `
    <app-auth-layout title="Connexion" subtitle="Accédez à votre espace.">
      <form (ngSubmit)="submit()">
        <label>Nom d'utilisateur
          <input name="username" [(ngModel)]="username" autocomplete="username" required />
        </label>
        <label>Mot de passe
          <input name="password" [type]="visible() ? 'text' : 'password'" [(ngModel)]="password" autocomplete="current-password" required />
        </label>
        <label class="check">
          <input type="checkbox" (change)="visible.set(!visible())" /> Afficher le mot de passe
        </label>
        @if (error()) {
          <p class="error" role="alert">{{ error() }}</p>
        }
        <button [disabled]="loading()">{{ loading() ? 'Connexion…' : 'Se connecter' }}</button>
      </form>
      <p>Pas de compte ? <a routerLink="/inscription">S'inscrire</a></p>
      <p><small>Mot de passe oublié ? Contactez l'administration de l'établissement.</small></p>
    </app-auth-layout>
  `,
})
export class Login {
  private auth = inject(Auth);
  private router = inject(Router);

  username = '';
  password = '';
  error = signal('');
  visible = signal(false);
  loading = signal(false);

  submit() {
    this.loading.set(true);
    this.error.set('');
    this.auth.login(this.username, this.password).subscribe({
      next: () => this.router.navigateByUrl('/'),
      error: (e: HttpErrorResponse) => {
        this.loading.set(false);
        this.error.set(e.status === 401 ? 'Identifiants incorrects.' : 'Serveur injoignable.');
      },
    });
  }
}
